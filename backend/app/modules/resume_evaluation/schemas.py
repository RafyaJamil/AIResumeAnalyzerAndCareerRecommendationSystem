"""Schemas for resume evaluation diagnostics and improvement recommendations."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ResumeEvaluationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID | None = None
    resume_id: UUID
    resume_version_id: UUID | None = None
    overall_score: float | None = Field(default=None, ge=0.0, le=100.0)
    ats_score: float | None = Field(default=None, ge=0.0, le=100.0)
    clarity_score: float | None = Field(default=None, ge=0.0, le=100.0)
    impact_score: float | None = Field(default=None, ge=0.0, le=100.0)
    formatting_score: float | None = Field(default=None, ge=0.0, le=100.0)
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    improvement_suggestions: list[dict] = Field(default_factory=list)
    diagnostics: list[dict] = Field(default_factory=list)
    created_at: datetime | None = None
