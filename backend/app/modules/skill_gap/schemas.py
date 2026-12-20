"""Schemas for deterministic skill gap analysis."""

from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.core.constants import SkillImportance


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


class SkillGapAnalyzeRequest(BaseModel):
    resume_version_id: UUID
    career_path_id: UUID


class SkillGapReportResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    resume_version_id: UUID
    career_path_id: UUID
    readiness_score: float
    matched_skills: list[dict]
    weak_skills: list[dict]
    missing_skills: list[dict]
    gap_summary: dict
