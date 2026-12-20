"""Personalized learning plan and milestone progress endpoints."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.deps import get_current_user, get_learning_plan_service
from app.db.models.user import User
from app.modules.learning_plan.schemas import (
    GenerateLearningPlanRequest,
    LearningMilestoneResponse,
    LearningPlanResponse,
    MilestoneStatusUpdateRequest,
)
from app.modules.learning_plan.service import LearningPlanService

router = APIRouter(prefix="/learning-plans", tags=["Learning Plans"])


@router.post("", response_model=LearningPlanResponse)
async def generate_learning_plan(
    payload: GenerateLearningPlanRequest,
    current_user: User = Depends(get_current_user),
    service: LearningPlanService = Depends(get_learning_plan_service),
) -> LearningPlanResponse:
    plan = await service.generate(
        user_id=current_user.id,
        career_path_id=payload.career_path_id,
        skill_gap_report_id=payload.skill_gap_report_id,
        hours_per_week=payload.hours_per_week,
    )
    return LearningPlanResponse.model_validate(plan)


@router.get("", response_model=list[LearningPlanResponse])
async def list_learning_plans(
    current_user: User = Depends(get_current_user),
    service: LearningPlanService = Depends(get_learning_plan_service),
) -> list[LearningPlanResponse]:
    plans = await service.list_plans(current_user.id)
    return [LearningPlanResponse.model_validate(plan) for plan in plans]


@router.get("/{plan_id}", response_model=LearningPlanResponse)
async def get_learning_plan(
    plan_id: UUID,
    current_user: User = Depends(get_current_user),
    service: LearningPlanService = Depends(get_learning_plan_service),
) -> LearningPlanResponse:
    plan = await service.get_plan(plan_id=plan_id, user_id=current_user.id)
    return LearningPlanResponse.model_validate(plan)


@router.patch("/{plan_id}/milestones/{milestone_id}", response_model=LearningMilestoneResponse)
async def update_milestone_status(
    plan_id: UUID,
    milestone_id: UUID,
    payload: MilestoneStatusUpdateRequest,
    current_user: User = Depends(get_current_user),
    service: LearningPlanService = Depends(get_learning_plan_service),
) -> LearningMilestoneResponse:
    milestone = await service.update_milestone_status(
        plan_id=plan_id,
        milestone_id=milestone_id,
        user_id=current_user.id,
        new_status=payload.status,
    )
    return LearningMilestoneResponse.model_validate(milestone)
