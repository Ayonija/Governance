"""
OpenAI Responses API integration for the AI Governance Copilot.

Four analysis capabilities, each using function calling + structured outputs:

    analyse_risk        — aggregate risk scoring with attack vectors + compliance mapping
    evaluate_prompt     — deep prompt injection, PII, safety control, override-attempt analysis
    review_tool_calls   — per-call authorisation, injection, exfiltration, destructive-op review
    review_agent        — full agent workflow safety review (HITL gaps, bounds, privilege, OWASP)

Shared infrastructure:
    ResponsesClient     — retry, circuit breaker, OTel, structured logging
    CallUsage           — token counts, latency, function-call-round metrics

Example:
    from app.infrastructure.ai.responses import evaluate_prompt, CallUsage

    result, usage = await evaluate_prompt({"prompt": my_prompt_text})
    print(result.overall_risk_score, usage.total_tokens)
"""

from .agent_reviewer import review_agent as review_agent
from .client import CallUsage as CallUsage
from .client import CircuitBreakerOpenError as CircuitBreakerOpenError
from .client import ResponsesClient as ResponsesClient
from .client import ResponsesClientError as ResponsesClientError
from .client import get_responses_client as get_responses_client
from .prompt_evaluator import evaluate_prompt as evaluate_prompt
from .risk_analyser import analyse_risk as analyse_risk
from .schemas import AgentReviewResult as AgentReviewResult
from .schemas import PromptEvaluationResult as PromptEvaluationResult
from .schemas import RiskAnalysisResult as RiskAnalysisResult
from .schemas import ToolCallReviewResult as ToolCallReviewResult
from .tool_call_reviewer import ToolCall as ToolCall
from .tool_call_reviewer import ToolCallReviewContext as ToolCallReviewContext
from .tool_call_reviewer import review_tool_calls as review_tool_calls

__all__ = [
    # Client
    "ResponsesClient",
    "get_responses_client",
    "CallUsage",
    "ResponsesClientError",
    "CircuitBreakerOpenError",
    # Analysers
    "analyse_risk",
    "evaluate_prompt",
    "review_tool_calls",
    "review_agent",
    # Input types
    "ToolCall",
    "ToolCallReviewContext",
    # Result schemas
    "RiskAnalysisResult",
    "PromptEvaluationResult",
    "ToolCallReviewResult",
    "AgentReviewResult",
]
