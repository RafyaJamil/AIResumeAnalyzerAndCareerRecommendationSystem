"""Career roles, required role skills, and recommendation results."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import CheckConstraint, Float, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import SkillImportance
from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class CareerRole(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "career_roles"

    slug: Mapped[str] = mapped_column(String(160), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(200), index=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    career_category: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    seniority_level: Mapped[str] = mapped_column(String(64), default="mid", nullable=False)
    typical_responsibilities: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)

    role_skills: Mapped[list[CareerSkill]] = relationship(
        back_populates="career_role",
        cascade="all, delete-orphan",
    )
    recommendations: Mapped[list[CareerRecommendation]] = relationship(
        back_populates="career_role",
        cascade="all, delete-orphan",
    )
    skill_gap_analyses: Mapped[list[SkillGapAnalysis]] = relationship(  # type: ignore[name-defined]
        back_populates="career_role",
        cascade="all, delete-orphan",
    )
    learning_plans: Mapped[list[LearningPlan]] = relationship(  # type: ignore[name-defined]
        back_populates="career_role",
        cascade="all, delete-orphan",
    )


class CareerSkill(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "career_skills"
    __table_args__ = (
        UniqueConstraint("career_role_id", "skill_id", name="uq_career_role_skill"),
        CheckConstraint("weight > 0", name="ck_career_skill_weight_positive"),
        CheckConstraint(
            "target_proficiency >= 0 AND target_proficiency <= 1",
            name="ck_career_skill_proficiency_range",
        ),
    )

    career_role_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("career_roles.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    skill_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("skills.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    importance_level: Mapped[str] = mapped_column(
        String(32),
        default=SkillImportance.REQUIRED.value,
        nullable=False,
    )
    weight: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    target_proficiency: Mapped[float] = mapped_column(Float, default=0.7, nullable=False)

    career_role: Mapped[CareerRole] = relationship(back_populates="role_skills")
    skill: Mapped[Skill] = relationship(back_populates="career_associations")  # type: ignore[name-defined]


class CareerRecommendation(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "career_recommendations"
    __table_args__ = (
        Index("ix_career_recs_user_role", "user_id", "career_role_id"),
        CheckConstraint(
            "match_score >= 0 AND match_score <= 100",
            name="ck_career_rec_match_score_range",
        ),
        UniqueConstraint(
            "user_id",
            "resume_id",
            "career_role_id",
            name="uq_recommendation_user_resume_role",
        ),
    )

    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    resume_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("resumes.id", ondelete="CASCADE"),
        index=True,
        nullable=True,
    )
    career_role_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("career_roles.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    match_score: Mapped[float] = mapped_column(Float, nullable=False)
    semantic_similarity_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    skill_overlap_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    score_breakdown: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)

    user: Mapped[User] = relationship(back_populates="career_recommendations")  # type: ignore[name-defined]
    resume: Mapped[Resume | None] = relationship(back_populates="career_recommendations")  # type: ignore[name-defined]
    career_role: Mapped[CareerRole] = relationship(back_populates="recommendations")
