"""Schemas for resume evaluation diagnostics and improvement recommendations."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.core.constants import IssueSeverity


class ResumeDiagnosticItem(BaseModel):
    category: str
    severity: IssueSeverity
    message: str
    section: str | None = None
    evidence: str | None = None


class ResumeRecommendationItem(BaseModel):
    priority: int = Field(ge=1, le=5)
    section: str
    suggestion: str
    rationale: str
    example_rewrite: str | None = None


class ResumeEvaluationResponse(BaseModel):
    id: UUID | None = None
    resume_version_id: UUID
    overall_score: float | None = Field(default=None, ge=0.0, le=100.0)
    ats_score: float | None = Field(default=None, ge=0.0, le=100.0)
    clarity_score: float | None = Field(default=None, ge=0.0, le=100.0)
    impact_score: float | None = Field(default=None, ge=0.0, le=100.0)
    formatting_score: float | None = Field(default=None, ge=0.0, le=100.0)
    executive_summary: str | None = None
    diagnostics: list[ResumeDiagnosticItem] = Field(default_factory=list)
    recommendations: list[ResumeRecommendationItem] = Field(default_factory=list)
    created_at: datetime | None = None
