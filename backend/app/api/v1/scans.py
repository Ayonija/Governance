"""
Scan endpoints — submit, list, get, stream (SSE).
"""
import asyncio
import json
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.api.dependencies import (
    ScanEventBus,
    get_event_bus,
    get_execute_scan_use_case,
    get_get_scan_use_case,
    get_list_scans_use_case,
    get_submit_scan_use_case,
)
from app.api.middleware import CurrentUser, get_current_user
from app.application.use_cases import (
    ExecuteScanUseCase,
    GetScanUseCase,
    ListScansUseCase,
    SubmitScanCommand,
    SubmitScanUseCase,
)
from app.domain.value_objects import ScanStatus, ScanType, Severity

router = APIRouter(prefix="/scans", tags=["scans"])


# ---------------------------------------------------------------------------
# Request / response schemas
# ---------------------------------------------------------------------------

class ScanMetadata(BaseModel):
    service_name: str = ""
    environment: str = "development"
    author: str = ""
    git_ref: str = ""


class SubmitScanRequest(BaseModel):
    type: ScanType
    content: dict = Field(..., description="Scan content — prompt text, MCP schema, or workflow definition")
    policy_ids: list[str] = Field(default=["owasp-llm-top10"])
    metadata: ScanMetadata = Field(default_factory=ScanMetadata)


class FindingLocationResponse(BaseModel):
    line: int | None = None
    column: int | None = None
    path: str | None = None


class FindingResponse(BaseModel):
    id: UUID
    rule_id: str
    severity: str
    title: str
    description: str
    remediation: str
    policy_refs: list[str]
    status: str
    location: FindingLocationResponse | None = None


class ApprovalResponse(BaseModel):
    id: UUID
    status: str
    required_role: str
    reviewer_id: UUID | None = None
    decision_at: str | None = None
    rationale: str | None = None


class SeveritySummary(BaseModel):
    critical: int = 0
    high: int = 0
    medium: int = 0
    low: int = 0
    info: int = 0


class ScanResponse(BaseModel):
    id: UUID
    type: str
    status: str
    risk_score: int | None = None
    submitted_at: str
    completed_at: str | None = None
    duration_ms: int | None = None
    severity_summary: SeveritySummary | None = None
    findings: list[FindingResponse] | None = None
    approval: ApprovalResponse | None = None
    is_duplicate: bool = False


class PaginatedScans(BaseModel):
    items: list[ScanResponse]
    total: int
    limit: int
    offset: int


def _severity_summary(findings: list) -> SeveritySummary:
    s = SeveritySummary()
    for f in findings:
        match f.severity:
            case Severity.CRITICAL:
                s.critical += 1
            case Severity.HIGH:
                s.high += 1
            case Severity.MEDIUM:
                s.medium += 1
            case Severity.LOW:
                s.low += 1
            case Severity.INFO:
                s.info += 1
    return s


def _finding_response(f) -> FindingResponse:
    return FindingResponse(
        id=f.id,
        rule_id=f.rule_id,
        severity=f.severity.value,
        title=f.title,
        description=f.description,
        remediation=f.remediation,
        policy_refs=f.policy_refs,
        status=f.status.value,
        location=FindingLocationResponse(
            line=f.location.line,
            column=f.location.column,
            path=f.location.path,
        ) if f.location else None,
    )


# ---------------------------------------------------------------------------
# Background job dispatcher
# ---------------------------------------------------------------------------

async def _dispatch_scan_job(
    scan_id: UUID,
    tenant_id: UUID,
    execute_use_case: ExecuteScanUseCase,
    event_bus: ScanEventBus,
) -> None:
    await event_bus.publish(str(scan_id), {"status": "running"})
    try:
        findings, risk_score = await execute_use_case.execute(scan_id, tenant_id)
        await event_bus.publish(
            str(scan_id),
            {
                "status": "complete",
                "risk_score": risk_score,
                "findings_count": len(findings),
                "severity_summary": _severity_summary(findings).model_dump(),
            },
        )
    except Exception as exc:
        await event_bus.publish(str(scan_id), {"status": "failed", "error": str(exc)})
    finally:
        # Sentinel: tells SSE stream to close
        await event_bus.publish(str(scan_id), None)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post("", response_model=ScanResponse, status_code=status.HTTP_202_ACCEPTED)
async def submit_scan(
    request_body: SubmitScanRequest,
    background_tasks: BackgroundTasks,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    submit_uc: Annotated[SubmitScanUseCase, Depends(get_submit_scan_use_case)],
    execute_uc: Annotated[ExecuteScanUseCase, Depends(get_execute_scan_use_case)],
    event_bus: Annotated[ScanEventBus, Depends(get_event_bus)],
) -> ScanResponse:
    result = await submit_uc.execute(
        SubmitScanCommand(
            tenant_id=user.tenant_id,
            scan_type=request_body.type,
            content=request_body.content,
            metadata=request_body.metadata.model_dump(),
            policy_ids=request_body.policy_ids,
            submitted_by=user.user_id,
        )
    )

    if not result.is_duplicate:
        background_tasks.add_task(
            _dispatch_scan_job,
            result.scan.id,
            user.tenant_id,
            execute_uc,
            event_bus,
        )

    return ScanResponse(
        id=result.scan.id,
        type=result.scan.type.value,
        status=result.scan.status.value,
        submitted_at=result.scan.submitted_at.isoformat(),
        is_duplicate=result.is_duplicate,
    )


@router.get("", response_model=PaginatedScans)
async def list_scans(
    user: Annotated[CurrentUser, Depends(get_current_user)],
    list_uc: Annotated[ListScansUseCase, Depends(get_list_scans_use_case)],
    scan_type: ScanType | None = Query(default=None),
    scan_status: ScanStatus | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, le=100),
    offset: int = Query(default=0, ge=0),
) -> PaginatedScans:
    from app.application.use_cases import ListScansQuery

    scans, total = await list_uc.execute(
        ListScansQuery(
            tenant_id=user.tenant_id,
            status=scan_status,
            scan_type=scan_type,
            limit=limit,
            offset=offset,
        )
    )

    return PaginatedScans(
        items=[
            ScanResponse(
                id=s.id,
                type=s.type.value,
                status=s.status.value,
                risk_score=s.risk_score,
                submitted_at=s.submitted_at.isoformat(),
                completed_at=s.completed_at.isoformat() if s.completed_at else None,
                duration_ms=s.duration_ms,
            )
            for s in scans
        ],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{scan_id}", response_model=ScanResponse)
async def get_scan(
    scan_id: UUID,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    get_uc: Annotated[GetScanUseCase, Depends(get_get_scan_use_case)],
) -> ScanResponse:
    from app.application.use_cases import NotFoundError

    try:
        detail = await get_uc.execute(scan_id, user.tenant_id)
    except NotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan not found")

    approval_resp = None
    if detail.approval:
        a = detail.approval
        approval_resp = ApprovalResponse(
            id=a.id,
            status=a.status.value,
            required_role=a.required_role,
            reviewer_id=a.reviewer_id,
            decision_at=a.decision_at.isoformat() if a.decision_at else None,
            rationale=a.rationale,
        )

    return ScanResponse(
        id=detail.scan.id,
        type=detail.scan.type.value,
        status=detail.scan.status.value,
        risk_score=detail.scan.risk_score,
        submitted_at=detail.scan.submitted_at.isoformat(),
        completed_at=detail.scan.completed_at.isoformat() if detail.scan.completed_at else None,
        duration_ms=detail.scan.duration_ms,
        severity_summary=_severity_summary(detail.findings),
        findings=[_finding_response(f) for f in detail.findings],
        approval=approval_resp,
    )


@router.get("/{scan_id}/stream")
async def stream_scan(
    scan_id: UUID,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    event_bus: Annotated[ScanEventBus, Depends(get_event_bus)],
) -> StreamingResponse:
    """Server-Sent Events stream for real-time scan progress."""

    async def _generate():
        q = event_bus.subscribe(str(scan_id))
        try:
            yield f"data: {json.dumps({'status': 'connected', 'scan_id': str(scan_id)})}\n\n"
            while True:
                try:
                    event = await asyncio.wait_for(q.get(), timeout=30.0)
                except asyncio.TimeoutError:
                    yield "data: {\"type\": \"heartbeat\"}\n\n"
                    continue

                if event is None:  # Sentinel from dispatcher
                    yield f"data: {json.dumps({'type': 'done'})}\n\n"
                    break

                yield f"data: {json.dumps(event)}\n\n"
        finally:
            event_bus.unsubscribe(str(scan_id), q)

    return StreamingResponse(
        _generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )
