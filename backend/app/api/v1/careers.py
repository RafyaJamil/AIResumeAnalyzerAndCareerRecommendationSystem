"""Career path catalog and recommendation endpoints."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_career_service, get_current_user
from app.db.models.user import User
from app.modules.career_recommendation.schemas import (
    CareerPathResponse,
    CareerRecommendationRequest,
    CareerRecommendationResponse,
)
from app.modules.career_recommendation.service import CareerRecommendationService

router = APIRouter(prefix="/careers", tags=["Careers"])


@router.get("/paths", response_model=list[CareerPathResponse])
async def list_career_paths(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: User = Depends(get_current_user),
    career_service: CareerRecommendationService = Depends(get_career_service),
) -> list[CareerPathResponse]:
    paths = await career_service.list_career_paths(limit=limit, offset=offset)
    return [CareerPathResponse.model_validate(item) for item in paths]


@router.post("/recommendations", response_model=list[CareerRecommendationResponse])
async def generate_career_recommendations(
    payload: CareerRecommendationRequest,
    current_user: User = Depends(get_current_user),
    career_service: CareerRecommendationService = Depends(get_career_service),
) -> list[CareerRecommendationResponse]:
    recs = await career_service.generate_recommendations(
        user_id=current_user.id,
        resume_version_id=payload.resume_version_id,
        top_k=payload.top_k,
    )
    return [CareerRecommendationResponse.model_validate(item) for item in recs]


@router.get("/recommendations/{version_id}", response_model=list[CareerRecommendationResponse])
async def get_career_recommendations(
    version_id: UUID,
    current_user: User = Depends(get_current_user),
    career_service: CareerRecommendationService = Depends(get_career_service),
) -> list[CareerRecommendationResponse]:
    recs = await career_service.get_recommendations(
        user_id=current_user.id,
        resume_version_id=version_id,
    )
    return [CareerRecommendationResponse.model_validate(item) for item in recs]
