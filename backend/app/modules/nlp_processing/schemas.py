"""Structured Pydantic schemas for every stage of the NLP resume pipeline."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.core.constants import ResumeSectionType


class SegmentedSection(BaseModel):
    section_type: ResumeSectionType
    heading: str | None = None
    content: str
    display_order: int = Field(ge=0)
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    classifier_source: str = "heuristic"


class ExtractedDateRange(BaseModel):
    raw_text: str
    start_year: int
    start_month: int = Field(default=1, ge=1, le=12)
    end_year: int | None = None
    end_month: int | None = Field(default=None, ge=1, le=12)
    is_current: bool = False
    duration_months: int = Field(default=0, ge=0)


class ExtractedEducation(BaseModel):
    degree: str | None = None
    field_of_study: str | None = None
    institution: str | None = None
    gpa: str | None = None
    date_range: ExtractedDateRange | None = None
    evidence: str
    confidence: float = Field(ge=0.0, le=1.0)


class ExtractedExperience(BaseModel):
    job_title: str | None = None
    organization: str | None = None
    location: str | None = None
    date_range: ExtractedDateRange | None = None
    highlights: list[str] = Field(default_factory=list)
    evidence: str
    confidence: float = Field(ge=0.0, le=1.0)


class ExtractedProject(BaseModel):
    name: str
    description: str
    technologies: list[str] = Field(default_factory=list)
    url: str | None = None
    date_range: ExtractedDateRange | None = None
    evidence: str
    confidence: float = Field(ge=0.0, le=1.0)


class ExtractedCertification(BaseModel):
    name: str
    issuer: str | None = None
    date_range: ExtractedDateRange | None = None
    evidence: str
    confidence: float = Field(ge=0.0, le=1.0)


class ExtractedContactInfo(BaseModel):
    email: str | None = None
    phone: str | None = None
    linkedin_url: str | None = None
    github_url: str | None = None
    portfolio_url: str | None = None


class ProcessedResumeText(BaseModel):
    cleaned_text: str
    sections: list[SegmentedSection] = Field(default_factory=list)
    tokens: list[str] = Field(default_factory=list)
    sentences: list[str] = Field(default_factory=list)
    word_count: int = Field(ge=0)
    bullet_count: int = Field(ge=0)
    contact: ExtractedContactInfo = Field(default_factory=ExtractedContactInfo)
    date_ranges: list[ExtractedDateRange] = Field(default_factory=list)
    total_experience_months: int = Field(default=0, ge=0)
    education: list[ExtractedEducation] = Field(default_factory=list)
    experience: list[ExtractedExperience] = Field(default_factory=list)
    projects: list[ExtractedProject] = Field(default_factory=list)
    certifications: list[ExtractedCertification] = Field(default_factory=list)
    summary: str | None = None
