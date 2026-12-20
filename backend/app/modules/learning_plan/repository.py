"""Repository for learning plans and milestone progress tracking."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models.learning import LearningMilestone, LearningPlan


class LearningPlanRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_by_user(self, user_id: UUID) -> list[LearningPlan]:
        stmt = (
            select(LearningPlan)
            .where(LearningPlan.user_id == user_id)
            .options(selectinload(LearningPlan.milestones))
            .order_by(LearningPlan.created_at.desc())
        )
        return list((await self._session.execute(stmt)).scalars().all())

    async def get_by_id_for_user(self, plan_id: UUID, user_id: UUID) -> LearningPlan | None:
        stmt = (
            select(LearningPlan)
            .where(LearningPlan.id == plan_id, LearningPlan.user_id == user_id)
            .options(selectinload(LearningPlan.milestones))
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def get_milestone(self, plan_id: UUID, milestone_id: UUID) -> LearningMilestone | None:
        stmt = select(LearningMilestone).where(
            LearningMilestone.id == milestone_id,
            LearningMilestone.learning_plan_id == plan_id,
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()
