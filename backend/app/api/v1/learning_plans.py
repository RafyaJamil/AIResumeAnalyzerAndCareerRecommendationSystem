"""Personalized learning plan generation, regeneration, and progress tracking endpoints."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.deps import get_current_user, get_learning_plan_service
from app.db.models.user import User
from app.modules.learning_plan.schemas import (
    GenerateLearningPlanRequest,
    LearningPlanResponse,
    LearningProgressResponse,
    MilestoneStatusUpdateRequest,
    RegenerateLearningPlanRequest,
)
from app.modules.learning_plan.service import LearningPlanService

router = APIRouter(prefix="/learning-plans", tags=["Learning Plans"])


@router.post("/seed-resources", summary="Seed curated learning resources into PostgreSQL")
async def seed_resources(
    _: User = Depends(get_current_user),
    service: LearningPlanService = Depends(get_learning_plan_service),
) -> dict[str, int]:
    return await service.seed_resources()


@router.post("", response_model=LearningPlanResponse)
async def generate_learning_plan(
    payload: GenerateLearningPlanRequest,
    current_user: User = Depends(get_current_user),
    service: LearningPlanService = Depends(get_learning_plan_service),
) -> LearningPlanResponse:
    plan = await service.generate(
        user_id=current_user.id,
        career_role_id=payload.career_role_id,
        resume_id=payload.resume_id,
        skill_gap_analysis_id=payload.skill_gap_analysis_id,
        hours_per_week=payload.hours_per_week,
        knowledge_level=payload.knowledge_level,
        learning_preference=payload.learning_preference,
        preferred_resource_types=payload.preferred_resource_types,
    )
    return service.to_response(plan)


@router.post("/{plan_id}/regenerate", response_model=LearningPlanResponse)
async def regenerate_learning_plan(
    plan_id: UUID,
    payload: RegenerateLearningPlanRequest,
    current_user: User = Depends(get_current_user),
    service: LearningPlanService = Depends(get_learning_plan_service),
) -> LearningPlanResponse:
    plan = await service.regenerate(
        plan_id=plan_id,
        user_id=current_user.id,
        hours_per_week=payload.hours_per_week,
        knowledge_level=payload.knowledge_level,
        learning_preference=payload.learning_preference,
        preferred_resource_types=payload.preferred_resource_types,
    )
    return service.to_response(plan)


@router.get("", response_model=list[LearningPlanResponse])
async def list_learning_plans(
    current_user: User = Depends(get_current_user),
    service: LearningPlanService = Depends(get_learning_plan_service),
) -> list[LearningPlanResponse]:
    plans = await service.list_plans(current_user.id)
    return [service.to_response(plan) for plan in plans]


@router.get("/{plan_id}", response_model=LearningPlanResponse)
async def get_learning_plan(
    plan_id: UUID,
    current_user: User = Depends(get_current_user),
    service: LearningPlanService = Depends(get_learning_plan_service),
) -> LearningPlanResponse:
    plan = await service.get_plan(plan_id=plan_id, user_id=current_user.id)
    return service.to_response(plan)


@router.patch("/{plan_id}/milestones/{milestone_id}", response_model=LearningProgressResponse)
async def update_milestone_progress(
    plan_id: UUID,
    milestone_id: UUID,
    payload: MilestoneStatusUpdateRequest,
    current_user: User = Depends(get_current_user),
    service: LearningPlanService = Depends(get_learning_plan_service),
) -> LearningProgressResponse:
    entry = await service.update_milestone_progress(
        plan_id=plan_id,
        milestone_id=milestone_id,
        user_id=current_user.id,
        status=payload.status,
        progress_percent=payload.progress_percent,
        notes=payload.notes,
    )
    return LearningProgressResponse.model_validate(entry)
