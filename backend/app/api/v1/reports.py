from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from app.api.dependencies import get_generate_report_use_case
from app.api.middleware import CurrentUser, get_current_user
from app.application.use_cases import (
    GenerateReportCommand,
    GenerateReportUseCase,
    NotFoundError,
    ValidationError,
)

router = APIRouter(prefix="/reports", tags=["reports"])


class GenerateReportRequest(BaseModel):
    scan_ids: list[UUID] = Field(..., min_length=1, max_length=50)
    title: str = Field(..., min_length=1, max_length=500)
    policy_ids: list[str] = Field(default=["owasp-llm-top10"])


class ReportResponse(BaseModel):
    id: UUID
    title: str
    scan_count: int
    total_findings: int
    average_risk_score: int
    findings_by_severity: dict
    policy_ids: list[str]
    generated_at: str


@router.post("", response_model=ReportResponse, status_code=status.HTTP_201_CREATED)
async def generate_report(
    body: GenerateReportRequest,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    uc: Annotated[GenerateReportUseCase, Depends(get_generate_report_use_case)],
) -> ReportResponse:
    try:
        report = await uc.execute(
            GenerateReportCommand(
                tenant_id=user.tenant_id,
                scan_ids=body.scan_ids,
                title=body.title,
                policy_ids=body.policy_ids,
                generated_by=user.user_id,
            )
        )
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except ValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))

    return ReportResponse(
        id=report.id,
        title=report.title,
        scan_count=report.summary.get("total_scans", 0),
        total_findings=report.summary.get("total_findings", 0),
        average_risk_score=report.summary.get("average_risk_score", 0),
        findings_by_severity=report.findings_by_severity,
        policy_ids=report.policy_ids,
        generated_at=report.generated_at.isoformat(),
    )
