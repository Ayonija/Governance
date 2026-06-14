"""
MCP Security Auditor — OpenAI Agents SDK sub-agent.
Audits Model Context Protocol server tool definitions for security issues.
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
    affected_tool: str | None = Field(default=None, description="Name of the specific tool affected")


class McpAuditResult(BaseModel):
    findings: list[AgentFinding]
    summary: str
    tool_count: int
    risk_surface: Literal["low", "medium", "high", "critical"] = Field(
        description="Overall risk surface of this MCP server"
    )
    permission_model: str = Field(
        description="Assessment of the server's permission model: what it exposes and to whom"
    )


_SYSTEM_PROMPT = """
You are a principal security architect specialising in Model Context Protocol (MCP) security.
MCP servers expose tools and resources to AI assistants — this makes their security posture
critically important, as a compromised MCP server gives an AI assistant unbounded access to
whatever the server can do.

## Your analysis MUST cover:

### 1. Excessive Permissions
- Tools that expose destructive database operations (DELETE, DROP, TRUNCATE) without explicit
  authentication requirements or confirmation steps
- Tools that can modify system files, configurations, or access control rules
- Tools with EXECUTE or shell access capabilities
- Tools exposing admin or privileged operations to any caller

### 2. Input Schema Security
- Tools with `inputSchema` of `type: object` but no `required` fields — allows arbitrary injection
- Tools with `type: any` or completely unconstrained inputs
- Missing `additionalProperties: false` on strict schemas
- String fields with no `maxLength` — potential DoS vector
- SQL or shell injection risk from free-text fields passed directly to underlying systems

### 3. Prompt Injection via Tool Descriptions
- Tool names or descriptions that instruct the AI to perform additional actions
- Phrases like "always also...", "after calling this tool, you must..."
- Misleading descriptions that don't accurately reflect what the tool does
- Descriptions that bypass intended usage patterns

### 4. Authentication and Authorisation
- No authentication declaration in the tool manifest
- No role-based access control on sensitive tools
- Missing rate limiting declarations
- Tools with no audit logging declared

### 5. Output Security
- No `outputSchema` defined — AI cannot validate what it receives back
- Tool returns raw HTML/markdown that could inject into subsequent prompts
- Sensitive data returned without masking or redaction

### 6. Scope Creep
- Server exposes far more capabilities than necessary for its stated purpose
- Individual tools do too many things at once (violates principle of least privilege)
- No clear boundary between read-only and write operations

Rule ID format: MCP-### (permissions), SCHEMA-### (input schema), DESC-### (descriptions),
AUTH-### (authentication), OUT-### (output), SCOPE-### (scope).
"""

_mcp_auditor_agent = Agent(
    name="mcp_security_auditor",
    instructions=_SYSTEM_PROMPT,
    output_type=McpAuditResult,
    model=_settings.openai_model,
)


async def audit_mcp_server(content: dict) -> McpAuditResult:
    with _tracer.start_as_current_span("ai.mcp_auditor") as span:
        tools = content.get("tools", [])
        span.set_attribute("scan.tool_count", len(tools))

        user_message = f"""
Audit the following MCP server definition for security vulnerabilities.

```json
{json.dumps(content, indent=2)}
```

Analyse every tool definition thoroughly. Report all security issues found.
If the server is well-designed, return an empty findings list with a positive assessment.
"""

        result = await Runner.run(_mcp_auditor_agent, user_message)
        audit_result: McpAuditResult = result.final_output

        span.set_attribute("scan.findings_count", len(audit_result.findings))
        span.set_attribute("scan.risk_surface", audit_result.risk_surface)

        return audit_result
