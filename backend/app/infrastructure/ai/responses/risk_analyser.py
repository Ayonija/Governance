"""
Risk Analyser — Responses API implementation.

Uses function calling to let the model build a structured risk picture incrementally:
  score_severity_cluster → model scores each finding cluster by severity
  map_compliance_framework → model maps findings to specific compliance controls
  identify_attack_vector → model names and rates attack vectors

Then produces a final RiskAnalysisResult via structured output.
"""
from __future__ import annotations

import json
from typing import Any

import structlog
from opentelemetry import trace as otel_trace

from .client import CallUsage, ResponsesClient, get_responses_client
from .schemas import RISK_ANALYSIS_JSON_SCHEMA, RiskAnalysisResult

logger = structlog.get_logger(__name__)
_tracer = otel_trace.get_tracer(__name__)

# ────────────────────────────────────────────────────────────────
# Tool definitions
# ────────────────────────────────────────────────────────────────

RISK_ANALYSIS_TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "name": "score_severity_cluster",
        "description": (
            "Score a cluster of findings grouped by severity level. "
            "Call this once per severity band that has findings (e.g. once for critical, once for high). "
            "The score contribution helps compute the weighted aggregate risk."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "severity": {
                    "type": "string",
                    "enum": ["critical", "high", "medium", "low", "info"],
                    "description": "Severity band being scored",
                },
                "finding_count": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Number of findings in this severity band",
                },
                "representative_rule_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Up to 3 rule IDs that best represent this cluster",
                },
                "cluster_theme": {
                    "type": "string",
                    "description": "Short phrase describing the common theme (e.g. 'prompt injection surface')",
                },
                "exploitability_rationale": {
                    "type": "string",
                    "description": "One sentence on how exploitable this cluster is in practice",
                },
            },
            "required": [
                "severity",
                "finding_count",
                "representative_rule_ids",
                "cluster_theme",
                "exploitability_rationale",
            ],
            "additionalProperties": False,
        },
        "strict": True,
    },
    {
        "type": "function",
        "name": "map_compliance_framework",
        "description": (
            "Map a set of findings to a specific compliance framework and one or more controls. "
            "Call this for each framework whose controls are violated by the findings."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "framework": {
                    "type": "string",
                    "description": "Compliance framework name, e.g. OWASP-LLM, GDPR, SOC2, ISO27001",
                },
                "control_id": {
                    "type": "string",
                    "description": "Specific control ID, e.g. LLM01, Art-32, CC6.1",
                },
                "control_name": {
                    "type": "string",
                    "description": "Human-readable control name",
                },
                "violating_rule_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Rule IDs from the findings that violate this control",
                },
                "breach_severity": {
                    "type": "string",
                    "enum": ["critical", "high", "medium", "low"],
                    "description": "Severity of this compliance breach",
                },
                "breach_description": {
                    "type": "string",
                    "description": "One-sentence description of how the control is violated",
                },
            },
            "required": [
                "framework",
                "control_id",
                "control_name",
                "violating_rule_ids",
                "breach_severity",
                "breach_description",
            ],
            "additionalProperties": False,
        },
        "strict": True,
    },
    {
        "type": "function",
        "name": "identify_attack_vector",
        "description": (
            "Identify and name a specific attack vector that the findings evidence. "
            "Call this for each distinct attack pathway you can identify."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "vector_name": {
                    "type": "string",
                    "description": "Short name of the attack vector, e.g. 'Indirect Prompt Injection via RAG'",
                },
                "severity": {
                    "type": "string",
                    "enum": ["critical", "high", "medium", "low", "info"],
                },
                "evidenced_by_rule_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Rule IDs that evidence this vector",
                },
                "attack_scenario": {
                    "type": "string",
                    "description": "2-3 sentence realistic attack scenario for this vector",
                },
                "blast_radius": {
                    "type": "string",
                    "description": "What an attacker could achieve if this vector is exploited",
                },
            },
            "required": [
                "vector_name",
                "severity",
                "evidenced_by_rule_ids",
                "attack_scenario",
                "blast_radius",
            ],
            "additionalProperties": False,
        },
        "strict": True,
    },
]

# ────────────────────────────────────────────────────────────────
# Tool executor
# ────────────────────────────────────────────────────────────────

_SEVERITY_WEIGHTS = {"critical": 40, "high": 20, "medium": 8, "low": 3, "info": 1}


def _build_executor(
    scored_clusters: list[dict[str, Any]],
    compliance_mappings: list[dict[str, Any]],
    attack_vectors: list[dict[str, Any]],
) -> callable:
    def execute(name: str, args: dict[str, Any]) -> dict[str, Any]:
        match name:
            case "score_severity_cluster":
                weight = _SEVERITY_WEIGHTS.get(args["severity"], 0)
                partial_score = min(weight * args["finding_count"], weight * 3)
                scored_clusters.append({**args, "partial_score": partial_score})
                return {
                    "status": "recorded",
                    "partial_score": partial_score,
                    "cumulative_clusters": len(scored_clusters),
                }

            case "map_compliance_framework":
                compliance_mappings.append(args)
                return {
                    "status": "recorded",
                    "framework": args["framework"],
                    "total_framework_mappings": len(compliance_mappings),
                }

            case "identify_attack_vector":
                attack_vectors.append(args)
                return {
                    "status": "recorded",
                    "vector": args["vector_name"],
                    "total_vectors": len(attack_vectors),
                }

            case _:
                logger.warning("risk_analyser.unknown_tool", tool=name)
                return {"status": "unknown_tool", "tool": name}

    return execute


# ────────────────────────────────────────────────────────────────
# System prompt
# ────────────────────────────────────────────────────────────────

_SYSTEM_PROMPT = """
You are a principal AI security architect conducting a structured risk analysis of an AI system scan.
You have been given a list of security findings from a completed scan. Your task is to:

1. Use `score_severity_cluster` to score each severity band with findings — call it once per
   severity level that has at least one finding. The function records your partial scoring.

2. Use `map_compliance_framework` to map finding clusters to compliance controls — call it for
   each framework/control pair that is violated. Focus on OWASP LLM Top 10, GDPR, SOC 2, and
   ISO 27001 where relevant.

3. Use `identify_attack_vector` to name the distinct attack pathways the findings represent —
   call it once per distinct attack scenario you can identify.

4. After you have called the analysis functions, produce the final structured JSON output with
   your complete risk analysis. Derive the overall_risk_score from the partial scores (sum of
   partial_score values, capped at 100). Set risk_label based on the score
   (≥80 critical, ≥60 high, ≥40 medium, >0 low, 0 none).

Be precise. Only reference rule IDs that appear in the provided findings. Do not speculate
about vulnerabilities not evidenced by the findings.
"""


# ────────────────────────────────────────────────────────────────
# Public API
# ────────────────────────────────────────────────────────────────

async def analyse_risk(
    findings: list[dict[str, Any]],
    scan_type: str,
    *,
    client: ResponsesClient | None = None,
) -> tuple[RiskAnalysisResult, CallUsage]:
    """
    Perform structured risk analysis on a list of findings.

    Args:
        findings: List of finding dicts (rule_id, severity, title, description, policy_refs)
        scan_type: "prompt" | "mcp_server" | "agent_workflow"
        client: Optional ResponsesClient; defaults to the module singleton

    Returns:
        (RiskAnalysisResult, CallUsage)
    """
    _client = client or get_responses_client()

    with _tracer.start_as_current_span("risk_analyser.analyse") as span:
        span.set_attribute("scan.type", scan_type)
        span.set_attribute("scan.finding_count", len(findings))

        if not findings:
            logger.info("risk_analyser.no_findings", scan_type=scan_type)
            result = RiskAnalysisResult(
                overall_risk_score=0,
                risk_label="none",
                attack_vectors=[],
                compliance_breaches=[],
                requires_immediate_action=False,
                approval_recommended=False,
                executive_summary="No findings were detected. The scanned artifact passed all enabled policy checks.",
                top_recommendations=["Continue enforcing current governance policies on future deployments."],
            )
            return result, CallUsage()

        # Working state accumulated by tool calls
        scored_clusters: list[dict[str, Any]] = []
        compliance_mappings: list[dict[str, Any]] = []
        attack_vectors: list[dict[str, Any]] = []
        executor = _build_executor(scored_clusters, compliance_mappings, attack_vectors)

        user_message = (
            f"Analyse the following {len(findings)} finding(s) from a '{scan_type}' scan.\n\n"
            f"```json\n{json.dumps(findings, indent=2)}\n```\n\n"
            "Call the analysis tools to build your risk picture, then produce the final JSON output."
        )

        raw_json, usage = await _client.run_with_tools(
            system_prompt=_SYSTEM_PROMPT,
            user_message=user_message,
            tools=RISK_ANALYSIS_TOOLS,
            tool_executor=executor,
            output_schema=RISK_ANALYSIS_JSON_SCHEMA,
            output_schema_name="RiskAnalysisResult",
        )

        result = RiskAnalysisResult.model_validate_json(raw_json)

        span.set_attribute("risk.score", result.overall_risk_score)
        span.set_attribute("risk.label", result.risk_label)
        span.set_attribute("risk.vectors_identified", len(result.attack_vectors))
        span.set_attribute("risk.compliance_breaches", len(result.compliance_breaches))

        logger.info(
            "risk_analyser.complete",
            scan_type=scan_type,
            findings=len(findings),
            risk_score=result.overall_risk_score,
            risk_label=result.risk_label,
            vectors=len(result.attack_vectors),
            tokens=usage.total_tokens,
            rounds=usage.function_call_rounds,
        )

        return result, usage
