"""Schemas for NLP preprocessing and segmented resume sections."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.core.constants import ResumeSectionType


class SegmentedSection(BaseModel):
    section_type: ResumeSectionType
    heading: str | None = None
    content: str
    display_order: int = Field(ge=0)


class ProcessedResumeText(BaseModel):
    cleaned_text: str
    sections: list[SegmentedSection] = Field(default_factory=list)
    word_count: int = Field(ge=0)
    bullet_count: int = Field(ge=0)
