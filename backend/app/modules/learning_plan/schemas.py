"""Schemas for Personalized Learning Plan Agent, roadmaps, and progress tracking."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.core.constants import MilestoneStatus, ResourceType

KnowledgeLevel = Literal["beginner", "intermediate", "advanced"]
LearningStylePreference = Literal["hands_on", "video", "reading", "balanced"]


class GenerateLearningPlanRequest(BaseModel):
    career_role_id: UUID
    resume_id: UUID | None = None
    skill_gap_analysis_id: UUID | None = None
    hours_per_week: int = Field(default=10, ge=1, le=60)
    knowledge_level: KnowledgeLevel = "intermediate"
    learning_preference: LearningStylePreference = "balanced"
    preferred_resource_types: list[ResourceType] = Field(default_factory=list)


class RegenerateLearningPlanRequest(BaseModel):
    hours_per_week: int = Field(default=10, ge=1, le=60)
    knowledge_level: KnowledgeLevel = "intermediate"
    learning_preference: LearningStylePreference = "balanced"
    preferred_resource_types: list[ResourceType] = Field(default_factory=list)


class MilestoneStatusUpdateRequest(BaseModel):
    status: MilestoneStatus
    progress_percent: float = Field(default=0.0, ge=0.0, le=100.0)
    notes: str | None = None


class CuratedResourceRef(BaseModel):
    title: str
    provider: str
    url: str
    resource_type: str
    estimated_hours: int


class WeeklyMilestonePlan(BaseModel):
    week_number: int = Field(ge=1)
    title: str
    skills_to_acquire: list[str]
    prerequisites: list[str] = Field(default_factory=list)
    recommended_resources: list[CuratedResourceRef] = Field(default_factory=list)
    practical_assignments: list[str] = Field(default_factory=list)
    assessment_checkpoint: str
    expected_outcomes: list[str] = Field(default_factory=list)
    estimated_hours: int = Field(ge=1)


class LearningPhasePlan(BaseModel):
    phase_number: int = Field(ge=1)
    title: str
    why_phase_included: str
    skills_covered: list[str]
    portfolio_project: str
    expected_outcomes: list[str]
    milestones: list[WeeklyMilestonePlan]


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


class LearningPlanProgressSummary(BaseModel):
    completed_milestones: int
    pending_milestones: int
    total_milestones: int
    progress_percentage: float
    skill_completion_status: dict[str, str]
    milestone_statuses: dict[str, str] = Field(default_factory=dict)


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
    progress_summary: LearningPlanProgressSummary | None = None
