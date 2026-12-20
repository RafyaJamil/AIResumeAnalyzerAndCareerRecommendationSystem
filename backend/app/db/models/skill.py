"""Canonical skills taxonomy and extracted resume-to-skill associations."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import CheckConstraint, Float, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import SkillCategory
from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Skill(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "skills"

    skill_name: Mapped[str] = mapped_column(String(160), unique=True, index=True, nullable=False)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    category: Mapped[str] = mapped_column(
        String(64),
        default=SkillCategory.OTHER.value,
        index=True,
        nullable=False,
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    aliases: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)

    resume_associations: Mapped[list[ResumeSkill]] = relationship(back_populates="skill")
    career_associations: Mapped[list[CareerSkill]] = relationship(back_populates="skill")  # type: ignore[name-defined]
    learning_resources: Mapped[list[LearningResource]] = relationship(  # type: ignore[name-defined]
        back_populates="skill",
        cascade="all, delete-orphan",
    )


class ResumeSkill(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "resume_skills"
    __table_args__ = (
        UniqueConstraint("resume_id", "skill_id", name="uq_resume_skill"),
        CheckConstraint(
            "confidence_score >= 0 AND confidence_score <= 1",
            name="ck_resume_skill_confidence_range",
        ),
        CheckConstraint(
            "proficiency_estimate IS NULL OR (proficiency_estimate >= 0 AND proficiency_estimate <= 1)",
            name="ck_resume_skill_proficiency_range",
        ),
    )

    resume_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("resumes.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    skill_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("skills.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    proficiency_estimate: Mapped[float | None] = mapped_column(Float, nullable=True)
    evidence: Mapped[str | None] = mapped_column(Text, nullable=True)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)
    extraction_source: Mapped[str] = mapped_column(String(64), default="hybrid", nullable=False)

    resume: Mapped[Resume] = relationship(back_populates="skills")  # type: ignore[name-defined]
    skill: Mapped[Skill] = relationship(back_populates="resume_associations")
