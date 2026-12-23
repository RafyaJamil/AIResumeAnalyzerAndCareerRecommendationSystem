"""Schemas for the LangGraph Resume Audit Agent, explainable scoring, and HITL reviews."""

from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.core.constants import (
    AuditIssueCategory,
    IssueSeverity,
    SuggestionDecisionStatus,
)


class AuditIssue(BaseModel):
    """Structured finding produced by the Resume Audit Agent."""

    section_name: str
    original_text: str
    issue_category: AuditIssueCategory
    severity: IssueSeverity
    explanation: str
    recommended_improvement: str
    suggested_rewrite: str
    confidence_score: float = Field(ge=0.0, le=1.0)
    source_module: str = "nlp_analyzer"


class ExplainableScoreDimension(BaseModel):
    score: float = Field(ge=0.0, le=100.0)
    weight: float = Field(gt=0.0, le=1.0)
    rationale: str


class ExplainableResumeScore(BaseModel):
    overall_score: float = Field(ge=0.0, le=100.0)
    content_quality: ExplainableScoreDimension
    clarity: ExplainableScoreDimension
    relevance: ExplainableScoreDimension
    completeness: ExplainableScoreDimension
    professional_presentation: ExplainableScoreDimension
    achievement_descriptions: ExplainableScoreDimension
    scoring_formula: str
    limitations: list[str]


class AuditSuggestionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    analysis_id: UUID
    section_name: str
    original_text: str
    issue_category: AuditIssueCategory
    severity: IssueSeverity
    explanation: str
    recommended_improvement: str
    suggested_rewrite: str
    confidence_score: float
    decision_status: SuggestionDecisionStatus
    user_edited_text: str | None = None
    user_feedback: str | None = None
    rewrite_version: int
    reviewed_at: datetime | None = None
    created_at: datetime


class SuggestionDecisionRequest(BaseModel):
    action: Literal["accept", "reject", "edit", "request_another_version"]
    edited_text: str | None = Field(default=None, min_length=1, max_length=4000)
    feedback: str | None = Field(default=None, max_length=1000)


class TriggerResumeAuditRequest(BaseModel):
    target_role_hint: str | None = Field(default=None, max_length=255)
    require_llm: bool = False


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
    score_breakdown: dict = Field(default_factory=dict)
    score_limitations: list[str] = Field(default_factory=list)
    model_metadata: dict = Field(default_factory=dict)
    audit_suggestions: list[AuditSuggestionResponse] = Field(default_factory=list)
    created_at: datetime | None = None
