"""
Use cases — pure business logic. No HTTP, no ORM, no OpenAI imports.
Each use case takes domain ports as constructor arguments (injected by the API layer).
"""
import hashlib
import json
from dataclasses import dataclass
from uuid import UUID

from opentelemetry import trace as otel_trace

from app.domain.entities import Approval, AuditEntry, Finding, Report, Scan
from app.domain.ports import (
    ApprovalRepository,
    AuditRepository,
    FindingRepository,
    ReportRepository,
    ScanEngine,
    ScanRepository,
)
from app.domain.value_objects import (
    ApprovalStatus,
    AuditEventType,
    FindingStatus,
    ScanStatus,
    ScanType,
    Severity,
)

_tracer = otel_trace.get_tracer(__name__)


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------

class NotFoundError(Exception):
    def __init__(self, resource: str, resource_id: str) -> None:
        super().__init__(f"{resource} {resource_id} not found")
        self.resource = resource
        self.resource_id = resource_id


class PermissionError(Exception):
    pass


class ValidationError(Exception):
    pass


class AlreadyDecidedError(Exception):
    pass


# ---------------------------------------------------------------------------
# Submit Scan
# ---------------------------------------------------------------------------

@dataclass
class SubmitScanCommand:
    tenant_id: UUID
    scan_type: ScanType
    content: dict
    metadata: dict
    policy_ids: list[str]
    submitted_by: UUID | None = None


@dataclass
class SubmitScanResult:
    scan: Scan
    is_duplicate: bool


class SubmitScanUseCase:
    def __init__(self, scan_repo: ScanRepository, audit_repo: AuditRepository) -> None:
        self._scans = scan_repo
        self._audit = audit_repo

    async def execute(self, cmd: SubmitScanCommand) -> SubmitScanResult:
        with _tracer.start_as_current_span("use_case.submit_scan"):
            input_hash = hashlib.sha256(
                json.dumps(cmd.content, sort_keys=True).encode()
            ).hexdigest()

            existing = await self._scans.get_by_hash(input_hash, cmd.tenant_id)
            if existing and existing.status == ScanStatus.COMPLETE:
                return SubmitScanResult(scan=existing, is_duplicate=True)

            scan = Scan.create(
                tenant_id=cmd.tenant_id,
                scan_type=cmd.scan_type,
                input_hash=input_hash,
                input_payload=cmd.content,
                metadata=cmd.metadata,
                policy_ids=cmd.policy_ids,
                submitted_by=cmd.submitted_by,
            )
            await self._scans.save(scan)

            await self._audit.append(
                AuditEntry.create(
                    tenant_id=cmd.tenant_id,
                    event_type=AuditEventType.SCAN_SUBMITTED,
                    resource_type="scan",
                    resource_id=scan.id,
                    actor_id=cmd.submitted_by,
                    payload={"scan_type": scan.type.value, "policy_ids": scan.policy_ids},
                )
            )

            return SubmitScanResult(scan=scan, is_duplicate=False)


# ---------------------------------------------------------------------------
# Execute Scan Job (called by background worker)
# ---------------------------------------------------------------------------

APPROVAL_THRESHOLD = Severity.CRITICAL


class ExecuteScanUseCase:
    def __init__(
        self,
        scan_repo: ScanRepository,
        finding_repo: FindingRepository,
        approval_repo: ApprovalRepository,
        audit_repo: AuditRepository,
        scan_engine: ScanEngine,
    ) -> None:
        self._scans = scan_repo
        self._findings = finding_repo
        self._approvals = approval_repo
        self._audit = audit_repo
        self._engine = scan_engine

    async def execute(self, scan_id: UUID, tenant_id: UUID) -> tuple[list[Finding], int]:
        with _tracer.start_as_current_span("use_case.execute_scan") as span:
            scan = await self._scans.get_by_id(scan_id, tenant_id)
            if not scan:
                raise NotFoundError("Scan", str(scan_id))

            span.set_attribute("scan.type", scan.type.value)

            scan.start()
            await self._scans.update_status(scan)

            await self._audit.append(
                AuditEntry.create(
                    tenant_id=tenant_id,
                    event_type=AuditEventType.SCAN_STARTED,
                    resource_type="scan",
                    resource_id=scan_id,
                    payload={},
                )
            )

            try:
                findings, risk_score = await self._engine.run(scan)
            except Exception as exc:
                scan.fail(str(exc))
                await self._scans.update_status(scan)
                await self._audit.append(
                    AuditEntry.create(
                        tenant_id=tenant_id,
                        event_type=AuditEventType.SCAN_FAILED,
                        resource_type="scan",
                        resource_id=scan_id,
                        payload={"error": str(exc)},
                    )
                )
                raise

            if findings:
                await self._findings.save_bulk(findings)

            scan.complete(risk_score)
            await self._scans.update_status(scan)

            await self._audit.append(
                AuditEntry.create(
                    tenant_id=tenant_id,
                    event_type=AuditEventType.SCAN_COMPLETED,
                    resource_type="scan",
                    resource_id=scan_id,
                    payload={
                        "risk_score": risk_score,
                        "findings_count": len(findings),
                        "critical_count": sum(1 for f in findings if f.severity == Severity.CRITICAL),
                    },
                )
            )

            # Create approval if critical findings exist
            has_critical = any(f.severity == Severity.CRITICAL for f in findings)
            if has_critical:
                approval = Approval.create(tenant_id=tenant_id, scan_id=scan_id)
                await self._approvals.save(approval)
                await self._audit.append(
                    AuditEntry.create(
                        tenant_id=tenant_id,
                        event_type=AuditEventType.APPROVAL_REQUESTED,
                        resource_type="approval",
                        resource_id=approval.id,
                        payload={"scan_id": str(scan_id)},
                    )
                )

            return findings, risk_score


# ---------------------------------------------------------------------------
# Get Scan
# ---------------------------------------------------------------------------

@dataclass
class ScanDetail:
    scan: Scan
    findings: list[Finding]
    approval: Approval | None


class GetScanUseCase:
    def __init__(
        self,
        scan_repo: ScanRepository,
        finding_repo: FindingRepository,
        approval_repo: ApprovalRepository,
    ) -> None:
        self._scans = scan_repo
        self._findings = finding_repo
        self._approvals = approval_repo

    async def execute(self, scan_id: UUID, tenant_id: UUID) -> ScanDetail:
        scan = await self._scans.get_by_id(scan_id, tenant_id)
        if not scan:
            raise NotFoundError("Scan", str(scan_id))

        findings = await self._findings.list_by_scan(scan_id, tenant_id)
        approval = await self._approvals.get_by_scan(scan_id, tenant_id)

        return ScanDetail(scan=scan, findings=findings, approval=approval)


# ---------------------------------------------------------------------------
# List Scans
# ---------------------------------------------------------------------------

@dataclass
class ListScansQuery:
    tenant_id: UUID
    status: ScanStatus | None = None
    scan_type: ScanType | None = None
    limit: int = 50
    offset: int = 0


class ListScansUseCase:
    def __init__(self, scan_repo: ScanRepository) -> None:
        self._scans = scan_repo

    async def execute(self, query: ListScansQuery) -> tuple[list[Scan], int]:
        return await self._scans.list_by_tenant(
            query.tenant_id,
            status=query.status,
            scan_type=query.scan_type,
            limit=query.limit,
            offset=query.offset,
        )


# ---------------------------------------------------------------------------
# List Findings
# ---------------------------------------------------------------------------

class ListFindingsUseCase:
    def __init__(self, finding_repo: FindingRepository) -> None:
        self._findings = finding_repo

    async def execute(
        self,
        tenant_id: UUID,
        *,
        status: FindingStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[Finding], int]:
        return await self._findings.list_by_tenant(
            tenant_id, status=status, limit=limit, offset=offset
        )


# ---------------------------------------------------------------------------
# Update Finding Status
# ---------------------------------------------------------------------------

class UpdateFindingStatusUseCase:
    def __init__(
        self,
        finding_repo: FindingRepository,
        audit_repo: AuditRepository,
    ) -> None:
        self._findings = finding_repo
        self._audit = audit_repo

    async def execute(
        self,
        finding_id: UUID,
        tenant_id: UUID,
        new_status: FindingStatus,
        actor_id: UUID | None,
    ) -> Finding:
        finding = await self._findings.get_by_id(finding_id, tenant_id)
        if not finding:
            raise NotFoundError("Finding", str(finding_id))

        old_status = finding.status
        match new_status:
            case FindingStatus.SUPPRESSED:
                finding.suppress()
            case FindingStatus.RESOLVED:
                finding.resolve()
            case _:
                raise ValidationError(f"Cannot transition to status {new_status} via this endpoint")

        await self._findings.update(finding)

        event = (
            AuditEventType.FINDING_SUPPRESSED
            if new_status == FindingStatus.SUPPRESSED
            else AuditEventType.FINDING_RESOLVED
        )
        await self._audit.append(
            AuditEntry.create(
                tenant_id=tenant_id,
                event_type=event,
                resource_type="finding",
                resource_id=finding_id,
                actor_id=actor_id,
                payload={"old_status": old_status.value, "new_status": new_status.value},
            )
        )

        return finding


# ---------------------------------------------------------------------------
# Approval
# ---------------------------------------------------------------------------

@dataclass
class ApprovalCommand:
    approval_id: UUID
    tenant_id: UUID
    reviewer_id: UUID
    rationale: str | None = None


class ApproveUseCase:
    def __init__(self, approval_repo: ApprovalRepository, audit_repo: AuditRepository) -> None:
        self._approvals = approval_repo
        self._audit = audit_repo

    async def execute(self, cmd: ApprovalCommand) -> Approval:
        approval = await self._approvals.get_by_id(cmd.approval_id, cmd.tenant_id)
        if not approval:
            raise NotFoundError("Approval", str(cmd.approval_id))
        if approval.status != ApprovalStatus.PENDING:
            raise AlreadyDecidedError(f"Approval is already {approval.status}")

        approval.approve(reviewer_id=cmd.reviewer_id, rationale=cmd.rationale)
        await self._approvals.update(approval)

        await self._audit.append(
            AuditEntry.create(
                tenant_id=cmd.tenant_id,
                event_type=AuditEventType.APPROVAL_APPROVED,
                resource_type="approval",
                resource_id=cmd.approval_id,
                actor_id=cmd.reviewer_id,
                payload={"scan_id": str(approval.scan_id), "rationale": cmd.rationale},
            )
        )
        return approval


class RejectUseCase:
    def __init__(self, approval_repo: ApprovalRepository, audit_repo: AuditRepository) -> None:
        self._approvals = approval_repo
        self._audit = audit_repo

    async def execute(self, cmd: ApprovalCommand) -> Approval:
        if not cmd.rationale:
            raise ValidationError("Rejection requires a rationale")

        approval = await self._approvals.get_by_id(cmd.approval_id, cmd.tenant_id)
        if not approval:
            raise NotFoundError("Approval", str(cmd.approval_id))
        if approval.status != ApprovalStatus.PENDING:
            raise AlreadyDecidedError(f"Approval is already {approval.status}")

        approval.reject(reviewer_id=cmd.reviewer_id, rationale=cmd.rationale)
        await self._approvals.update(approval)

        await self._audit.append(
            AuditEntry.create(
                tenant_id=cmd.tenant_id,
                event_type=AuditEventType.APPROVAL_REJECTED,
                resource_type="approval",
                resource_id=cmd.approval_id,
                actor_id=cmd.reviewer_id,
                payload={"scan_id": str(approval.scan_id), "rationale": cmd.rationale},
            )
        )
        return approval


# ---------------------------------------------------------------------------
# Generate Report
# ---------------------------------------------------------------------------

@dataclass
class GenerateReportCommand:
    tenant_id: UUID
    scan_ids: list[UUID]
    title: str
    policy_ids: list[str]
    generated_by: UUID | None = None


class GenerateReportUseCase:
    def __init__(
        self,
        scan_repo: ScanRepository,
        finding_repo: FindingRepository,
        report_repo: ReportRepository,
        audit_repo: AuditRepository,
    ) -> None:
        self._scans = scan_repo
        self._findings = finding_repo
        self._reports = report_repo
        self._audit = audit_repo

    async def execute(self, cmd: GenerateReportCommand) -> Report:
        with _tracer.start_as_current_span("use_case.generate_report"):
            all_findings: list[Finding] = []
            completed_scans: list[Scan] = []

            for scan_id in cmd.scan_ids:
                scan = await self._scans.get_by_id(scan_id, cmd.tenant_id)
                if not scan:
                    raise NotFoundError("Scan", str(scan_id))
                if scan.status != ScanStatus.COMPLETE:
                    raise ValidationError(f"Scan {scan_id} is not complete (status: {scan.status})")
                completed_scans.append(scan)
                findings = await self._findings.list_by_scan(scan_id, cmd.tenant_id)
                all_findings.extend(findings)

            # Compile summary
            by_severity: dict[str, int] = {s.value: 0 for s in Severity}
            by_status: dict[str, int] = {s.value: 0 for s in FindingStatus}
            by_rule: dict[str, int] = {}

            for f in all_findings:
                by_severity[f.severity.value] += 1
                by_status[f.status.value] += 1
                by_rule[f.rule_id] = by_rule.get(f.rule_id, 0) + 1

            avg_risk = (
                sum(s.risk_score or 0 for s in completed_scans) // len(completed_scans)
                if completed_scans
                else 0
            )

            summary = {
                "total_scans": len(completed_scans),
                "total_findings": len(all_findings),
                "average_risk_score": avg_risk,
                "by_severity": by_severity,
                "by_status": by_status,
                "top_rules": sorted(by_rule.items(), key=lambda x: x[1], reverse=True)[:10],
            }

            report = Report.create(
                tenant_id=cmd.tenant_id,
                scan_ids=cmd.scan_ids,
                title=cmd.title,
                policy_ids=cmd.policy_ids,
                summary=summary,
                findings_by_severity=by_severity,
                generated_by=cmd.generated_by,
            )
            await self._reports.save(report)

            await self._audit.append(
                AuditEntry.create(
                    tenant_id=cmd.tenant_id,
                    event_type=AuditEventType.REPORT_GENERATED,
                    resource_type="report",
                    resource_id=report.id,
                    actor_id=cmd.generated_by,
                    payload={"scan_count": len(cmd.scan_ids), "title": cmd.title},
                )
            )

            return report
