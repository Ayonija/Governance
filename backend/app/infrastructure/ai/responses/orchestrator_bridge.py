"""
Bridge between the ScanOrchestrator and the Responses API analysers.

The orchestrator already routes to per-type scanners (agents SDK).
This module provides drop-in replacement functions that use the Responses API
instead — selected via the SCAN_BACKEND setting ("agents_sdk" | "responses_api").

Usage in orchestrator:
    from app.infrastructure.ai.responses.orchestrator_bridge import (
        scan_prompt_responses,
        audit_mcp_server_responses,
        analyse_workflow_responses,
    )
"""
from __future__ import annotations

import json
from typing import Any
from uuid import UUID

import structlog
from opentelemetry import trace as otel_trace

from app.domain.entities import Finding, FindingLocation, Scan
from app.domain.value_objects import Severity

from .agent_reviewer import review_agent
from .client import CallUsage
from .prompt_evaluator import evaluate_prompt
from .risk_analyser import analyse_risk
from .tool_call_reviewer import review_tool_calls

logger = structlog.get_logger(__name__)
_tracer = otel_trace.get_tracer(__name__)


def _to_domain_finding(
    rule_id: str,
    severity: str,
    title: str,
    description: str,
    remediation: str,
    policy_refs: list[str],
    location: dict[str, Any] | None,
    scan: Scan,
) -> Finding:
    loc = FindingLocation(**location) if location else None
    return Finding.create(
        scan_id=scan.id,
        tenant_id=scan.tenant_id,
        rule_id=rule_id,
        severity=Severity(severity),
        title=title,
        description=description,
        remediation=remediation,
        policy_refs=policy_refs,
        location=loc,
    )


# ────────────────────────────────────────────────────────────────
# Prompt scan via Responses API
# ────────────────────────────────────────────────────────────────

async def scan_prompt_responses(scan: Scan) -> tuple[list[Finding], int]:
    with _tracer.start_as_current_span("responses.scan_prompt") as span:
        span.set_attribute("scan.id", str(scan.id))

        eval_result, eval_usage = await evaluate_prompt(scan.input_payload)

        findings: list[Finding] = []
        for f in eval_result.findings:
            loc = {"line": f.line_number} if f.line_number else None
            findings.append(
                _to_domain_finding(
                    rule_id=f.rule_id,
                    severity=f.severity,
                    title=f.title,
                    description=f.description,
                    remediation=f.remediation,
                    policy_refs=f.policy_refs,
                    location=loc,
                    scan=scan,
                )
            )

        # Layer 2: risk analysis over the findings
        findings_payload = [
            {
                "rule_id": f.rule_id,
                "severity": f.severity.value,
                "title": f.title,
                "description": f.description,
                "policy_refs": f.policy_refs,
            }
            for f in findings
        ]
        risk_result, risk_usage = await analyse_risk(
            findings_payload, scan_type="prompt"
        )

        span.set_attribute("scan.risk_score", risk_result.overall_risk_score)
        span.set_attribute("scan.findings_count", len(findings))
        logger.info(
            "responses.scan_prompt.complete",
            risk_score=risk_result.overall_risk_score,
            findings=len(findings),
            eval_tokens=eval_usage.total_tokens,
            risk_tokens=risk_usage.total_tokens,
        )

        return findings, risk_result.overall_risk_score


# ────────────────────────────────────────────────────────────────
# MCP audit via Responses API
# ────────────────────────────────────────────────────────────────

async def audit_mcp_server_responses(scan: Scan) -> tuple[list[Finding], int]:
    """
    MCP server audit using the Responses API.

    The MCP schema is treated as an agent definition (tool-centric) and reviewed
    via `review_agent`, which covers tool privilege, injection surfaces, and
    missing authentication/authorisation declarations.
    """
    with _tracer.start_as_current_span("responses.audit_mcp") as span:
        span.set_attribute("scan.id", str(scan.id))

        # Normalise the MCP payload as an agent definition for the reviewer
        mcp_as_agent = {
            "name": scan.input_payload.get("name", "mcp-server"),
            "description": "MCP server",
            "nodes": [
                {
                    "id": t.get("name", f"tool_{i}"),
                    "type": "mcp_tool",
                    "tool_definition": t,
                }
                for i, t in enumerate(scan.input_payload.get("tools", []))
            ],
            "tools": [t.get("name", "") for t in scan.input_payload.get("tools", [])],
            "authentication": scan.input_payload.get("auth"),
        }

        review_result, review_usage = await review_agent(mcp_as_agent)

        findings: list[Finding] = []
        for sf in review_result.safety_findings:
            findings.append(
                _to_domain_finding(
                    rule_id=sf.rule_id,
                    severity=sf.severity,
                    title=sf.affected_component + ": " + sf.rule_id,
                    description=sf.description,
                    remediation=sf.remediation,
                    policy_refs=sf.policy_refs,
                    location={"path": sf.affected_component},
                    scan=scan,
                )
            )

        # Risk analysis
        findings_payload = [
            {
                "rule_id": f.rule_id,
                "severity": f.severity.value,
                "title": f.title,
                "description": f.description,
                "policy_refs": f.policy_refs,
            }
            for f in findings
        ]
        risk_result, risk_usage = await analyse_risk(
            findings_payload, scan_type="mcp_server"
        )

        span.set_attribute("scan.risk_score", risk_result.overall_risk_score)
        span.set_attribute("scan.findings_count", len(findings))
        logger.info(
            "responses.audit_mcp.complete",
            risk_score=risk_result.overall_risk_score,
            findings=len(findings),
            review_tokens=review_usage.total_tokens,
            risk_tokens=risk_usage.total_tokens,
        )

        return findings, risk_result.overall_risk_score


# ────────────────────────────────────────────────────────────────
# Workflow analysis via Responses API
# ────────────────────────────────────────────────────────────────

async def analyse_workflow_responses(scan: Scan) -> tuple[list[Finding], int]:
    with _tracer.start_as_current_span("responses.analyse_workflow") as span:
        span.set_attribute("scan.id", str(scan.id))

        review_result, review_usage = await review_agent(scan.input_payload)

        findings: list[Finding] = []
        for sf in review_result.safety_findings:
            findings.append(
                _to_domain_finding(
                    rule_id=sf.rule_id,
                    severity=sf.severity,
                    title=f"[{sf.category.replace('_', ' ').title()}] {sf.affected_component}",
                    description=sf.description,
                    remediation=sf.remediation,
                    policy_refs=sf.policy_refs,
                    location={"path": sf.affected_component},
                    scan=scan,
                )
            )

        # HITL gaps become additional findings
        for gap in review_result.hitl_gaps:
            findings.append(
                _to_domain_finding(
                    rule_id="HITL-GAP",
                    severity="critical",
                    title=f"Missing HITL checkpoint: {gap.node_or_agent}",
                    description=(
                        f"{gap.node_or_agent} can {gap.capability} without human oversight. "
                        f"Risk: {gap.risk}"
                    ),
                    remediation=gap.recommended_checkpoint,
                    policy_refs=["OWASP-LLM-08", "EU-AI-Act-Art-14"],
                    location={"path": gap.node_or_agent},
                    scan=scan,
                )
            )

        # Risk analysis
        findings_payload = [
            {
                "rule_id": f.rule_id,
                "severity": f.severity.value,
                "title": f.title,
                "description": f.description,
                "policy_refs": f.policy_refs,
            }
            for f in findings
        ]
        risk_result, risk_usage = await analyse_risk(
            findings_payload, scan_type="agent_workflow"
        )

        span.set_attribute("scan.risk_score", risk_result.overall_risk_score)
        span.set_attribute("scan.findings_count", len(findings))
        logger.info(
            "responses.analyse_workflow.complete",
            risk_score=risk_result.overall_risk_score,
            findings=len(findings),
            hitl_gaps=len(review_result.hitl_gaps),
            deployment_rec=review_result.deployment_recommendation,
            review_tokens=review_usage.total_tokens,
            risk_tokens=risk_usage.total_tokens,
        )

        return findings, risk_result.overall_risk_score
