from enum import StrEnum


class ScanType(StrEnum):
    PROMPT = "prompt"
    MCP_SERVER = "mcp_server"
    AGENT_WORKFLOW = "agent_workflow"


class ScanStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETE = "complete"
    FAILED = "failed"


class Severity(StrEnum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"

    @property
    def weight(self) -> int:
        return {"critical": 40, "high": 20, "medium": 10, "low": 3, "info": 1}[self.value]


class FindingStatus(StrEnum):
    OPEN = "open"
    ACKNOWLEDGED = "acknowledged"
    SUPPRESSED = "suppressed"
    RESOLVED = "resolved"


class ApprovalStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class AuditEventType(StrEnum):
    SCAN_SUBMITTED = "scan.submitted"
    SCAN_STARTED = "scan.started"
    SCAN_COMPLETED = "scan.completed"
    SCAN_FAILED = "scan.failed"
    FINDING_SUPPRESSED = "finding.suppressed"
    FINDING_RESOLVED = "finding.resolved"
    APPROVAL_REQUESTED = "approval.requested"
    APPROVAL_APPROVED = "approval.approved"
    APPROVAL_REJECTED = "approval.rejected"
    POLICY_CREATED = "policy.created"
    POLICY_UPDATED = "policy.updated"
    REPORT_GENERATED = "report.generated"
    USER_LOGIN = "user.login"
    API_KEY_CREATED = "api_key.created"
    API_KEY_REVOKED = "api_key.revoked"
