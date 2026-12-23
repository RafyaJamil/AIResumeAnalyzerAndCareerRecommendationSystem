"""Schemas for extracted canonical skills with confidence and evidence."""

from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, Field

from app.core.constants import SkillCategory


class ExtractedSkillCandidate(BaseModel):
    raw_mention: str
    slug: str
    skill_id: UUID | None = None
    canonical_name: str
    category: SkillCategory = SkillCategory.OTHER
    confidence_score: float = Field(ge=0.0, le=1.0)
    proficiency_estimate: float = Field(default=0.5, ge=0.0, le=1.0)
    extraction_source: str
    evidence_snippet: str | None = None
