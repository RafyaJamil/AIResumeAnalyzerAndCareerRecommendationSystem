"""Schemas for extracted document content."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.core.constants import ResumeFileFormat


class ExtractedDocument(BaseModel):
    text: str
    file_format: ResumeFileFormat
    page_count: int = Field(ge=1)
    metadata: dict[str, str] = Field(default_factory=dict)
