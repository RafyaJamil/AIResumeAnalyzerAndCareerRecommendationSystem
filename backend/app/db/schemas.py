"""Pydantic v2 DTO schemas mirroring every normalized PostgreSQL entity."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.core.constants import (
    AgentExecutionStatus,
    EmbeddingEntityType,
    MessageRole,
    MilestoneStatus,
    ResourceType,
    ResumeFileFormat,
    ResumeProcessingStatus,
    SkillCategory,
    SkillImportance,
    UserRole,
)


class _ORMBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# --- Users ---
class UserRead(_ORMBase):
    id: UUID
    full_name: str
    email: EmailStr
    role: UserRole
    is_active: bool
    is_verified: bool
    created_at: datetime
    updated_at: datetime


# --- Resumes & Versions ---
class ResumeVersionRead(_ORMBase):
    id: UUID
    resume_id: UUID
    version_number: int
    original_filename: str
    file_path: str
    file_format: ResumeFileFormat
    file_size_bytes: int
    processing_status: ResumeProcessingStatus
    language_code: str | None = None
    page_count: int | None = None
    change_summary: str | None = None
    error_message: str | None = None
    uploaded_at: datetime
    updated_at: datetime


class ResumeProfileUpsert(BaseModel):
    education: list[dict[str, Any]] = Field(default_factory=list)
    experience: list[dict[str, Any]] = Field(default_factory=list)
    projects: list[dict[str, Any]] = Field(default_factory=list)
    certifications: list[dict[str, Any]] = Field(default_factory=list)
    summary: str | None = None
    extracted_entities: dict[str, Any] = Field(default_factory=dict)
    contact_metadata: dict[str, Any] = Field(default_factory=dict)


class ResumeProfileRead(ResumeProfileUpsert, _ORMBase):
    id: UUID
    resume_id: UUID
    created_at: datetime
    updated_at: datetime


class ResumeRead(_ORMBase):
    id: UUID
    user_id: UUID
    title: str
    target_role_hint: str | None = None
    original_filename: str
    file_path: str
    file_format: ResumeFileFormat
    file_size_bytes: int
    extracted_text: str | None = None
    processing_status: ResumeProcessingStatus
    current_version_number: int
    error_message: str | None = None
    uploaded_at: datetime
    updated_at: datetime
    versions: list[ResumeVersionRead] = Field(default_factory=list)
    profile: ResumeProfileRead | None = None


# --- Skills ---
class SkillCreate(BaseModel):
    skill_name: str = Field(min_length=1, max_length=160)
    slug: str = Field(min_length=1, max_length=120)
    category: SkillCategory = SkillCategory.OTHER
    description: str | None = None
    aliases: list[str] = Field(default_factory=list)


class SkillRead(SkillCreate, _ORMBase):
    id: UUID
    created_at: datetime
    updated_at: datetime


class ResumeSkillUpsert(BaseModel):
    skill_id: UUID
    proficiency_estimate: float | None = Field(default=None, ge=0.0, le=1.0)
    evidence: str | None = None
    confidence_score: float = Field(ge=0.0, le=1.0)
    extraction_source: str = "hybrid"


class ResumeSkillRead(ResumeSkillUpsert, _ORMBase):
    id: UUID
    resume_id: UUID
    created_at: datetime
    updated_at: datetime


# --- Career Roles ---
class CareerRoleCreate(BaseModel):
    slug: str = Field(min_length=1, max_length=160)
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1)
    career_category: str = Field(min_length=1, max_length=120)
    seniority_level: str = "mid"
    typical_responsibilities: list[str] = Field(default_factory=list)


class CareerRoleRead(CareerRoleCreate, _ORMBase):
    id: UUID
    created_at: datetime
    updated_at: datetime


class CareerSkillCreate(BaseModel):
    skill_id: UUID
    importance_level: SkillImportance = SkillImportance.REQUIRED
    weight: float = Field(default=1.0, gt=0.0)
    target_proficiency: float = Field(default=0.7, ge=0.0, le=1.0)


class CareerSkillRead(CareerSkillCreate, _ORMBase):
    id: UUID
    career_role_id: UUID


# --- Resume Analysis ---
class ResumeAnalysisCreate(BaseModel):
    resume_id: UUID
    resume_version_id: UUID | None = None
    overall_score: float | None = Field(default=None, ge=0.0, le=100.0)
    ats_score: float | None = Field(default=None, ge=0.0, le=100.0)
    clarity_score: float | None = Field(default=None, ge=0.0, le=100.0)
    impact_score: float | None = Field(default=None, ge=0.0, le=100.0)
    formatting_score: float | None = Field(default=None, ge=0.0, le=100.0)
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    improvement_suggestions: list[dict[str, Any]] = Field(default_factory=list)
    diagnostics: list[dict[str, Any]] = Field(default_factory=list)
    model_metadata: dict[str, Any] = Field(default_factory=dict)


class ResumeAnalysisRead(ResumeAnalysisCreate, _ORMBase):
    id: UUID
    created_at: datetime
    updated_at: datetime


# --- Career Recommendations ---
class CareerRecommendationRead(_ORMBase):
    id: UUID
    user_id: UUID
    resume_id: UUID | None = None
    career_role_id: UUID
    match_score: float
    semantic_similarity_score: float | None = None
    skill_overlap_score: float | None = None
    explanation: str | None = None
    score_breakdown: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime


# --- Skill Gap Analysis ---
class SkillGapAnalysisRead(_ORMBase):
    id: UUID
    user_id: UUID
    resume_id: UUID | None = None
    career_role_id: UUID
    readiness_score: float
    missing_skills: list[dict[str, Any]]
    existing_skills: list[dict[str, Any]]
    weak_skills: list[dict[str, Any]]
    gap_summary: dict[str, Any]
    created_at: datetime
    updated_at: datetime


# --- Learning Plans, Resources & Progress ---
class LearningResourceCreate(BaseModel):
    skill_id: UUID
    title: str = Field(min_length=1, max_length=255)
    provider: str = Field(min_length=1, max_length=160)
    resource_url: str = Field(min_length=1, max_length=1024)
    resource_type: ResourceType = ResourceType.COURSE
    difficulty_level: str | None = None
    estimated_hours: int | None = Field(default=None, gt=0)


class LearningResourceRead(LearningResourceCreate, _ORMBase):
    id: UUID
    created_at: datetime
    updated_at: datetime


class LearningProgressUpsert(BaseModel):
    learning_plan_id: UUID
    milestone_id: UUID | None = None
    resource_id: UUID | None = None
    status: MilestoneStatus = MilestoneStatus.NOT_STARTED
    progress_percent: float = Field(default=0.0, ge=0.0, le=100.0)
    notes: str | None = None


class LearningProgressRead(LearningProgressUpsert, _ORMBase):
    id: UUID
    user_id: UUID
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


# --- Conversations ---
class ConversationMessageRead(_ORMBase):
    id: UUID
    session_id: UUID
    role: MessageRole
    content: str
    metadata_json: dict[str, Any]
    created_at: datetime


class ConversationSessionRead(_ORMBase):
    id: UUID
    user_id: UUID
    resume_id: UUID | None = None
    career_role_id: UUID | None = None
    title: str
    created_at: datetime
    updated_at: datetime


# --- Agent Executions ---
class AgentExecutionCreate(BaseModel):
    user_id: UUID
    workflow_name: str
    mode: str
    session_id: UUID | None = None
    resume_id: UUID | None = None
    input_payload: dict[str, Any] = Field(default_factory=dict)


class AgentExecutionRead(_ORMBase):
    id: UUID
    user_id: UUID
    session_id: UUID | None = None
    resume_id: UUID | None = None
    workflow_name: str
    mode: str
    status: AgentExecutionStatus
    current_node: str | None = None
    input_payload: dict[str, Any]
    output_payload: dict[str, Any] | None = None
    execution_trace: list[dict[str, Any]]
    token_usage: dict[str, Any]
    error_message: str | None = None
    duration_ms: int | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime


# --- Vector Embeddings ---
class VectorEmbeddingUpsert(BaseModel):
    entity_type: EmbeddingEntityType
    entity_id: UUID
    chunk_index: int = Field(default=0, ge=0)
    content_text: str = Field(min_length=1)
    embedding: list[float]
    model_name: str = Field(min_length=1, max_length=160)
    metadata_json: dict[str, Any] = Field(default_factory=dict)


class VectorEmbeddingMatch(BaseModel):
    id: UUID
    entity_type: EmbeddingEntityType
    entity_id: UUID
    chunk_index: int
    content_text: str
    similarity_score: float = Field(ge=-1.0, le=1.0)
    model_name: str
    metadata_json: dict[str, Any] = Field(default_factory=dict)
