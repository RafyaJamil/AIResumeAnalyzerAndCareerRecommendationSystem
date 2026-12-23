"""Resume analysis, LangGraph audit, and HITL suggestion review endpoints."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.api.deps import get_current_user, get_evaluation_service
from app.core.exceptions import NotFoundError
from app.db.models.user import User
from app.modules.resume_evaluation.schemas import (
    AuditSuggestionResponse,
    ResumeEvaluationResponse,
    SuggestionDecisionRequest,
    TriggerResumeAuditRequest,
)
from app.modules.resume_evaluation.service import ResumeEvaluationService

router = APIRouter(prefix="/analysis", tags=["Resume Analysis"])


@router.post(
    "/resumes/{resume_id}",
    response_model=ResumeEvaluationResponse,
    status_code=status.HTTP_201_CREATED,
)
async def trigger_resume_audit(
    resume_id: UUID,
    payload: TriggerResumeAuditRequest | None = None,
    current_user: User = Depends(get_current_user),
    evaluation_service: ResumeEvaluationService = Depends(get_evaluation_service),
) -> ResumeEvaluationResponse:
    req = payload or TriggerResumeAuditRequest()
    analysis = await evaluation_service.run_audit(
        resume_id=resume_id,
        user_id=current_user.id,
        target_role_hint=req.target_role_hint,
        require_llm=req.require_llm,
    )
    return ResumeEvaluationResponse.model_validate(analysis)


@router.get("/resumes/{resume_id}", response_model=ResumeEvaluationResponse)
async def get_resume_analysis(
    resume_id: UUID,
    current_user: User = Depends(get_current_user),
    evaluation_service: ResumeEvaluationService = Depends(get_evaluation_service),
) -> ResumeEvaluationResponse:
    analysis = await evaluation_service.get_latest_evaluation(
        resume_id,
        user_id=current_user.id,
    )
    if analysis is None:
        raise NotFoundError(
            "No analysis exists yet for this resume.",
            error_code="analysis_not_found",
        )
    return ResumeEvaluationResponse.model_validate(analysis)


@router.patch(
    "/suggestions/{suggestion_id}/decision",
    response_model=AuditSuggestionResponse,
)
async def review_audit_suggestion(
    suggestion_id: UUID,
    payload: SuggestionDecisionRequest,
    current_user: User = Depends(get_current_user),
    evaluation_service: ResumeEvaluationService = Depends(get_evaluation_service),
) -> AuditSuggestionResponse:
    suggestion = await evaluation_service.review_suggestion(
        suggestion_id=suggestion_id,
        user_id=current_user.id,
        payload=payload,
    )
    return AuditSuggestionResponse.model_validate(suggestion)
