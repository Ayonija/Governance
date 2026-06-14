"""
Concrete repository implementations — translate between SQLAlchemy models and domain entities.
"""
import uuid
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities import Approval, AuditEntry, Finding, FindingLocation, Report, Scan
from app.domain.ports import (
    ApprovalRepository,
    AuditRepository,
    FindingRepository,
    ReportRepository,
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
from app.infrastructure.database.models import (
    ApprovalModel,
    AuditLogModel,
    FindingModel,
    ReportModel,
    ScanModel,
)


def _scan_to_domain(m: ScanModel) -> Scan:
    return Scan(
        id=m.id,
        tenant_id=m.tenant_id,
        type=ScanType(m.type),
        status=ScanStatus(m.status),
        input_hash=m.input_hash,
        input_payload=m.input_payload,
        metadata=m.metadata_,
        policy_ids=m.policy_ids or [],
        submitted_at=m.submitted_at,
        submitted_by=m.submitted_by,
        risk_score=m.risk_score,
        error=m.error,
        started_at=m.started_at,
        completed_at=m.completed_at,
    )


def _finding_to_domain(m: FindingModel) -> Finding:
    loc = None
    if m.location:
        loc = FindingLocation(**m.location)
    return Finding(
        id=m.id,
        scan_id=m.scan_id,
        tenant_id=m.tenant_id,
        rule_id=m.rule_id,
        severity=Severity(m.severity),
        title=m.title,
        description=m.description,
        remediation=m.remediation,
        policy_refs=m.policy_refs or [],
        status=FindingStatus(m.status),
        location=loc,
        created_at=m.created_at,
    )


def _approval_to_domain(m: ApprovalModel) -> Approval:
    return Approval(
        id=m.id,
        tenant_id=m.tenant_id,
        scan_id=m.scan_id,
        status=ApprovalStatus(m.status),
        required_role=m.required_role,
        created_at=m.created_at,
        reviewer_id=m.reviewer_id,
        decision_at=m.decision_at,
        rationale=m.rationale,
    )


class SqlScanRepository(ScanRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save(self, scan: Scan) -> Scan:
        model = ScanModel(
            id=scan.id,
            tenant_id=scan.tenant_id,
            submitted_by=scan.submitted_by,
            type=scan.type.value,
            status=scan.status.value,
            input_hash=scan.input_hash,
            input_payload=scan.input_payload,
            metadata_=scan.metadata,
            policy_ids=scan.policy_ids,
            submitted_at=scan.submitted_at,
        )
        self._session.add(model)
        await self._session.flush()
        return scan

    async def get_by_id(self, scan_id: UUID, tenant_id: UUID) -> Scan | None:
        result = await self._session.execute(
            select(ScanModel).where(ScanModel.id == scan_id, ScanModel.tenant_id == tenant_id)
        )
        model = result.scalar_one_or_none()
        return _scan_to_domain(model) if model else None

    async def get_by_hash(self, input_hash: str, tenant_id: UUID) -> Scan | None:
        result = await self._session.execute(
            select(ScanModel)
            .where(ScanModel.input_hash == input_hash, ScanModel.tenant_id == tenant_id)
            .order_by(ScanModel.submitted_at.desc())
            .limit(1)
        )
        model = result.scalar_one_or_none()
        return _scan_to_domain(model) if model else None

    async def list_by_tenant(
        self,
        tenant_id: UUID,
        *,
        status: ScanStatus | None = None,
        scan_type: ScanType | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[Scan], int]:
        q = select(ScanModel).where(ScanModel.tenant_id == tenant_id)
        count_q = select(func.count(ScanModel.id)).where(ScanModel.tenant_id == tenant_id)

        if status:
            q = q.where(ScanModel.status == status.value)
            count_q = count_q.where(ScanModel.status == status.value)
        if scan_type:
            q = q.where(ScanModel.type == scan_type.value)
            count_q = count_q.where(ScanModel.type == scan_type.value)

        total = (await self._session.execute(count_q)).scalar_one()
        rows = (await self._session.execute(q.order_by(ScanModel.submitted_at.desc()).offset(offset).limit(limit))).scalars().all()
        return [_scan_to_domain(r) for r in rows], total

    async def update_status(self, scan: Scan) -> None:
        result = await self._session.execute(
            select(ScanModel).where(ScanModel.id == scan.id)
        )
        model = result.scalar_one()
        model.status = scan.status.value
        model.risk_score = scan.risk_score
        model.error = scan.error
        model.started_at = scan.started_at
        model.completed_at = scan.completed_at
        await self._session.flush()


class SqlFindingRepository(FindingRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save_bulk(self, findings: list[Finding]) -> list[Finding]:
        models = [
            FindingModel(
                id=f.id,
                scan_id=f.scan_id,
                tenant_id=f.tenant_id,
                rule_id=f.rule_id,
                severity=f.severity.value,
                title=f.title,
                description=f.description,
                remediation=f.remediation,
                policy_refs=f.policy_refs,
                location={"line": f.location.line, "column": f.location.column, "path": f.location.path}
                if f.location
                else None,
                status=f.status.value,
                created_at=f.created_at,
            )
            for f in findings
        ]
        self._session.add_all(models)
        await self._session.flush()
        return findings

    async def get_by_id(self, finding_id: UUID, tenant_id: UUID) -> Finding | None:
        result = await self._session.execute(
            select(FindingModel).where(FindingModel.id == finding_id, FindingModel.tenant_id == tenant_id)
        )
        model = result.scalar_one_or_none()
        return _finding_to_domain(model) if model else None

    async def list_by_scan(self, scan_id: UUID, tenant_id: UUID) -> list[Finding]:
        result = await self._session.execute(
            select(FindingModel)
            .where(FindingModel.scan_id == scan_id, FindingModel.tenant_id == tenant_id)
            .order_by(FindingModel.severity)
        )
        return [_finding_to_domain(r) for r in result.scalars().all()]

    async def list_by_tenant(
        self,
        tenant_id: UUID,
        *,
        status: FindingStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[Finding], int]:
        q = select(FindingModel).where(FindingModel.tenant_id == tenant_id)
        count_q = select(func.count(FindingModel.id)).where(FindingModel.tenant_id == tenant_id)

        if status:
            q = q.where(FindingModel.status == status.value)
            count_q = count_q.where(FindingModel.status == status.value)

        total = (await self._session.execute(count_q)).scalar_one()
        rows = (await self._session.execute(q.offset(offset).limit(limit))).scalars().all()
        return [_finding_to_domain(r) for r in rows], total

    async def update(self, finding: Finding) -> None:
        result = await self._session.execute(select(FindingModel).where(FindingModel.id == finding.id))
        model = result.scalar_one()
        model.status = finding.status.value
        await self._session.flush()


class SqlApprovalRepository(ApprovalRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save(self, approval: Approval) -> Approval:
        model = ApprovalModel(
            id=approval.id,
            tenant_id=approval.tenant_id,
            scan_id=approval.scan_id,
            status=approval.status.value,
            required_role=approval.required_role,
            created_at=approval.created_at,
        )
        self._session.add(model)
        await self._session.flush()
        return approval

    async def get_by_id(self, approval_id: UUID, tenant_id: UUID) -> Approval | None:
        result = await self._session.execute(
            select(ApprovalModel).where(ApprovalModel.id == approval_id, ApprovalModel.tenant_id == tenant_id)
        )
        model = result.scalar_one_or_none()
        return _approval_to_domain(model) if model else None

    async def get_by_scan(self, scan_id: UUID, tenant_id: UUID) -> Approval | None:
        result = await self._session.execute(
            select(ApprovalModel).where(ApprovalModel.scan_id == scan_id, ApprovalModel.tenant_id == tenant_id)
        )
        model = result.scalar_one_or_none()
        return _approval_to_domain(model) if model else None

    async def list_pending(self, tenant_id: UUID) -> list[Approval]:
        result = await self._session.execute(
            select(ApprovalModel)
            .where(ApprovalModel.tenant_id == tenant_id, ApprovalModel.status == "pending")
            .order_by(ApprovalModel.created_at)
        )
        return [_approval_to_domain(r) for r in result.scalars().all()]

    async def update(self, approval: Approval) -> None:
        result = await self._session.execute(select(ApprovalModel).where(ApprovalModel.id == approval.id))
        model = result.scalar_one()
        model.status = approval.status.value
        model.reviewer_id = approval.reviewer_id
        model.decision_at = approval.decision_at
        model.rationale = approval.rationale
        await self._session.flush()


class SqlAuditRepository(AuditRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def append(self, entry: AuditEntry) -> None:
        model = AuditLogModel(
            tenant_id=entry.tenant_id,
            actor_id=entry.actor_id,
            actor_type=entry.actor_type,
            event_type=entry.event_type.value,
            resource_type=entry.resource_type,
            resource_id=entry.resource_id,
            payload=entry.payload,
            ip_address=entry.ip_address,
            created_at=entry.created_at,
        )
        self._session.add(model)
        await self._session.flush()

    async def list_by_tenant(
        self, tenant_id: UUID, *, limit: int = 100, offset: int = 0
    ) -> list[AuditEntry]:
        result = await self._session.execute(
            select(AuditLogModel)
            .where(AuditLogModel.tenant_id == tenant_id)
            .order_by(AuditLogModel.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return [
            AuditEntry(
                id=r.id,
                tenant_id=r.tenant_id,
                event_type=AuditEventType(r.event_type),
                resource_type=r.resource_type,
                payload=r.payload,
                created_at=r.created_at,
                actor_id=r.actor_id,
                actor_type=r.actor_type,
                resource_id=r.resource_id,
                ip_address=r.ip_address,
            )
            for r in result.scalars().all()
        ]


class SqlReportRepository(ReportRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save(self, report: Report) -> Report:
        model = ReportModel(
            id=report.id,
            tenant_id=report.tenant_id,
            generated_by=report.generated_by,
            title=report.title,
            scan_ids=[str(sid) for sid in report.scan_ids],
            policy_ids=report.policy_ids,
            summary=report.summary,
            findings_by_severity=report.findings_by_severity,
            generated_at=report.generated_at,
        )
        self._session.add(model)
        await self._session.flush()
        return report

    async def get_by_id(self, report_id: UUID, tenant_id: UUID) -> Report | None:
        result = await self._session.execute(
            select(ReportModel).where(ReportModel.id == report_id, ReportModel.tenant_id == tenant_id)
        )
        m = result.scalar_one_or_none()
        if not m:
            return None
        return Report(
            id=m.id,
            tenant_id=m.tenant_id,
            scan_ids=[uuid.UUID(sid) for sid in m.scan_ids],
            title=m.title,
            policy_ids=m.policy_ids,
            summary=m.summary,
            findings_by_severity=m.findings_by_severity,
            generated_at=m.generated_at,
            generated_by=m.generated_by,
            storage_key=m.storage_key,
        )

    async def list_by_tenant(self, tenant_id: UUID, *, limit: int = 20, offset: int = 0) -> list[Report]:
        result = await self._session.execute(
            select(ReportModel)
            .where(ReportModel.tenant_id == tenant_id)
            .order_by(ReportModel.generated_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return [
            Report(
                id=m.id,
                tenant_id=m.tenant_id,
                scan_ids=[uuid.UUID(sid) for sid in m.scan_ids],
                title=m.title,
                policy_ids=m.policy_ids,
                summary=m.summary,
                findings_by_severity=m.findings_by_severity,
                generated_at=m.generated_at,
                generated_by=m.generated_by,
                storage_key=m.storage_key,
            )
            for m in result.scalars().all()
        ]
