from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.api.dependencies import (
    get_approve_use_case,
    get_reject_use_case,
)
from app.api.middleware import CurrentUser, require_role
from app.application.use_cases import (
    AlreadyDecidedError,
    ApprovalCommand,
    ApproveUseCase,
    NotFoundError,
    RejectUseCase,
    ValidationError,
)

router = APIRouter(prefix="/approvals", tags=["approvals"])

_reviewer_dep = require_role("reviewer", "admin", "owner")


class ApprovalDecisionRequest(BaseModel):
    rationale: str | None = None


class ApprovalResponse(BaseModel):
    id: UUID
    scan_id: UUID
    status: str
    required_role: str
    reviewer_id: UUID | None = None
    decision_at: str | None = None
    rationale: str | None = None
    created_at: str


def _to_response(a) -> ApprovalResponse:
    return ApprovalResponse(
        id=a.id,
        scan_id=a.scan_id,
        status=a.status.value,
        required_role=a.required_role,
        reviewer_id=a.reviewer_id,
        decision_at=a.decision_at.isoformat() if a.decision_at else None,
        rationale=a.rationale,
        created_at=a.created_at.isoformat(),
    )


@router.post("/{approval_id}/approve", response_model=ApprovalResponse)
async def approve(
    approval_id: UUID,
    body: ApprovalDecisionRequest,
    user: Annotated[CurrentUser, Depends(_reviewer_dep)],
    uc: Annotated[ApproveUseCase, Depends(get_approve_use_case)],
) -> ApprovalResponse:
    try:
        approval = await uc.execute(
            ApprovalCommand(
                approval_id=approval_id,
                tenant_id=user.tenant_id,
                reviewer_id=user.user_id,
                rationale=body.rationale,
            )
        )
    except NotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Approval not found")
    except AlreadyDecidedError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))

    return _to_response(approval)


@router.post("/{approval_id}/reject", response_model=ApprovalResponse)
async def reject(
    approval_id: UUID,
    body: ApprovalDecisionRequest,
    user: Annotated[CurrentUser, Depends(_reviewer_dep)],
    uc: Annotated[RejectUseCase, Depends(get_reject_use_case)],
) -> ApprovalResponse:
    try:
        approval = await uc.execute(
            ApprovalCommand(
                approval_id=approval_id,
                tenant_id=user.tenant_id,
                reviewer_id=user.user_id,
                rationale=body.rationale,
            )
        )
    except NotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Approval not found")
    except AlreadyDecidedError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except ValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))

    return _to_response(approval)
