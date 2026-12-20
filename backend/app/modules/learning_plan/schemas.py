"""Schemas for personalized learning plans, milestones, and progress."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.core.constants import MilestoneStatus


class GenerateLearningPlanRequest(BaseModel):
    career_role_id: UUID
    skill_gap_analysis_id: UUID | None = None
    hours_per_week: int = Field(default=8, ge=1, le=60)


class MilestoneStatusUpdateRequest(BaseModel):
    status: MilestoneStatus
    progress_percent: float = Field(default=0.0, ge=0.0, le=100.0)
    notes: str | None = None


class LearningMilestoneResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    sequence_order: int
    title: str
    description: str
    target_skills: list[str]
    estimated_hours: int | None


class LearningProgressResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    learning_plan_id: UUID
    milestone_id: UUID | None
    resource_id: UUID | None
    status: MilestoneStatus
    progress_percent: float
    notes: str | None


class LearningPlanResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    career_role_id: UUID
    skill_gap_analysis_id: UUID | None
    title: str
    roadmap: dict[str, Any]
    estimated_total_weeks: int | None
    hours_per_week: int
    created_at: datetime
    milestones: list[LearningMilestoneResponse] = []
