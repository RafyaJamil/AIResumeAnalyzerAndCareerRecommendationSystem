"""Schemas for career path catalog and recommendations."""

from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CareerPathResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    slug: str
    title: str
    domain: str
    seniority_level: str
    description: str
    typical_responsibilities: list[str] = Field(default_factory=list)


class CareerRecommendationRequest(BaseModel):
    resume_version_id: UUID
    top_k: int = Field(default=5, ge=1, le=20)


class CareerRecommendationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    resume_version_id: UUID
    career_path_id: UUID
    overall_match_score: float = Field(ge=0.0, le=100.0)
    semantic_similarity_score: float = Field(ge=0.0, le=100.0)
    skill_overlap_score: float = Field(ge=0.0, le=100.0)
    rationale: str | None = None
    score_breakdown: dict[str, float] = Field(default_factory=dict)
