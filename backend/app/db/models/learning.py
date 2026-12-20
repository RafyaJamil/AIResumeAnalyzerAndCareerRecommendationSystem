"""Skill gap analysis, learning plans, milestones, resources, and progress tracking."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import MilestoneStatus, ResourceType
from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class SkillGapAnalysis(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "skill_gap_analysis"
    __table_args__ = (
        CheckConstraint(
            "readiness_score >= 0 AND readiness_score <= 100",
            name="ck_skill_gap_readiness_range",
        ),
        Index("ix_skill_gap_user_role", "user_id", "career_role_id"),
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
    readiness_score: Mapped[float] = mapped_column(Float, nullable=False)
    missing_skills: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    existing_skills: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    weak_skills: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    gap_summary: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)

    user: Mapped[User] = relationship(back_populates="skill_gap_analyses")  # type: ignore[name-defined]
    resume: Mapped[Resume | None] = relationship(back_populates="skill_gap_analyses")  # type: ignore[name-defined]
    career_role: Mapped[CareerRole] = relationship(back_populates="skill_gap_analyses")  # type: ignore[name-defined]
    learning_plans: Mapped[list[LearningPlan]] = relationship(back_populates="skill_gap_analysis")


class LearningPlan(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "learning_plans"
    __table_args__ = (
        CheckConstraint("hours_per_week > 0", name="ck_learning_plan_hours_positive"),
    )

    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    career_role_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("career_roles.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    skill_gap_analysis_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("skill_gap_analysis.id", ondelete="SET NULL"),
        nullable=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    roadmap: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    estimated_total_weeks: Mapped[int | None] = mapped_column(Integer, nullable=True)
    hours_per_week: Mapped[int] = mapped_column(Integer, default=8, nullable=False)
    model_metadata: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)

    user: Mapped[User] = relationship(back_populates="learning_plans")  # type: ignore[name-defined]
    career_role: Mapped[CareerRole] = relationship(back_populates="learning_plans")  # type: ignore[name-defined]
    skill_gap_analysis: Mapped[SkillGapAnalysis | None] = relationship(
        back_populates="learning_plans"
    )
    milestones: Mapped[list[LearningMilestone]] = relationship(
        back_populates="learning_plan",
        cascade="all, delete-orphan",
        order_by="LearningMilestone.sequence_order",
    )
    progress_entries: Mapped[list[LearningProgress]] = relationship(
        back_populates="learning_plan",
        cascade="all, delete-orphan",
    )


class LearningMilestone(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "learning_milestones"
    __table_args__ = (
        UniqueConstraint("learning_plan_id", "sequence_order", name="uq_plan_milestone_order"),
        CheckConstraint("sequence_order >= 1", name="ck_milestone_order_positive"),
    )

    learning_plan_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("learning_plans.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    sequence_order: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    target_skills: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    estimated_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)

    learning_plan: Mapped[LearningPlan] = relationship(back_populates="milestones")
    progress_entries: Mapped[list[LearningProgress]] = relationship(
        back_populates="milestone",
        cascade="all, delete-orphan",
    )


class LearningResource(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "learning_resources"
    __table_args__ = (
        UniqueConstraint("skill_id", "resource_url", name="uq_skill_resource_url"),
    )

    skill_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("skills.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    provider: Mapped[str] = mapped_column(String(160), nullable=False)
    resource_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    resource_type: Mapped[str] = mapped_column(
        String(64),
        default=ResourceType.COURSE.value,
        index=True,
        nullable=False,
    )
    difficulty_level: Mapped[str | None] = mapped_column(String(64), nullable=True)
    estimated_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)

    skill: Mapped[Skill] = relationship(back_populates="learning_resources")  # type: ignore[name-defined]
    progress_entries: Mapped[list[LearningProgress]] = relationship(back_populates="resource")


class LearningProgress(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "learning_progress"
    __table_args__ = (
        CheckConstraint(
            "progress_percent >= 0 AND progress_percent <= 100",
            name="ck_progress_percent_range",
        ),
        Index("ix_learning_progress_user_plan", "user_id", "learning_plan_id"),
    )

    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    learning_plan_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("learning_plans.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    milestone_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("learning_milestones.id", ondelete="CASCADE"),
        nullable=True,
    )
    resource_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("learning_resources.id", ondelete="SET NULL"),
        nullable=True,
    )
    status: Mapped[str] = mapped_column(
        String(32),
        default=MilestoneStatus.NOT_STARTED.value,
        index=True,
        nullable=False,
    )
    progress_percent: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped[User] = relationship(back_populates="learning_progress_entries")  # type: ignore[name-defined]
    learning_plan: Mapped[LearningPlan] = relationship(back_populates="progress_entries")
    milestone: Mapped[LearningMilestone | None] = relationship(back_populates="progress_entries")
    resource: Mapped[LearningResource | None] = relationship(back_populates="progress_entries")
