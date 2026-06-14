"""
Domain entities — pure Python dataclasses with no framework dependencies.
All business invariants live here; infrastructure adapts to this layer.
"""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import UUID, uuid4

from app.domain.value_objects import (
    ApprovalStatus,
    AuditEventType,
    FindingStatus,
    ScanStatus,
    ScanType,
    Severity,
)


def _now() -> datetime:
    return datetime.now(tz=timezone.utc)


@dataclass
class FindingLocation:
    line: int | None = None
    column: int | None = None
    path: str | None = None


@dataclass
class Finding:
    id: UUID
    scan_id: UUID
    tenant_id: UUID
    rule_id: str
    severity: Severity
    title: str
    description: str
    remediation: str
    policy_refs: list[str]
    status: FindingStatus
    location: FindingLocation | None
    created_at: datetime

    @classmethod
    def create(
        cls,
        scan_id: UUID,
        tenant_id: UUID,
        rule_id: str,
        severity: Severity,
        title: str,
        description: str,
        remediation: str,
        policy_refs: list[str],
        location: FindingLocation | None = None,
    ) -> "Finding":
        return cls(
            id=uuid4(),
            scan_id=scan_id,
            tenant_id=tenant_id,
            rule_id=rule_id,
            severity=severity,
            title=title,
            description=description,
            remediation=remediation,
            policy_refs=policy_refs,
            status=FindingStatus.OPEN,
            location=location,
            created_at=_now(),
        )

    def suppress(self) -> None:
        self.status = FindingStatus.SUPPRESSED

    def resolve(self) -> None:
        self.status = FindingStatus.RESOLVED


@dataclass
class Scan:
    id: UUID
    tenant_id: UUID
    type: ScanType
    status: ScanStatus
    input_hash: str
    input_payload: dict
    metadata: dict
    policy_ids: list[str]
    submitted_at: datetime
    submitted_by: UUID | None = None
    risk_score: int | None = None
    error: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None

    @classmethod
    def create(
        cls,
        tenant_id: UUID,
        scan_type: ScanType,
        input_hash: str,
        input_payload: dict,
        metadata: dict,
        policy_ids: list[str],
        submitted_by: UUID | None = None,
    ) -> "Scan":
        return cls(
            id=uuid4(),
            tenant_id=tenant_id,
            type=scan_type,
            status=ScanStatus.PENDING,
            input_hash=input_hash,
            input_payload=input_payload,
            metadata=metadata,
            policy_ids=policy_ids,
            submitted_at=_now(),
            submitted_by=submitted_by,
        )

    def start(self) -> None:
        self.status = ScanStatus.RUNNING
        self.started_at = _now()

    def complete(self, risk_score: int) -> None:
        if not 0 <= risk_score <= 100:
            raise ValueError(f"risk_score must be 0–100, got {risk_score}")
        self.status = ScanStatus.COMPLETE
        self.risk_score = risk_score
        self.completed_at = _now()

    def fail(self, error: str) -> None:
        self.status = ScanStatus.FAILED
        self.error = error
        self.completed_at = _now()

    @property
    def duration_ms(self) -> int | None:
        if self.started_at and self.completed_at:
            return int((self.completed_at - self.started_at).total_seconds() * 1000)
        return None


@dataclass
class Approval:
    id: UUID
    tenant_id: UUID
    scan_id: UUID
    status: ApprovalStatus
    required_role: str
    created_at: datetime
    reviewer_id: UUID | None = None
    decision_at: datetime | None = None
    rationale: str | None = None

    @classmethod
    def create(cls, tenant_id: UUID, scan_id: UUID, required_role: str = "reviewer") -> "Approval":
        return cls(
            id=uuid4(),
            tenant_id=tenant_id,
            scan_id=scan_id,
            status=ApprovalStatus.PENDING,
            required_role=required_role,
            created_at=_now(),
        )

    def approve(self, reviewer_id: UUID, rationale: str | None = None) -> None:
        self._assert_pending()
        self.status = ApprovalStatus.APPROVED
        self.reviewer_id = reviewer_id
        self.decision_at = _now()
        self.rationale = rationale

    def reject(self, reviewer_id: UUID, rationale: str) -> None:
        self._assert_pending()
        self.status = ApprovalStatus.REJECTED
        self.reviewer_id = reviewer_id
        self.decision_at = _now()
        self.rationale = rationale

    def _assert_pending(self) -> None:
        if self.status != ApprovalStatus.PENDING:
            raise ValueError(f"Approval is already {self.status}; cannot change decision")


@dataclass
class AuditEntry:
    id: int
    tenant_id: UUID
    event_type: AuditEventType
    resource_type: str
    payload: dict
    created_at: datetime
    actor_id: UUID | None = None
    actor_type: str = "user"
    resource_id: UUID | None = None
    ip_address: str | None = None

    @classmethod
    def create(
        cls,
        tenant_id: UUID,
        event_type: AuditEventType,
        resource_type: str,
        payload: dict,
        actor_id: UUID | None = None,
        resource_id: UUID | None = None,
        ip_address: str | None = None,
    ) -> "AuditEntry":
        return cls(
            id=0,  # assigned by DB
            tenant_id=tenant_id,
            event_type=event_type,
            resource_type=resource_type,
            payload=payload,
            created_at=_now(),
            actor_id=actor_id,
            resource_id=resource_id,
            ip_address=ip_address,
        )


@dataclass
class Report:
    id: UUID
    tenant_id: UUID
    scan_ids: list[UUID]
    title: str
    policy_ids: list[str]
    summary: dict
    findings_by_severity: dict
    generated_at: datetime
    generated_by: UUID | None = None
    storage_key: str | None = None  # S3 key once exported

    @classmethod
    def create(
        cls,
        tenant_id: UUID,
        scan_ids: list[UUID],
        title: str,
        policy_ids: list[str],
        summary: dict,
        findings_by_severity: dict,
        generated_by: UUID | None = None,
    ) -> "Report":
        return cls(
            id=uuid4(),
            tenant_id=tenant_id,
            scan_ids=scan_ids,
            title=title,
            policy_ids=policy_ids,
            summary=summary,
            findings_by_severity=findings_by_severity,
            generated_at=_now(),
            generated_by=generated_by,
        )
