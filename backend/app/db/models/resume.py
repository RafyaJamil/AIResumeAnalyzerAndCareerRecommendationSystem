"""Resume, version history, structured profile, and analysis ORM entities."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import ResumeProcessingStatus, SuggestionDecisionStatus
from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Resume(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "resumes"
    __table_args__ = (
        Index("ix_resumes_user_uploaded", "user_id", "uploaded_at"),
        CheckConstraint("current_version_number >= 1", name="ck_resume_version_positive"),
        CheckConstraint("file_size_bytes >= 0", name="ck_resume_size_non_negative"),
    )

    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    target_role_hint: Mapped[str | None] = mapped_column(String(255), nullable=True)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(512), nullable=False)
    file_format: Mapped[str] = mapped_column(String(16), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    file_sha256: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    extracted_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    processing_status: Mapped[str] = mapped_column(
        String(32),
        default=ResumeProcessingStatus.UPLOADED.value,
        index=True,
        nullable=False,
    )
    current_version_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    user: Mapped[User] = relationship(back_populates="resumes")  # type: ignore[name-defined]
    profile: Mapped[ResumeProfile | None] = relationship(
        back_populates="resume",
        uselist=False,
        cascade="all, delete-orphan",
    )
    versions: Mapped[list[ResumeVersion]] = relationship(
        back_populates="resume",
        cascade="all, delete-orphan",
        order_by="ResumeVersion.version_number.desc()",
    )
    skills: Mapped[list[ResumeSkill]] = relationship(  # type: ignore[name-defined]
        back_populates="resume",
        cascade="all, delete-orphan",
    )
    analyses: Mapped[list[ResumeAnalysis]] = relationship(
        back_populates="resume",
        cascade="all, delete-orphan",
        order_by="ResumeAnalysis.created_at.desc()",
    )
    career_recommendations: Mapped[list[CareerRecommendation]] = relationship(  # type: ignore[name-defined]
        back_populates="resume",
        cascade="all, delete-orphan",
    )
    skill_gap_analyses: Mapped[list[SkillGapAnalysis]] = relationship(  # type: ignore[name-defined]
        back_populates="resume",
        cascade="all, delete-orphan",
    )


class ResumeVersion(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "resume_versions"
    __table_args__ = (
        UniqueConstraint("resume_id", "version_number", name="uq_resume_version_number"),
        CheckConstraint("version_number >= 1", name="ck_version_number_positive"),
        CheckConstraint("file_size_bytes >= 0", name="ck_version_size_non_negative"),
    )

    resume_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("resumes.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(512), nullable=False)
    file_format: Mapped[str] = mapped_column(String(16), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    file_sha256: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    extracted_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    cleaned_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    language_code: Mapped[str | None] = mapped_column(String(16), nullable=True)
    page_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    processing_status: Mapped[str] = mapped_column(
        String(32),
        default=ResumeProcessingStatus.UPLOADED.value,
        index=True,
        nullable=False,
    )
    change_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    resume: Mapped[Resume] = relationship(back_populates="versions")
    analyses: Mapped[list[ResumeAnalysis]] = relationship(back_populates="resume_version")


class ResumeProfile(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "resume_profiles"

    resume_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("resumes.id", ondelete="CASCADE"),
        unique=True,
        index=True,
        nullable=False,
    )
    education: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    experience: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    projects: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    certifications: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    extracted_entities: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    contact_metadata: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)

    resume: Mapped[Resume] = relationship(back_populates="profile")


class ResumeAnalysis(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "resume_analysis"
    __table_args__ = (
        CheckConstraint(
            "overall_score IS NULL OR (overall_score >= 0 AND overall_score <= 100)",
            name="ck_analysis_overall_score_range",
        ),
        CheckConstraint(
            "ats_score IS NULL OR (ats_score >= 0 AND ats_score <= 100)",
            name="ck_analysis_ats_score_range",
        ),
    )

    resume_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("resumes.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    resume_version_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("resume_versions.id", ondelete="SET NULL"),
        nullable=True,
    )
    overall_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    ats_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    clarity_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    impact_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    formatting_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    strengths: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    weaknesses: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    improvement_suggestions: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    diagnostics: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    score_breakdown: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    score_limitations: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    model_metadata: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)

    resume: Mapped[Resume] = relationship(back_populates="analyses")
    resume_version: Mapped[ResumeVersion | None] = relationship(back_populates="analyses")
    audit_suggestions: Mapped[list[ResumeAuditSuggestion]] = relationship(
        back_populates="analysis",
        cascade="all, delete-orphan",
        order_by="ResumeAuditSuggestion.created_at",
    )


class ResumeAuditSuggestion(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Normalized audit finding + human-in-the-loop review decision."""

    __tablename__ = "resume_audit_suggestions"
    __table_args__ = (
        Index("ix_audit_suggestions_analysis_status", "analysis_id", "decision_status"),
        CheckConstraint(
            "confidence_score >= 0 AND confidence_score <= 1",
            name="ck_audit_suggestion_confidence_range",
        ),
        CheckConstraint(
            "rewrite_version >= 1",
            name="ck_audit_suggestion_version_positive",
        ),
    )

    analysis_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("resume_analysis.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    section_name: Mapped[str] = mapped_column(String(120), nullable=False)
    original_text: Mapped[str] = mapped_column(Text, nullable=False)
    issue_category: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    severity: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    recommended_improvement: Mapped[str] = mapped_column(Text, nullable=False)
    suggested_rewrite: Mapped[str] = mapped_column(Text, nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)
    decision_status: Mapped[str] = mapped_column(
        String(32),
        default=SuggestionDecisionStatus.PENDING.value,
        nullable=False,
    )
    user_edited_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    user_feedback: Mapped[str | None] = mapped_column(Text, nullable=True)
    rewrite_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    analysis: Mapped[ResumeAnalysis] = relationship(back_populates="audit_suggestions")
