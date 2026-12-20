"""Learning plan repository adapter delegating to db learning repositories."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.learning import LearningMilestone, LearningPlan
from app.db.repositories.learning import LearningPlanRepository as DBLearningPlanRepository


class LearningPlanRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._repo = DBLearningPlanRepository(session)

    async def list_by_user(self, user_id: UUID) -> list[LearningPlan]:
        return await self._repo.list_for_user(user_id)

    async def get_by_id_for_user(self, plan_id: UUID, user_id: UUID) -> LearningPlan | None:
        return await self._repo.get_for_user(plan_id, user_id)

    async def get_milestone(self, plan_id: UUID, milestone_id: UUID) -> LearningMilestone | None:
        return await self._repo.get_milestone(plan_id, milestone_id)
