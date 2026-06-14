"""
Dependency injection — wires infrastructure implementations to domain ports.
FastAPI endpoints declare these as Depends() parameters.
"""
import asyncio
from collections import defaultdict
from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.use_cases import (
    ApproveUseCase,
    ExecuteScanUseCase,
    GenerateReportUseCase,
    GetScanUseCase,
    ListFindingsUseCase,
    ListScansUseCase,
    RejectUseCase,
    SubmitScanUseCase,
    UpdateFindingStatusUseCase,
)
from app.infrastructure.ai.orchestrator import ScanOrchestrator
from app.infrastructure.database.repositories import (
    SqlApprovalRepository,
    SqlAuditRepository,
    SqlFindingRepository,
    SqlReportRepository,
    SqlScanRepository,
)
from app.infrastructure.database.session import get_db_session


# ---------------------------------------------------------------------------
# Repo factory helpers
# ---------------------------------------------------------------------------

async def _get_scan_repo(session: Annotated[AsyncSession, Depends(get_db_session)]) -> SqlScanRepository:
    return SqlScanRepository(session)


async def _get_finding_repo(session: Annotated[AsyncSession, Depends(get_db_session)]) -> SqlFindingRepository:
    return SqlFindingRepository(session)


async def _get_approval_repo(session: Annotated[AsyncSession, Depends(get_db_session)]) -> SqlApprovalRepository:
    return SqlApprovalRepository(session)


async def _get_audit_repo(session: Annotated[AsyncSession, Depends(get_db_session)]) -> SqlAuditRepository:
    return SqlAuditRepository(session)


async def _get_report_repo(session: Annotated[AsyncSession, Depends(get_db_session)]) -> SqlReportRepository:
    return SqlReportRepository(session)


def _get_scan_engine() -> ScanOrchestrator:
    return ScanOrchestrator()


# ---------------------------------------------------------------------------
# Use case factory deps
# ---------------------------------------------------------------------------

def get_submit_scan_use_case(
    scan_repo: Annotated[SqlScanRepository, Depends(_get_scan_repo)],
    audit_repo: Annotated[SqlAuditRepository, Depends(_get_audit_repo)],
) -> SubmitScanUseCase:
    return SubmitScanUseCase(scan_repo=scan_repo, audit_repo=audit_repo)


def get_execute_scan_use_case(
    scan_repo: Annotated[SqlScanRepository, Depends(_get_scan_repo)],
    finding_repo: Annotated[SqlFindingRepository, Depends(_get_finding_repo)],
    approval_repo: Annotated[SqlApprovalRepository, Depends(_get_approval_repo)],
    audit_repo: Annotated[SqlAuditRepository, Depends(_get_audit_repo)],
    engine: Annotated[ScanOrchestrator, Depends(_get_scan_engine)],
) -> ExecuteScanUseCase:
    return ExecuteScanUseCase(
        scan_repo=scan_repo,
        finding_repo=finding_repo,
        approval_repo=approval_repo,
        audit_repo=audit_repo,
        scan_engine=engine,
    )


def get_get_scan_use_case(
    scan_repo: Annotated[SqlScanRepository, Depends(_get_scan_repo)],
    finding_repo: Annotated[SqlFindingRepository, Depends(_get_finding_repo)],
    approval_repo: Annotated[SqlApprovalRepository, Depends(_get_approval_repo)],
) -> GetScanUseCase:
    return GetScanUseCase(scan_repo=scan_repo, finding_repo=finding_repo, approval_repo=approval_repo)


def get_list_scans_use_case(
    scan_repo: Annotated[SqlScanRepository, Depends(_get_scan_repo)],
) -> ListScansUseCase:
    return ListScansUseCase(scan_repo=scan_repo)


def get_list_findings_use_case(
    finding_repo: Annotated[SqlFindingRepository, Depends(_get_finding_repo)],
) -> ListFindingsUseCase:
    return ListFindingsUseCase(finding_repo=finding_repo)


def get_update_finding_use_case(
    finding_repo: Annotated[SqlFindingRepository, Depends(_get_finding_repo)],
    audit_repo: Annotated[SqlAuditRepository, Depends(_get_audit_repo)],
) -> UpdateFindingStatusUseCase:
    return UpdateFindingStatusUseCase(finding_repo=finding_repo, audit_repo=audit_repo)


def get_approve_use_case(
    approval_repo: Annotated[SqlApprovalRepository, Depends(_get_approval_repo)],
    audit_repo: Annotated[SqlAuditRepository, Depends(_get_audit_repo)],
) -> ApproveUseCase:
    return ApproveUseCase(approval_repo=approval_repo, audit_repo=audit_repo)


def get_reject_use_case(
    approval_repo: Annotated[SqlApprovalRepository, Depends(_get_approval_repo)],
    audit_repo: Annotated[SqlAuditRepository, Depends(_get_audit_repo)],
) -> RejectUseCase:
    return RejectUseCase(approval_repo=approval_repo, audit_repo=audit_repo)


def get_generate_report_use_case(
    scan_repo: Annotated[SqlScanRepository, Depends(_get_scan_repo)],
    finding_repo: Annotated[SqlFindingRepository, Depends(_get_finding_repo)],
    report_repo: Annotated[SqlReportRepository, Depends(_get_report_repo)],
    audit_repo: Annotated[SqlAuditRepository, Depends(_get_audit_repo)],
) -> GenerateReportUseCase:
    return GenerateReportUseCase(
        scan_repo=scan_repo,
        finding_repo=finding_repo,
        report_repo=report_repo,
        audit_repo=audit_repo,
    )


# ---------------------------------------------------------------------------
# In-memory SSE event bus (swap for Redis pub/sub in production)
# ---------------------------------------------------------------------------

class ScanEventBus:
    def __init__(self) -> None:
        self._channels: dict[str, list[asyncio.Queue[dict | None]]] = defaultdict(list)

    def subscribe(self, scan_id: str) -> asyncio.Queue[dict | None]:
        q: asyncio.Queue[dict | None] = asyncio.Queue()
        self._channels[scan_id].append(q)
        return q

    def unsubscribe(self, scan_id: str, q: asyncio.Queue[dict | None]) -> None:
        try:
            self._channels[scan_id].remove(q)
        except ValueError:
            pass
        if not self._channels[scan_id]:
            del self._channels[scan_id]

    async def publish(self, scan_id: str, event: dict | None) -> None:
        for q in list(self._channels.get(scan_id, [])):
            await q.put(event)


_event_bus = ScanEventBus()


def get_event_bus() -> ScanEventBus:
    return _event_bus
