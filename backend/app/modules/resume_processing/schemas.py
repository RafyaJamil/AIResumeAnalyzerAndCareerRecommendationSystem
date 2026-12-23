"""Schemas for resume processing, version metadata, and extracted profile responses."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.core.constants import ResumeFileFormat, ResumeProcessingStatus, SkillCategory


class ResumeVersionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    resume_id: UUID
    version_number: int
    original_filename: str
    file_format: ResumeFileFormat
    file_size_bytes: int
    processing_status: ResumeProcessingStatus
    language_code: str | None
    page_count: int | None
    change_summary: str | None
    error_message: str | None
    uploaded_at: datetime


class ResumeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    title: str
    target_role_hint: str | None
    original_filename: str
    file_format: ResumeFileFormat
    file_size_bytes: int
    processing_status: ResumeProcessingStatus
    current_version_number: int
    uploaded_at: datetime
    updated_at: datetime
    versions: list[ResumeVersionResponse] = []


class ResumeUploadAcceptedResponse(BaseModel):
    resume_id: UUID
    version_id: UUID
    job_id: UUID | None = None
    status: ResumeProcessingStatus
    message: str


class ExtractedSkillResponse(BaseModel):
    skill_id: UUID
    skill_name: str
    slug: str
    category: SkillCategory
    confidence_score: float
    proficiency_estimate: float | None = None
    extraction_source: str
    evidence: str | None = None


class ResumeProfileDetailResponse(BaseModel):
    resume_id: UUID
    processing_status: ResumeProcessingStatus
    summary: str | None = None
    education: list[dict[str, Any]] = Field(default_factory=list)
    experience: list[dict[str, Any]] = Field(default_factory=list)
    projects: list[dict[str, Any]] = Field(default_factory=list)
    certifications: list[dict[str, Any]] = Field(default_factory=list)
    contact_metadata: dict[str, Any] = Field(default_factory=dict)
    extracted_entities: dict[str, Any] = Field(default_factory=dict)
    skills: list[ExtractedSkillResponse] = Field(default_factory=list)
    embeddings_stored: int = 0
