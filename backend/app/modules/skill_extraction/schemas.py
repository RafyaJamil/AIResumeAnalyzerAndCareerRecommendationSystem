"""Schemas for extracted canonical skills."""

from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, Field


class ExtractedSkillCandidate(BaseModel):
    raw_mention: str
    skill_id: UUID | None = None
    canonical_name: str | None = None
    confidence_score: float = Field(ge=0.0, le=1.0)
    extraction_source: str
    evidence_snippet: str | None = None
