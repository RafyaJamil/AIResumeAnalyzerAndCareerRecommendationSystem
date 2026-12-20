"""Schemas for resume processing and version metadata."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.core.constants import ResumeFileFormat, ResumeProcessingStatus


class ResumeVersionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    resume_id: UUID
    version_number: int
    original_filename: str
    file_format: ResumeFileFormat
    file_size_bytes: int
    status: ResumeProcessingStatus
    language_code: str | None
    page_count: int | None
    error_message: str | None
    created_at: datetime


class ResumeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    title: str
    target_role_hint: str | None
    current_version_number: int
    created_at: datetime
    updated_at: datetime
    versions: list[ResumeVersionResponse] = []


class ResumeUploadAcceptedResponse(BaseModel):
    resume_id: UUID
    version_id: UUID
    job_id: UUID | None = None
    status: ResumeProcessingStatus
    message: str
