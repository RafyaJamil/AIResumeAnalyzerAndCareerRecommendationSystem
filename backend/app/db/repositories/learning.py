"""Repositories for skill gaps, learning plans, resources, and progress tracking."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.constants import MilestoneStatus
from app.db.models.learning import (
    LearningMilestone,
    LearningPlan,
    LearningProgress,
    LearningResource,
    SkillGapAnalysis,
)
from app.db.repositories.base import BaseRepository


class SkillGapRepository(BaseRepository[SkillGapAnalysis]):
    model = SkillGapAnalysis

    async def get_for_user(self, report_id: UUID, user_id: UUID) -> SkillGapAnalysis | None:
        stmt = select(SkillGapAnalysis).where(
            SkillGapAnalysis.id == report_id,
            SkillGapAnalysis.user_id == user_id,
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def list_for_user(self, user_id: UUID) -> list[SkillGapAnalysis]:
        stmt = (
            select(SkillGapAnalysis)
            .where(SkillGapAnalysis.user_id == user_id)
            .order_by(SkillGapAnalysis.created_at.desc())
        )
        return list((await self._session.execute(stmt)).scalars().all())


class LearningPlanRepository(BaseRepository[LearningPlan]):
    model = LearningPlan

    async def list_for_user(self, user_id: UUID) -> list[LearningPlan]:
        stmt = (
            select(LearningPlan)
            .where(LearningPlan.user_id == user_id)
            .options(
                selectinload(LearningPlan.milestones),
                selectinload(LearningPlan.progress_entries),
            )
            .order_by(LearningPlan.created_at.desc())
        )
        return list((await self._session.execute(stmt)).scalars().all())

    async def get_for_user(self, plan_id: UUID, user_id: UUID) -> LearningPlan | None:
        stmt = (
            select(LearningPlan)
            .where(LearningPlan.id == plan_id, LearningPlan.user_id == user_id)
            .options(
                selectinload(LearningPlan.milestones),
                selectinload(LearningPlan.progress_entries),
            )
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def get_milestone(self, plan_id: UUID, milestone_id: UUID) -> LearningMilestone | None:
        stmt = select(LearningMilestone).where(
            LearningMilestone.id == milestone_id,
            LearningMilestone.learning_plan_id == plan_id,
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()


class LearningResourceRepository(BaseRepository[LearningResource]):
    model = LearningResource

    async def list_for_skill(self, skill_id: UUID) -> list[LearningResource]:
        stmt = (
            select(LearningResource)
            .where(LearningResource.skill_id == skill_id)
            .order_by(LearningResource.title.asc())
        )
        return list((await self._session.execute(stmt)).scalars().all())


class LearningProgressRepository(BaseRepository[LearningProgress]):
    model = LearningProgress

    async def list_for_plan(self, user_id: UUID, plan_id: UUID) -> list[LearningProgress]:
        stmt = select(LearningProgress).where(
            LearningProgress.user_id == user_id,
            LearningProgress.learning_plan_id == plan_id,
        )
        return list((await self._session.execute(stmt)).scalars().all())

    async def record_progress(
        self,
        *,
        user_id: UUID,
        learning_plan_id: UUID,
        milestone_id: UUID | None,
        resource_id: UUID | None,
        status: MilestoneStatus,
        progress_percent: float,
        notes: str | None = None,
    ) -> LearningProgress:
        stmt = select(LearningProgress).where(
            LearningProgress.user_id == user_id,
            LearningProgress.learning_plan_id == learning_plan_id,
            LearningProgress.milestone_id == milestone_id,
            LearningProgress.resource_id == resource_id,
        )
        entry = (await self._session.execute(stmt)).scalar_one_or_none()
        now = datetime.now(UTC)
        if entry is None:
            entry = LearningProgress(
                user_id=user_id,
                learning_plan_id=learning_plan_id,
                milestone_id=milestone_id,
                resource_id=resource_id,
            )
            self._session.add(entry)
        entry.status = status.value
        entry.progress_percent = progress_percent
        entry.notes = notes
        if status == MilestoneStatus.IN_PROGRESS and entry.started_at is None:
            entry.started_at = now
        if status == MilestoneStatus.COMPLETED:
            entry.started_at = entry.started_at or now
            entry.completed_at = now
            entry.progress_percent = 100.0
        await self._session.flush()
        return entry
