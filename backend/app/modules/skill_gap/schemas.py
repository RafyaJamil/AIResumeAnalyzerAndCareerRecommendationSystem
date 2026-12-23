"""Schemas for evidence-based Skill Gap Analysis Agent and multi-career comparison."""

from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.core.constants import SkillImportance

SkillClassification = Literal[
    "already_possessed",
    "strongly_demonstrated",
    "partially_demonstrated",
    "missing",
    "optional_additional",
]
LearningDifficulty = Literal["beginner", "intermediate", "advanced"]


class UserSkillInput(BaseModel):
    skill_slug: str
    skill_name: str
    proficiency: float = Field(ge=0.0, le=1.0)


class TargetSkillRequirement(BaseModel):
    skill_slug: str
    skill_name: str
    importance: SkillImportance
    weight: float = Field(gt=0.0)
    target_proficiency: float = Field(ge=0.0, le=1.0)


class SkillGapItem(BaseModel):
    skill_slug: str
    skill_name: str
    importance: SkillImportance
    weight: float
    current_proficiency: float
    target_proficiency: float
    gap: float = Field(ge=0.0, le=1.0)


class SkillGapComputationResult(BaseModel):
    readiness_score: float = Field(ge=0.0, le=100.0)
    matched_skills: list[SkillGapItem]
    weak_skills: list[SkillGapItem]
    missing_skills: list[SkillGapItem]
    gap_summary: dict[str, int]


class SkillEvidenceAssessment(BaseModel):
    skill_slug: str
    skill_name: str
    classification: SkillClassification
    importance: SkillImportance
    estimated_proficiency: float = Field(ge=0.0, le=1.0)
    target_proficiency: float = Field(ge=0.0, le=1.0)
    is_verified_assessment: bool = False
    proficiency_basis: str
    evidence_sources: list[str] = Field(default_factory=list)
    matched_via: str = "exact"


class PrioritizedSkillGapItem(BaseModel):
    priority_rank: int = Field(ge=1)
    priority_score: float = Field(ge=0.0, le=100.0)
    skill_slug: str
    skill_name: str
    importance: SkillImportance
    status: Literal["missing", "partially_demonstrated"]
    estimated_proficiency: float = Field(ge=0.0, le=1.0)
    target_proficiency: float = Field(ge=0.0, le=1.0)
    why_it_matters: str
    prerequisites: list[str] = Field(default_factory=list)
    prerequisites_met: bool = True
    market_frequency_count: int = Field(default=1, ge=0)
    estimated_difficulty: LearningDifficulty = "intermediate"
    estimated_hours: int = Field(default=25, ge=1)


class DetailedSkillGapReport(BaseModel):
    career_role_id: UUID | None = None
    career_title: str
    skill_coverage_percentage: float = Field(ge=0.0, le=100.0)
    readiness_score: float = Field(ge=0.0, le=100.0)
    already_possessed_skills: list[SkillEvidenceAssessment] = Field(default_factory=list)
    strongly_demonstrated_skills: list[SkillEvidenceAssessment] = Field(default_factory=list)
    partially_demonstrated_skills: list[SkillEvidenceAssessment] = Field(default_factory=list)
    missing_skills: list[PrioritizedSkillGapItem] = Field(default_factory=list)
    optional_additional_skills: list[SkillEvidenceAssessment] = Field(default_factory=list)
    critical_skill_gaps: list[str] = Field(default_factory=list)
    recommended_learning_priority: list[PrioritizedSkillGapItem] = Field(default_factory=list)
    estimated_learning_difficulty: LearningDifficulty = "intermediate"
    estimated_total_learning_hours: int = Field(default=0, ge=0)
    proficiency_disclaimer: str


class SkillGapAnalyzeRequest(BaseModel):
    resume_id: UUID
    career_role_id: UUID


class SkillGapCompareRequest(BaseModel):
    resume_id: UUID
    career_role_ids: list[UUID] = Field(min_length=2, max_length=6)


class SkillGapComparisonItem(BaseModel):
    career_role_id: UUID
    career_title: str
    skill_coverage_percentage: float
    readiness_score: float
    critical_skill_gaps: list[str]
    top_learning_priorities: list[str]
    estimated_learning_difficulty: LearningDifficulty
    estimated_total_learning_hours: int


class SkillGapComparisonResponse(BaseModel):
    resume_id: UUID
    comparisons: list[SkillGapComparisonItem]
    shared_missing_skills: list[str]
    easiest_transition_career: str | None = None


class SkillGapReportResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    resume_id: UUID | None
    career_role_id: UUID
    readiness_score: float
    existing_skills: list[dict]
    weak_skills: list[dict]
    missing_skills: list[dict]
    gap_summary: dict
