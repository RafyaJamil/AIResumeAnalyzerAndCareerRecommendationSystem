"""Schemas for personalized learning plans and milestones."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.core.constants import MilestoneStatus


class GenerateLearningPlanRequest(BaseModel):
    career_path_id: UUID
    skill_gap_report_id: UUID | None = None
    hours_per_week: int = Field(default=8, ge=1, le=60)


class MilestoneStatusUpdateRequest(BaseModel):
    status: MilestoneStatus


class LearningMilestoneResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    sequence_order: int
    title: str
    description: str
    target_skills: list[str]
    recommended_resources: list[dict]
    estimated_hours: int | None
    status: MilestoneStatus


class LearningPlanResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    career_path_id: UUID
    skill_gap_report_id: UUID | None
    title: str
    summary: str | None
    estimated_total_weeks: int | None
    hours_per_week: int
    created_at: datetime
    milestones: list[LearningMilestoneResponse] = []
