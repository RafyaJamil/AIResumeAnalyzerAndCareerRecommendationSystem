"""Career role catalog and recommendation endpoints."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_career_service, get_current_user
from app.db.models.user import User
from app.modules.career_recommendation.schemas import (
    CareerRecommendationRequest,
    CareerRecommendationResponse,
    CareerRoleResponse,
)
from app.modules.career_recommendation.service import CareerRecommendationService

router = APIRouter(prefix="/careers", tags=["Careers"])


@router.get("/roles", response_model=list[CareerRoleResponse])
async def list_career_roles(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: User = Depends(get_current_user),
    career_service: CareerRecommendationService = Depends(get_career_service),
) -> list[CareerRoleResponse]:
    roles = await career_service.list_career_roles(limit=limit, offset=offset)
    return [CareerRoleResponse.model_validate(item) for item in roles]


@router.post("/recommendations", response_model=list[CareerRecommendationResponse])
async def generate_career_recommendations(
    payload: CareerRecommendationRequest,
    current_user: User = Depends(get_current_user),
    career_service: CareerRecommendationService = Depends(get_career_service),
) -> list[CareerRecommendationResponse]:
    recs = await career_service.generate_recommendations(
        user_id=current_user.id,
        resume_id=payload.resume_id,
        top_k=payload.top_k,
    )
    return [CareerRecommendationResponse.model_validate(item) for item in recs]


@router.get("/recommendations/{resume_id}", response_model=list[CareerRecommendationResponse])
async def get_career_recommendations(
    resume_id: UUID,
    current_user: User = Depends(get_current_user),
    career_service: CareerRecommendationService = Depends(get_career_service),
) -> list[CareerRecommendationResponse]:
    recs = await career_service.get_recommendations(
        user_id=current_user.id,
        resume_id=resume_id,
    )
    return [CareerRecommendationResponse.model_validate(item) for item in recs]
