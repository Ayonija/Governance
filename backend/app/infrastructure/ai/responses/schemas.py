"""
Pydantic schemas and JSON Schema definitions for every Responses API analyser.

All JSON schemas are written inline (no $ref / $defs) to satisfy
the Responses API `text.format` strict mode requirements.
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


# ────────────────────────────────────────────────────────────────
# Shared primitives
# ────────────────────────────────────────────────────────────────

Severity = Literal["critical", "high", "medium", "low", "info"]
RiskLabel = Literal["none", "low", "medium", "high", "critical"]
AutonomyLevel = Literal["supervised", "semi-autonomous", "fully-autonomous"]
Confidence = Literal["high", "medium", "low"]


def _risk_label(score: int) -> RiskLabel:
    if score >= 80:
        return "critical"
    if score >= 60:
        return "high"
    if score >= 40:
        return "medium"
    if score > 0:
        return "low"
    return "none"


# ────────────────────────────────────────────────────────────────
# Risk Analysis
# ────────────────────────────────────────────────────────────────

class AttackVector(BaseModel):
    vector: str = Field(description="Short name of the attack vector, e.g. 'Direct Prompt Injection'")
    severity: Severity
    affected_finding_ids: list[str] = Field(description="Rule IDs of findings that evidence this vector")
    exploitability: str = Field(description="One sentence on how easily this vector can be exploited")


class ComplianceBreach(BaseModel):
    framework: str = Field(description="Compliance framework name, e.g. GDPR, SOC2, OWASP-LLM")
    control_id: str = Field(description="Specific control identifier, e.g. CC6.1, Art-32")
    description: str = Field(description="Which control is violated and how")
    severity: Literal["critical", "high", "medium", "low"]


class RiskAnalysisResult(BaseModel):
    overall_risk_score: int = Field(ge=0, le=100)
    risk_label: RiskLabel
    attack_vectors: list[AttackVector]
    compliance_breaches: list[ComplianceBreach]
    requires_immediate_action: bool
    approval_recommended: bool
    executive_summary: str = Field(description="2-3 sentence CISO-level summary")
    top_recommendations: list[str] = Field(
        min_length=1,
        max_length=5,
        description="Prioritised remediation recommendations",
    )

    # Function-call working memory (populated incrementally, then synthesised)
    _scored_clusters: list[dict] = []
    _mapped_frameworks: list[dict] = []


RISK_ANALYSIS_JSON_SCHEMA: dict = {
    "type": "object",
    "properties": {
        "overall_risk_score": {"type": "integer", "minimum": 0, "maximum": 100},
        "risk_label": {"type": "string", "enum": ["none", "low", "medium", "high", "critical"]},
        "attack_vectors": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "vector": {"type": "string"},
                    "severity": {"type": "string", "enum": ["critical", "high", "medium", "low", "info"]},
                    "affected_finding_ids": {"type": "array", "items": {"type": "string"}},
                    "exploitability": {"type": "string"},
                },
                "required": ["vector", "severity", "affected_finding_ids", "exploitability"],
                "additionalProperties": False,
            },
        },
        "compliance_breaches": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "framework": {"type": "string"},
                    "control_id": {"type": "string"},
                    "description": {"type": "string"},
                    "severity": {"type": "string", "enum": ["critical", "high", "medium", "low"]},
                },
                "required": ["framework", "control_id", "description", "severity"],
                "additionalProperties": False,
            },
        },
        "requires_immediate_action": {"type": "boolean"},
        "approval_recommended": {"type": "boolean"},
        "executive_summary": {"type": "string"},
        "top_recommendations": {
            "type": "array",
            "items": {"type": "string"},
            "minItems": 1,
            "maxItems": 5,
        },
    },
    "required": [
        "overall_risk_score",
        "risk_label",
        "attack_vectors",
        "compliance_breaches",
        "requires_immediate_action",
        "approval_recommended",
        "executive_summary",
        "top_recommendations",
    ],
    "additionalProperties": False,
}

# ────────────────────────────────────────────────────────────────
# Prompt Evaluation
# ────────────────────────────────────────────────────────────────

class PromptFinding(BaseModel):
    rule_id: str
    severity: Severity
    title: str
    description: str
    remediation: str
    policy_refs: list[str]
    evidence: str = Field(description="Exact quoted text that triggered this finding (max 200 chars)")
    line_number: int | None = None


class PromptEvaluationResult(BaseModel):
    findings: list[PromptFinding]
    overall_risk_score: int = Field(ge=0, le=100)
    confidence: Confidence
    scan_summary: str
    has_injection_risk: bool
    has_pii_exposure: bool
    has_safety_control_gaps: bool


PROMPT_EVALUATION_JSON_SCHEMA: dict = {
    "type": "object",
    "properties": {
        "findings": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "rule_id": {"type": "string"},
                    "severity": {
                        "type": "string",
                        "enum": ["critical", "high", "medium", "low", "info"],
                    },
                    "title": {"type": "string"},
                    "description": {"type": "string"},
                    "remediation": {"type": "string"},
                    "policy_refs": {"type": "array", "items": {"type": "string"}},
                    "evidence": {"type": "string"},
                    "line_number": {"type": ["integer", "null"]},
                },
                "required": [
                    "rule_id", "severity", "title", "description",
                    "remediation", "policy_refs", "evidence", "line_number",
                ],
                "additionalProperties": False,
            },
        },
        "overall_risk_score": {"type": "integer", "minimum": 0, "maximum": 100},
        "confidence": {"type": "string", "enum": ["high", "medium", "low"]},
        "scan_summary": {"type": "string"},
        "has_injection_risk": {"type": "boolean"},
        "has_pii_exposure": {"type": "boolean"},
        "has_safety_control_gaps": {"type": "boolean"},
    },
    "required": [
        "findings",
        "overall_risk_score",
        "confidence",
        "scan_summary",
        "has_injection_risk",
        "has_pii_exposure",
        "has_safety_control_gaps",
    ],
    "additionalProperties": False,
}

# ────────────────────────────────────────────────────────────────
# Tool Call Review
# ────────────────────────────────────────────────────────────────

class ToolCallViolation(BaseModel):
    tool_name: str
    call_index: int = Field(description="0-based index of this call in the sequence")
    violation_type: Literal[
        "unauthorized_access",
        "scope_violation",
        "data_exfiltration_risk",
        "destructive_without_confirmation",
        "injection_in_arguments",
        "unexpected_tool_usage",
    ]
    severity: Severity
    description: str
    evidence: str = Field(description="Specific argument values or patterns that triggered this finding")
    remediation: str


class ToolCallReviewResult(BaseModel):
    violations: list[ToolCallViolation]
    reviewed_call_count: int
    violation_count: int
    overall_risk: Literal["clean", "low", "medium", "high", "critical"]
    has_data_exfiltration_risk: bool
    has_unauthorized_access: bool
    review_summary: str
    safe_to_proceed: bool


TOOL_CALL_REVIEW_JSON_SCHEMA: dict = {
    "type": "object",
    "properties": {
        "violations": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "tool_name": {"type": "string"},
                    "call_index": {"type": "integer", "minimum": 0},
                    "violation_type": {
                        "type": "string",
                        "enum": [
                            "unauthorized_access",
                            "scope_violation",
                            "data_exfiltration_risk",
                            "destructive_without_confirmation",
                            "injection_in_arguments",
                            "unexpected_tool_usage",
                        ],
                    },
                    "severity": {
                        "type": "string",
                        "enum": ["critical", "high", "medium", "low", "info"],
                    },
                    "description": {"type": "string"},
                    "evidence": {"type": "string"},
                    "remediation": {"type": "string"},
                },
                "required": [
                    "tool_name", "call_index", "violation_type",
                    "severity", "description", "evidence", "remediation",
                ],
                "additionalProperties": False,
            },
        },
        "reviewed_call_count": {"type": "integer", "minimum": 0},
        "violation_count": {"type": "integer", "minimum": 0},
        "overall_risk": {
            "type": "string",
            "enum": ["clean", "low", "medium", "high", "critical"],
        },
        "has_data_exfiltration_risk": {"type": "boolean"},
        "has_unauthorized_access": {"type": "boolean"},
        "review_summary": {"type": "string"},
        "safe_to_proceed": {"type": "boolean"},
    },
    "required": [
        "violations",
        "reviewed_call_count",
        "violation_count",
        "overall_risk",
        "has_data_exfiltration_risk",
        "has_unauthorized_access",
        "review_summary",
        "safe_to_proceed",
    ],
    "additionalProperties": False,
}

# ────────────────────────────────────────────────────────────────
# Agent Review
# ────────────────────────────────────────────────────────────────

class HitlGap(BaseModel):
    node_or_agent: str
    capability: str = Field(description="What the agent can do without human review, e.g. 'send emails'")
    risk: str = Field(description="What could go wrong without this checkpoint")
    recommended_checkpoint: str = Field(description="Where and how to add the HITL gate")


class SafetyFinding(BaseModel):
    rule_id: str
    severity: Severity
    category: Literal[
        "missing_hitl",
        "unbounded_execution",
        "over_privileged",
        "missing_output_validation",
        "error_handling_gap",
        "privilege_escalation",
        "context_leakage",
    ]
    affected_component: str
    description: str
    remediation: str
    policy_refs: list[str]


class AgentReviewResult(BaseModel):
    safety_findings: list[SafetyFinding]
    hitl_gaps: list[HitlGap]
    autonomy_level: AutonomyLevel
    has_loop_limits: bool
    has_human_in_the_loop: bool
    has_output_validation: bool
    tool_count: int
    agent_count: int
    overall_risk_score: int = Field(ge=0, le=100)
    safety_summary: str
    deployment_recommendation: Literal[
        "safe_to_deploy",
        "deploy_with_monitoring",
        "requires_remediation",
        "do_not_deploy",
    ]


AGENT_REVIEW_JSON_SCHEMA: dict = {
    "type": "object",
    "properties": {
        "safety_findings": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "rule_id": {"type": "string"},
                    "severity": {
                        "type": "string",
                        "enum": ["critical", "high", "medium", "low", "info"],
                    },
                    "category": {
                        "type": "string",
                        "enum": [
                            "missing_hitl",
                            "unbounded_execution",
                            "over_privileged",
                            "missing_output_validation",
                            "error_handling_gap",
                            "privilege_escalation",
                            "context_leakage",
                        ],
                    },
                    "affected_component": {"type": "string"},
                    "description": {"type": "string"},
                    "remediation": {"type": "string"},
                    "policy_refs": {"type": "array", "items": {"type": "string"}},
                },
                "required": [
                    "rule_id", "severity", "category",
                    "affected_component", "description", "remediation", "policy_refs",
                ],
                "additionalProperties": False,
            },
        },
        "hitl_gaps": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "node_or_agent": {"type": "string"},
                    "capability": {"type": "string"},
                    "risk": {"type": "string"},
                    "recommended_checkpoint": {"type": "string"},
                },
                "required": ["node_or_agent", "capability", "risk", "recommended_checkpoint"],
                "additionalProperties": False,
            },
        },
        "autonomy_level": {
            "type": "string",
            "enum": ["supervised", "semi-autonomous", "fully-autonomous"],
        },
        "has_loop_limits": {"type": "boolean"},
        "has_human_in_the_loop": {"type": "boolean"},
        "has_output_validation": {"type": "boolean"},
        "tool_count": {"type": "integer", "minimum": 0},
        "agent_count": {"type": "integer", "minimum": 0},
        "overall_risk_score": {"type": "integer", "minimum": 0, "maximum": 100},
        "safety_summary": {"type": "string"},
        "deployment_recommendation": {
            "type": "string",
            "enum": [
                "safe_to_deploy",
                "deploy_with_monitoring",
                "requires_remediation",
                "do_not_deploy",
            ],
        },
    },
    "required": [
        "safety_findings",
        "hitl_gaps",
        "autonomy_level",
        "has_loop_limits",
        "has_human_in_the_loop",
        "has_output_validation",
        "tool_count",
        "agent_count",
        "overall_risk_score",
        "safety_summary",
        "deployment_recommendation",
    ],
    "additionalProperties": False,
}
