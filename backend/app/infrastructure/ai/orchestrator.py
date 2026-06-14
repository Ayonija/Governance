"""
Scan Orchestrator — routes scan jobs to the appropriate agent(s), merges findings,
and computes the final risk score.

Backend selection (SCAN_BACKEND env var):
  "agents_sdk"    → OpenAI Agents SDK (Agent + Runner)  — original implementation
  "responses_api" → OpenAI Responses API (function calling + structured outputs)

In both paths the deterministic PolicyEvaluator runs first; its findings are merged
and de-duplicated with the LLM agent's findings before risk scoring.
"""
import asyncio
from uuid import UUID

import structlog
from opentelemetry import trace as otel_trace

from app.config import get_settings
from app.domain.entities import Finding, FindingLocation, Scan
from app.domain.value_objects import Severity, ScanType
from app.infrastructure.ai.mcp_auditor import McpAuditResult, audit_mcp_server
from app.infrastructure.ai.policy_evaluator import PolicyEvaluator, PolicyFinding
from app.infrastructure.ai.prompt_scanner import PromptScanResult, scan_prompt
from app.infrastructure.ai.responses.orchestrator_bridge import (
    analyse_workflow_responses,
    audit_mcp_server_responses,
    scan_prompt_responses,
)
from app.infrastructure.ai.workflow_analyser import WorkflowAnalysisResult, analyse_workflow

_tracer = otel_trace.get_tracer(__name__)
_policy_evaluator = PolicyEvaluator()
_settings = get_settings()
logger = structlog.get_logger(__name__)

# Risk score weights by severity
_SEVERITY_WEIGHTS: dict[Severity, int] = {
    Severity.CRITICAL: 40,
    Severity.HIGH: 20,
    Severity.MEDIUM: 8,
    Severity.LOW: 3,
    Severity.INFO: 1,
}


def _compute_risk_score(findings: list[Finding]) -> int:
    if not findings:
        return 0
    raw = sum(_SEVERITY_WEIGHTS.get(Severity(f.severity), 0) for f in findings)
    # Non-linear cap: critical findings heavily penalise; score saturates at 100
    has_critical = any(f.severity == Severity.CRITICAL for f in findings)
    base = min(raw, 80)
    bonus = 20 if has_critical else 0
    return min(base + bonus, 100)


def _policy_finding_to_domain(pf: PolicyFinding, scan: Scan) -> Finding:
    location = FindingLocation(**pf.location) if pf.location else None
    return Finding.create(
        scan_id=scan.id,
        tenant_id=scan.tenant_id,
        rule_id=pf.rule_id,
        severity=pf.severity,
        title=pf.title,
        description=pf.description,
        remediation=pf.remediation,
        policy_refs=pf.policy_refs,
        location=location,
    )


def _agent_finding_to_domain(af: dict, scan: Scan) -> Finding:
    location_raw = af.get("location") or af.get("affected_tool") and {"path": af.get("affected_tool")}
    location = FindingLocation(**location_raw) if location_raw else None
    return Finding.create(
        scan_id=scan.id,
        tenant_id=scan.tenant_id,
        rule_id=af["rule_id"],
        severity=Severity(af["severity"]),
        title=af["title"],
        description=af["description"],
        remediation=af["remediation"],
        policy_refs=af.get("policy_refs", []),
        location=location,
    )


def _deduplicate(findings: list[Finding]) -> list[Finding]:
    """Remove duplicate findings by (rule_id, title) keeping the higher-severity one."""
    seen: dict[str, Finding] = {}
    for f in findings:
        key = f"{f.rule_id}:{f.title[:60]}"
        if key not in seen or _SEVERITY_WEIGHTS.get(Severity(f.severity), 0) > _SEVERITY_WEIGHTS.get(Severity(seen[key].severity), 0):
            seen[key] = f
    return list(seen.values())


# ────────────────────────────────────────────────────────────────
# Agents SDK scan runners (original implementation)
# ────────────────────────────────────────────────────────────────

async def _run_prompt_scan_agents_sdk(scan: Scan) -> tuple[list[Finding], int]:
    content = scan.input_payload
    policy_findings = _policy_evaluator.evaluate_prompt(content)
    domain_policy = [_policy_finding_to_domain(pf, scan) for pf in policy_findings]

    agent_result: PromptScanResult = await scan_prompt(content)
    domain_agent = [_agent_finding_to_domain(af.model_dump(), scan) for af in agent_result.findings]

    merged = _deduplicate(domain_policy + domain_agent)
    return merged, _compute_risk_score(merged)


async def _run_mcp_scan_agents_sdk(scan: Scan) -> tuple[list[Finding], int]:
    content = scan.input_payload
    policy_task = asyncio.create_task(
        asyncio.to_thread(_policy_evaluator.evaluate_mcp_server, content)
    )
    agent_task = asyncio.create_task(audit_mcp_server(content))
    policy_findings, agent_result = await asyncio.gather(policy_task, agent_task)

    domain_policy = [_policy_finding_to_domain(pf, scan) for pf in policy_findings]
    domain_agent = [_agent_finding_to_domain(af.model_dump(), scan) for af in agent_result.findings]

    merged = _deduplicate(domain_policy + domain_agent)
    return merged, _compute_risk_score(merged)


async def _run_workflow_scan_agents_sdk(scan: Scan) -> tuple[list[Finding], int]:
    content = scan.input_payload
    policy_task = asyncio.create_task(
        asyncio.to_thread(_policy_evaluator.evaluate_workflow, content)
    )
    agent_task = asyncio.create_task(analyse_workflow(content))
    policy_findings, agent_result = await asyncio.gather(policy_task, agent_task)

    domain_policy = [_policy_finding_to_domain(pf, scan) for pf in policy_findings]
    domain_agent = [_agent_finding_to_domain(af.model_dump(), scan) for af in agent_result.findings]

    merged = _deduplicate(domain_policy + domain_agent)
    return merged, _compute_risk_score(merged)


# ────────────────────────────────────────────────────────────────
# Responses API scan runners — deterministic phase runs first,
# then findings are merged with the Responses API result.
# ────────────────────────────────────────────────────────────────

async def _run_prompt_scan_responses(scan: Scan) -> tuple[list[Finding], int]:
    policy_findings = _policy_evaluator.evaluate_prompt(scan.input_payload)
    domain_policy = [_policy_finding_to_domain(pf, scan) for pf in policy_findings]

    # Responses API handles both deep analysis AND risk scoring in one call chain
    responses_findings, risk_score = await scan_prompt_responses(scan)
    return _deduplicate(domain_policy + responses_findings), risk_score


async def _run_mcp_scan_responses(scan: Scan) -> tuple[list[Finding], int]:
    policy_task = asyncio.create_task(
        asyncio.to_thread(_policy_evaluator.evaluate_mcp_server, scan.input_payload)
    )
    responses_task = asyncio.create_task(audit_mcp_server_responses(scan))
    policy_findings, (responses_findings, risk_score) = await asyncio.gather(
        policy_task, responses_task
    )

    domain_policy = [_policy_finding_to_domain(pf, scan) for pf in policy_findings]
    return _deduplicate(domain_policy + responses_findings), risk_score


async def _run_workflow_scan_responses(scan: Scan) -> tuple[list[Finding], int]:
    policy_task = asyncio.create_task(
        asyncio.to_thread(_policy_evaluator.evaluate_workflow, scan.input_payload)
    )
    responses_task = asyncio.create_task(analyse_workflow_responses(scan))
    policy_findings, (responses_findings, risk_score) = await asyncio.gather(
        policy_task, responses_task
    )

    domain_policy = [_policy_finding_to_domain(pf, scan) for pf in policy_findings]
    return _deduplicate(domain_policy + responses_findings), risk_score


# ────────────────────────────────────────────────────────────────
# Orchestrator
# ────────────────────────────────────────────────────────────────

class ScanOrchestrator:
    """
    Implements the ScanEngine port. Routes to the correct scanner(s)
    and returns (findings, risk_score).

    Backend is selected via SCAN_BACKEND setting:
      "agents_sdk"    — original OpenAI Agents SDK path
      "responses_api" — Responses API path (function calling + structured outputs)
    """

    async def run(self, scan: Scan) -> tuple[list[Finding], int]:
        backend = _settings.scan_backend
        with _tracer.start_as_current_span("scan.orchestrate") as span:
            span.set_attribute("scan.id", str(scan.id))
            span.set_attribute("scan.type", scan.type.value)
            span.set_attribute("scan.tenant_id", str(scan.tenant_id))
            span.set_attribute("scan.backend", backend)

            logger.info(
                "scan.orchestrate.start",
                scan_id=str(scan.id),
                scan_type=scan.type.value,
                backend=backend,
            )

            if backend == "responses_api":
                match scan.type:
                    case ScanType.PROMPT:
                        findings, risk_score = await _run_prompt_scan_responses(scan)
                    case ScanType.MCP_SERVER:
                        findings, risk_score = await _run_mcp_scan_responses(scan)
                    case ScanType.AGENT_WORKFLOW:
                        findings, risk_score = await _run_workflow_scan_responses(scan)
                    case _:
                        raise ValueError(f"Unknown scan type: {scan.type}")
            else:
                match scan.type:
                    case ScanType.PROMPT:
                        findings, risk_score = await _run_prompt_scan_agents_sdk(scan)
                    case ScanType.MCP_SERVER:
                        findings, risk_score = await _run_mcp_scan_agents_sdk(scan)
                    case ScanType.AGENT_WORKFLOW:
                        findings, risk_score = await _run_workflow_scan_agents_sdk(scan)
                    case _:
                        raise ValueError(f"Unknown scan type: {scan.type}")

            span.set_attribute("scan.findings_count", len(findings))
            span.set_attribute("scan.risk_score", risk_score)

            return findings, risk_score
