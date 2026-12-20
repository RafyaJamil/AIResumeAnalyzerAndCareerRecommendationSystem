"""Learning plan service coordinating roadmap generation and milestone tracking."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import MilestoneStatus
from app.core.exceptions import NotFoundError, PipelineNotImplementedError
from app.db.models.learning import LearningMilestone, LearningPlan
from app.modules.learning_plan.repository import LearningPlanRepository
from app.modules.llm.interfaces import LLMClient


class LearningPlanService:
    def __init__(self, session: AsyncSession, llm_client: LLMClient) -> None:
        self._session = session
        self._repo = LearningPlanRepository(session)
        self._llm_client = llm_client

    async def list_plans(self, user_id: UUID) -> list[LearningPlan]:
        return await self._repo.list_by_user(user_id)

    async def get_plan(self, *, plan_id: UUID, user_id: UUID) -> LearningPlan:
        plan = await self._repo.get_by_id_for_user(plan_id, user_id)
        if plan is None:
            raise NotFoundError("Learning plan not found.", error_code="learning_plan_not_found")
        return plan

    async def update_milestone_status(
        self,
        *,
        plan_id: UUID,
        milestone_id: UUID,
        user_id: UUID,
        new_status: MilestoneStatus,
    ) -> LearningMilestone:
        await self.get_plan(plan_id=plan_id, user_id=user_id)
        milestone = await self._repo.get_milestone(plan_id, milestone_id)
        if milestone is None:
            raise NotFoundError("Milestone not found.", error_code="milestone_not_found")
        milestone.status = new_status.value
        await self._session.commit()
        return milestone

    async def generate(
        self,
        *,
        user_id: UUID,
        career_path_id: UUID,
        skill_gap_report_id: UUID | None,
        hours_per_week: int,
    ) -> LearningPlan:
        raise PipelineNotImplementedError(
            "Personalized LLM learning roadmap generation is scheduled for Phase 4."
        )
