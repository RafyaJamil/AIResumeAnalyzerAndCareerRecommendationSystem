"""Schemas for Career Discovery Agent inputs, hybrid recommendations, and Q&A."""

from __future__ import annotations

from typing import Any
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


class CareerRoleDetailResponse(CareerRoleResponse):
    required_skills: list[dict[str, Any]] = Field(default_factory=list)


class CareerRecommendationRequest(BaseModel):
    resume_id: UUID
    user_interests: list[str] = Field(default_factory=list)
    preferred_career_goals: list[str] = Field(default_factory=list)
    top_k: int = Field(default=5, ge=1, le=12)


class CareerRecommendationItem(BaseModel):
    career_role_id: UUID | None = None
    career_slug: str
    career_title: str
    career_category: str
    onet_code: str | None = None
    esco_uri: str | None = None
    match_percentage: float = Field(ge=0.0, le=100.0)
    matching_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    relevant_projects: list[str] = Field(default_factory=list)
    why_this_career_suits_you: str
    possible_challenges: list[str] = Field(default_factory=list)
    recommended_next_steps: list[str] = Field(default_factory=list)
    score_breakdown: dict[str, float] = Field(default_factory=dict)


class CareerRecommendationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    resume_id: UUID | None
    career_role_id: UUID
    match_score: float = Field(ge=0.0, le=100.0)
    semantic_similarity_score: float | None = Field(default=None, ge=0.0, le=100.0)
    skill_overlap_score: float | None = Field(default=None, ge=0.0, le=100.0)
    explanation: str | None = None
    score_breakdown: dict[str, Any] = Field(default_factory=dict)


class CareerAskRequest(BaseModel):
    resume_id: UUID
    question: str = Field(min_length=3, max_length=2000)
    user_interests: list[str] = Field(default_factory=list)
    preferred_career_goals: list[str] = Field(default_factory=list)


class CareerAskResponse(BaseModel):
    question: str
    answer: str
    referenced_careers: list[str] = Field(default_factory=list)
    evidence_used: list[str] = Field(default_factory=list)
    llm_used: bool = False
