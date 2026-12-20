"""Resume analysis and evaluation endpoints."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.deps import get_current_user, get_evaluation_service
from app.core.exceptions import NotFoundError, PipelineNotImplementedError
from app.db.models.user import User
from app.modules.resume_evaluation.schemas import ResumeEvaluationResponse
from app.modules.resume_evaluation.service import ResumeEvaluationService

router = APIRouter(prefix="/analysis", tags=["Resume Analysis"])


@router.post("/resumes/{resume_id}", status_code=202)
async def trigger_resume_analysis(
    resume_id: UUID,
    _: User = Depends(get_current_user),
) -> dict[str, str]:
    raise PipelineNotImplementedError(
        f"Async analysis dispatch for resume '{resume_id}' is scheduled for Phases 2–3."
    )


@router.get("/resumes/{resume_id}", response_model=ResumeEvaluationResponse)
async def get_resume_analysis(
    resume_id: UUID,
    _: User = Depends(get_current_user),
    evaluation_service: ResumeEvaluationService = Depends(get_evaluation_service),
) -> ResumeEvaluationResponse:
    analysis = await evaluation_service.get_latest_evaluation(resume_id)
    if analysis is None:
        raise NotFoundError(
            "No analysis exists yet for this resume.",
            error_code="analysis_not_found",
        )
    return ResumeEvaluationResponse.model_validate(analysis, from_attributes=True)
