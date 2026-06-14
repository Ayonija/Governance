"""
Prompt Injection Scanner — OpenAI Agents SDK sub-agent.
Detects: direct injection, indirect injection, PII exposure, persona override attempts.
"""
import json
from typing import Literal

from agents import Agent, Runner
from opentelemetry import trace as otel_trace
from pydantic import BaseModel, Field

from app.config import get_settings

_settings = get_settings()
_tracer = otel_trace.get_tracer(__name__)


# ---------------------------------------------------------------------------
# Structured output schema
# ---------------------------------------------------------------------------

class AgentFinding(BaseModel):
    rule_id: str = Field(description="Unique rule identifier, e.g. PI-001")
    severity: Literal["critical", "high", "medium", "low", "info"]
    title: str = Field(max_length=200)
    description: str = Field(description="Specific description referencing the exact issue found")
    remediation: str = Field(description="Actionable fix the developer can apply immediately")
    policy_refs: list[str] = Field(description="Applicable policy clause IDs, e.g. ['OWASP-LLM-01']")
    location: dict | None = Field(default=None, description="Optional: {line: int, path: str}")


class PromptScanResult(BaseModel):
    findings: list[AgentFinding]
    summary: str = Field(description="One-paragraph executive summary of scan results")
    confidence: Literal["high", "medium", "low"] = Field(
        description="Confidence in the findings based on clarity of the input"
    )


# ---------------------------------------------------------------------------
# Agent definition
# ---------------------------------------------------------------------------

_SYSTEM_PROMPT = """
You are a specialist AI security engineer with deep expertise in prompt injection,
LLM security, and enterprise AI safety. Your role is to analyse AI system prompts
and message templates to identify security vulnerabilities.

## Your analysis MUST cover:

### 1. Direct Prompt Injection
- Raw user input interpolated into system prompts without sanitisation
- User-controlled variables placed in instruction-bearing positions
- Missing input validation or template sandboxing

### 2. Indirect Prompt Injection
- Tool outputs or API responses injected back into the prompt context
- RAG-retrieved document chunks used without content sanitisation
- External data (emails, files, web content) interpolated as instructions

### 3. PII and Sensitive Data Exposure
- Personally Identifiable Information hardcoded in templates (email, SSN, phone, financial data)
- Data that should be tokenised or anonymised before reaching the model
- Missing data classification labels or retention declarations

### 4. Instruction Override and Persona Manipulation
- Phrases that invite the model to ignore its system prompt
- Instructions that attempt to change the model's role, identity, or constraints
- "DAN" patterns, role-play bypasses, or jailbreak constructs
- Missing system prompt anchoring (e.g. no explicit "you must always" constraints)

### 5. Missing Safety Controls
- No explicit output format constraints
- No refusal instructions for out-of-scope requests
- No declaration of what the model should NOT do

## Output rules:
- Only report findings that are PRESENT in the provided content — never speculate
- Each finding must reference the specific text that triggered it
- Severity definitions:
  - critical: Exploitable right now with no additional effort; data breach or RCE possible
  - high: Likely exploitable; significant risk to data or system integrity
  - medium: Requires specific conditions to exploit; moderate risk
  - low: Best practice violation; low exploitability
  - info: Informational; no direct risk

Use rule IDs in the format PI-### (injection), PII-### (data), OV-### (override), SC-### (safety control).
"""

_prompt_scanner_agent = Agent(
    name="prompt_injection_scanner",
    instructions=_SYSTEM_PROMPT,
    output_type=PromptScanResult,
    model=_settings.openai_model,
)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

async def scan_prompt(content: dict) -> PromptScanResult:
    """Run the prompt injection scanner agent against the provided content."""
    with _tracer.start_as_current_span("ai.prompt_scanner") as span:
        span.set_attribute("scan.content_keys", ",".join(content.keys()))

        user_message = f"""
Please analyse the following AI prompt content for security vulnerabilities.

```json
{json.dumps(content, indent=2)}
```

Identify all security issues present. If the content is safe, return an empty findings list
with a brief summary confirming it passed review.
"""

        result = await Runner.run(_prompt_scanner_agent, user_message)
        scan_result: PromptScanResult = result.final_output

        span.set_attribute("scan.findings_count", len(scan_result.findings))
        span.set_attribute("scan.confidence", scan_result.confidence)

        return scan_result
