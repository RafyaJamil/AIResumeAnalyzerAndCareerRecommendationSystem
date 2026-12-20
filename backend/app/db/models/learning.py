"""Skill gap reports, learning plans, and roadmap milestones."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import MilestoneStatus
from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class SkillGapReport(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "skill_gap_reports"

    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    resume_version_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("resume_versions.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    career_path_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("career_paths.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    readiness_score: Mapped[float] = mapped_column(Float, nullable=False)
    matched_skills: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    weak_skills: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    missing_skills: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    gap_summary: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class LearningPlan(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "learning_plans"

    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    career_path_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("career_paths.id", ondelete="CASCADE"),
        nullable=False,
    )
    skill_gap_report_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("skill_gap_reports.id", ondelete="SET NULL"),
        nullable=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    estimated_total_weeks: Mapped[int | None] = mapped_column(Integer, nullable=True)
    hours_per_week: Mapped[int] = mapped_column(Integer, default=8, nullable=False)
    model_metadata: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)

    milestones: Mapped[list[LearningMilestone]] = relationship(
        back_populates="learning_plan",
        cascade="all, delete-orphan",
        order_by="LearningMilestone.sequence_order",
    )


class LearningMilestone(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "learning_milestones"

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
    recommended_resources: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    estimated_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(
        String(32),
        default=MilestoneStatus.NOT_STARTED.value,
        nullable=False,
    )

    learning_plan: Mapped[LearningPlan] = relationship(back_populates="milestones")
