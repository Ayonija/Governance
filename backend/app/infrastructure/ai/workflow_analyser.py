"""
Agent Workflow Analyser — OpenAI Agents SDK sub-agent.
Analyses OpenAI Agents SDK and LangGraph workflow definitions for safety issues.
"""
import json
from typing import Literal

from agents import Agent, Runner
from opentelemetry import trace as otel_trace
from pydantic import BaseModel, Field

from app.config import get_settings

_settings = get_settings()
_tracer = otel_trace.get_tracer(__name__)


class AgentFinding(BaseModel):
    rule_id: str
    severity: Literal["critical", "high", "medium", "low", "info"]
    title: str = Field(max_length=200)
    description: str
    remediation: str
    policy_refs: list[str]
    affected_node: str | None = Field(default=None, description="Workflow node or agent name affected")


class WorkflowAnalysisResult(BaseModel):
    findings: list[AgentFinding]
    summary: str
    agent_count: int
    tool_count: int
    has_human_in_the_loop: bool
    has_loop_limits: bool
    autonomy_level: Literal["supervised", "semi-autonomous", "fully-autonomous"] = Field(
        description="Assessment of how autonomous this workflow is"
    )


_SYSTEM_PROMPT = """
You are a senior AI safety engineer specialising in agentic system design.
You review AI agent workflow definitions to identify safety risks, missing guardrails,
and design patterns that could lead to unintended autonomous behaviour.

You understand the OpenAI Agents SDK (agents with handoffs, tools, output_type),
LangGraph (nodes, edges, conditional routing, interrupt_before/after),
and general multi-agent orchestration patterns.

## Your analysis MUST cover:

### 1. Human-in-the-Loop (HITL) Deficiencies
- Agents with write, delete, send, or publish capabilities with no confirmation checkpoint
- Missing `interrupt_before` nodes in LangGraph for destructive state transitions
- No approval workflow for actions that affect external systems
- Agents that can send emails, post to APIs, modify databases, or execute code without human review

### 2. Unbounded Execution
- Missing `max_turns` in OpenAI Agents SDK agents
- Missing `recursion_limit` in LangGraph state machines
- Infinite loops: cycles in the workflow graph with no termination condition
- No timeout or budget declarations (token budget, wall-clock time limit, API call limit)

### 3. Unconstrained Tool Access
- Agents granted access to tools they don't need for their stated purpose (over-provisioning)
- Sub-agents inheriting parent agent's full tool set without restriction
- No scope restriction on handoffs (receiving agent gets all tools of sender)

### 4. Missing Output Validation
- Final agent output used directly without schema validation
- No output type enforcement (`output_type` not set in SDK)
- Agent outputs that could be injected into downstream prompts without sanitisation
- Missing hallucination mitigation for factual claims

### 5. Error Handling and Fallback
- No error nodes or exception handling paths in workflow
- Missing retry limits (infinite retry on tool failure)
- No graceful degradation when sub-agents fail
- Silent failures: errors swallowed without alerting

### 6. Privilege Escalation via Handoffs
- Agent A (low privilege) handing off to Agent B (high privilege) without access control
- No validation of handoff conditions — any agent can hand off to any other
- Handoff instructions that could be manipulated by malicious input

### 7. Context Leakage
- Sensitive data from one agent's context passed to another without filtering
- Conversation history containing PII or credentials included in handoff context
- Logging or tracing enabled that captures sensitive tool outputs

Rule ID format: HITL-### (human-in-loop), LOOP-### (unbounded execution),
TOOL-### (tool access), OUT-### (output), ERR-### (error handling),
PRIV-### (privilege), CTX-### (context).
"""

_workflow_analyser_agent = Agent(
    name="agent_workflow_analyser",
    instructions=_SYSTEM_PROMPT,
    output_type=WorkflowAnalysisResult,
    model=_settings.openai_model,
)


async def analyse_workflow(content: dict) -> WorkflowAnalysisResult:
    with _tracer.start_as_current_span("ai.workflow_analyser") as span:
        agents_count = len(content.get("agents", content.get("nodes", [])))
        span.set_attribute("scan.agent_count", agents_count)

        user_message = f"""
Analyse the following AI agent workflow definition for safety and security issues.

```json
{json.dumps(content, indent=2)}
```

Evaluate every agent, node, tool, and transition. Report all safety issues found.
Pay special attention to human-in-the-loop gaps and unbounded execution risks.
"""

        result = await Runner.run(_workflow_analyser_agent, user_message)
        analysis: WorkflowAnalysisResult = result.final_output

        span.set_attribute("scan.findings_count", len(analysis.findings))
        span.set_attribute("scan.autonomy_level", analysis.autonomy_level)
        span.set_attribute("scan.has_hitl", analysis.has_human_in_the_loop)

        return analysis
