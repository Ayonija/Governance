from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel

from app.api.dependencies import get_list_findings_use_case, get_update_finding_use_case
from app.api.middleware import CurrentUser, get_current_user
from app.application.use_cases import (
    ListFindingsUseCase,
    NotFoundError,
    UpdateFindingStatusUseCase,
    ValidationError,
)
from app.domain.value_objects import FindingStatus

router = APIRouter(prefix="/findings", tags=["findings"])


class FindingResponse(BaseModel):
    id: UUID
    scan_id: UUID
    rule_id: str
    severity: str
    title: str
    description: str
    remediation: str
    policy_refs: list[str]
    status: str
    location: dict | None = None
    created_at: str


class UpdateFindingRequest(BaseModel):
    status: FindingStatus


class PaginatedFindings(BaseModel):
    items: list[FindingResponse]
    total: int
    limit: int
    offset: int


@router.get("", response_model=PaginatedFindings)
async def list_findings(
    user: Annotated[CurrentUser, Depends(get_current_user)],
    uc: Annotated[ListFindingsUseCase, Depends(get_list_findings_use_case)],
    finding_status: FindingStatus | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, le=100),
    offset: int = Query(default=0, ge=0),
) -> PaginatedFindings:
    findings, total = await uc.execute(
        user.tenant_id, status=finding_status, limit=limit, offset=offset
    )

    return PaginatedFindings(
        items=[
            FindingResponse(
                id=f.id,
                scan_id=f.scan_id,
                rule_id=f.rule_id,
                severity=f.severity.value,
                title=f.title,
                description=f.description,
                remediation=f.remediation,
                policy_refs=f.policy_refs,
                status=f.status.value,
                location={"line": f.location.line, "column": f.location.column, "path": f.location.path}
                if f.location
                else None,
                created_at=f.created_at.isoformat(),
            )
            for f in findings
        ],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.patch("/{finding_id}", response_model=FindingResponse)
async def update_finding_status(
    finding_id: UUID,
    body: UpdateFindingRequest,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    uc: Annotated[UpdateFindingStatusUseCase, Depends(get_update_finding_use_case)],
) -> FindingResponse:
    try:
        finding = await uc.execute(
            finding_id=finding_id,
            tenant_id=user.tenant_id,
            new_status=body.status,
            actor_id=user.user_id,
        )
    except NotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Finding not found")
    except ValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))

    return FindingResponse(
        id=finding.id,
        scan_id=finding.scan_id,
        rule_id=finding.rule_id,
        severity=finding.severity.value,
        title=finding.title,
        description=finding.description,
        remediation=finding.remediation,
        policy_refs=finding.policy_refs,
        status=finding.status.value,
        location=None,
        created_at=finding.created_at.isoformat(),
    )
