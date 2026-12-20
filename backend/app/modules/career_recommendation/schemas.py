"""Schemas for career role catalog and recommendations."""

from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CareerRoleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    slug: str
    title: str
    description: str
    career_category: str
    seniority_level: str
    typical_responsibilities: list[str] = Field(default_factory=list)


class CareerRecommendationRequest(BaseModel):
    resume_id: UUID
    top_k: int = Field(default=5, ge=1, le=20)


class CareerRecommendationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    resume_id: UUID | None
    career_role_id: UUID
    match_score: float = Field(ge=0.0, le=100.0)
    semantic_similarity_score: float | None = Field(default=None, ge=0.0, le=100.0)
    skill_overlap_score: float | None = Field(default=None, ge=0.0, le=100.0)
    explanation: str | None = None
    score_breakdown: dict[str, float] = Field(default_factory=dict)
