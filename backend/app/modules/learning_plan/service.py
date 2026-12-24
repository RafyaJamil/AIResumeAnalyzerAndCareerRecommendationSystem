"""Learning Plan Agent service orchestrating LangGraph roadmap generation and progress tracking."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import AgentExecutionStatus, MilestoneStatus, ResourceType
from app.core.exceptions import NotFoundError
from app.db.models.agent import AgentExecution
from app.db.models.learning import LearningMilestone, LearningPlan, LearningProgress
from app.db.repositories.learning import LearningPlanRepository, LearningProgressRepository
from app.db.unit_of_work import UnitOfWork
from app.modules.learning_plan.agent_graph import build_learning_plan_graph
from app.modules.learning_plan.resources_catalog import seed_learning_resources
from app.modules.learning_plan.schemas import (
    KnowledgeLevel,
    LearningPhasePlan,
    LearningPlanProgressSummary,
    LearningPlanResponse,
    LearningStylePreference,
)
from app.modules.llm.interfaces import LLMClient
from app.modules.skill_gap.service import SkillGapService


class LearningPlanService:
    def __init__(
        self,
        session: AsyncSession,
        llm_client: LLMClient | None = None,
    ) -> None:
        self._session = session
        self._repo = LearningPlanRepository(session)
        self._progress_repo = LearningProgressRepository(session)
        self._llm_client = llm_client

    async def seed_resources(self) -> dict[str, int]:
        count = await seed_learning_resources(self._session)
        return {"resources_created": count}

    def build_progress_summary(self, plan: LearningPlan) -> LearningPlanProgressSummary:
        total = len(plan.milestones)
        progress_by_milestone = {
            p.milestone_id: p.status
            for p in getattr(plan, "progress_entries", [])
            if p.milestone_id is not None
        }
        completed = 0
        skill_status: dict[str, str] = {}
        milestone_statuses: dict[str, str] = {}

        for m in plan.milestones:
            st = progress_by_milestone.get(m.id, MilestoneStatus.NOT_STARTED.value)
            milestone_statuses[str(m.id)] = st
            if st == MilestoneStatus.COMPLETED.value:
                completed += 1
            for skill in m.target_skills:
                prev = skill_status.get(skill)
                if prev != MilestoneStatus.COMPLETED.value:
                    skill_status[skill] = st

        pct = round((completed / total) * 100.0, 2) if total > 0 else 0.0
        return LearningPlanProgressSummary(
            completed_milestones=completed,
            pending_milestones=max(0, total - completed),
            total_milestones=total,
            progress_percentage=pct,
            skill_completion_status=skill_status,
            milestone_statuses=milestone_statuses,
        )

    def to_response(self, plan: LearningPlan) -> LearningPlanResponse:
        resp = LearningPlanResponse.model_validate(plan)
        resp.progress_summary = self.build_progress_summary(plan)
        return resp

    async def list_plans(self, user_id: UUID) -> list[LearningPlan]:
        return await self._repo.list_for_user(user_id)

    async def get_plan(self, *, plan_id: UUID, user_id: UUID) -> LearningPlan:
        plan = await self._repo.get_for_user(plan_id, user_id)
        if plan is None:
            raise NotFoundError("Learning plan not found.", error_code="learning_plan_not_found")
        return plan

    async def update_milestone_progress(
        self,
        *,
        plan_id: UUID,
        milestone_id: UUID,
        user_id: UUID,
        status: MilestoneStatus,
        progress_percent: float = 0.0,
        notes: str | None = None,
    ) -> LearningProgress:
        await self.get_plan(plan_id=plan_id, user_id=user_id)
        milestone = await self._repo.get_milestone(plan_id, milestone_id)
        if milestone is None:
            raise NotFoundError("Milestone not found.", error_code="milestone_not_found")
        entry = await self._progress_repo.record_progress(
            user_id=user_id,
            learning_plan_id=plan_id,
            milestone_id=milestone_id,
            resource_id=None,
            status=status,
            progress_percent=progress_percent,
            notes=notes,
        )
        await self._session.commit()
        return entry

    async def _prepare_agent_inputs(
        self,
        *,
        user_id: UUID,
        career_role_id: UUID,
        resume_id: UUID | None,
        skill_gap_analysis_id: UUID | None,
    ) -> tuple[str, list[str], list[str], list[dict[str, Any]], UUID | None]:
        resolved_gap_id = skill_gap_analysis_id

        if resolved_gap_id is None and resume_id is not None:
            gap_service = SkillGapService(self._session, llm_client=self._llm_client)
            gap_report = await gap_service.analyze(
                user_id=user_id,
                resume_id=resume_id,
                career_role_id=career_role_id,
            )
            resolved_gap_id = gap_report.id

        async with UnitOfWork(self._session) as uow:
            role = await uow.career_roles.get_with_skills(career_role_id)
            if role is None:
                raise NotFoundError("Career role not found.", error_code="career_role_not_found")

            if resolved_gap_id is not None:
                gap = await uow.skill_gaps.get_for_user(resolved_gap_id, user_id)
                if gap is None:
                    raise NotFoundError("Skill gap analysis not found.", error_code="skill_gap_not_found")
                summary = gap.gap_summary or {}
                strong = [s["skill_slug"] for s in summary.get("strongly_demonstrated", [])]
                partial = [s["skill_slug"] for s in gap.weak_skills]
                prioritized = list(summary.get("recommended_learning_priority", []))
                return role.title, strong, partial, prioritized, gap.id

            # Fallback when no resume/gap report is supplied: build from career role requirements
            prioritized = [
                {
                    "skill_slug": link.skill.slug,
                    "skill_name": link.skill.skill_name,
                    "importance": link.importance_level,
                    "estimated_hours": 24,
                }
                for link in role.role_skills
            ]
            return role.title, [], [], prioritized, None

    async def generate(
        self,
        *,
        user_id: UUID,
        career_role_id: UUID,
        resume_id: UUID | None = None,
        skill_gap_analysis_id: UUID | None = None,
        hours_per_week: int = 10,
        knowledge_level: KnowledgeLevel = "intermediate",
        learning_preference: LearningStylePreference = "balanced",
        preferred_resource_types: list[ResourceType] | None = None,
    ) -> LearningPlan:
        career_title, strong, partial, prioritized, gap_id = await self._prepare_agent_inputs(
            user_id=user_id,
            career_role_id=career_role_id,
            resume_id=resume_id,
            skill_gap_analysis_id=skill_gap_analysis_id,
        )

        async with UnitOfWork(self._session) as uow:
            execution = AgentExecution(
                user_id=user_id,
                resume_id=resume_id,
                workflow_name="learning_plan_agent",
                mode="generate",
                status=AgentExecutionStatus.RUNNING.value,
                input_payload={
                    "career_role_id": str(career_role_id),
                    "hours_per_week": hours_per_week,
                    "knowledge_level": knowledge_level,
                    "learning_preference": learning_preference,
                },
                started_at=datetime.now(UTC),
            )
            await uow.agent_executions.add(execution)

        graph = build_learning_plan_graph(llm_client=self._llm_client)
        final_state = await graph.ainvoke(
            {
                "user_id": user_id,
                "career_role_id": career_role_id,
                "career_title": career_title,
                "existing_strongly_demonstrated": strong,
                "existing_partial_skills": partial,
                "prioritized_gaps": prioritized,
                "hours_per_week": hours_per_week,
                "knowledge_level": knowledge_level,
                "learning_preference": learning_preference,
                "preferred_resource_types": preferred_resource_types or [],
            }
        )

        phases = [LearningPhasePlan.model_validate(p) for p in final_state.get("phases", [])]
        total_weeks = int(final_state.get("total_weeks", 1))
        summary = str(final_state.get("roadmap_summary", ""))

        async with UnitOfWork(self._session) as uow:
            plan = LearningPlan(
                user_id=user_id,
                career_role_id=career_role_id,
                skill_gap_analysis_id=gap_id,
                title=f"{career_title} Personalized Roadmap ({hours_per_week} hrs/week)",
                roadmap={
                    "summary": summary,
                    "knowledge_level": knowledge_level,
                    "learning_preference": learning_preference,
                    "skipped_mastered_skills": strong,
                    "phases": [p.model_dump(mode="json") for p in phases],
                },
                estimated_total_weeks=total_weeks,
                hours_per_week=hours_per_week,
                model_metadata={
                    "workflow": "langgraph:learning_plan_agent",
                    "llm_used": bool(final_state.get("llm_used", False)),
                    "agent_execution_id": str(execution.id),
                },
            )
            await uow.learning_plans.add(plan)

            seq = 1
            for phase in phases:
                for ms in phase.milestones:
                    milestone_row = LearningMilestone(
                        learning_plan_id=plan.id,
                        sequence_order=seq,
                        title=f"Week {ms.week_number}: {ms.title}",
                        description=(
                            f"Assignments: {'; '.join(ms.practical_assignments)} | "
                            f"Checkpoint: {ms.assessment_checkpoint}"
                        ),
                        target_skills=ms.skills_to_acquire,
                        estimated_hours=ms.estimated_hours,
                    )
                    self._session.add(milestone_row)
                    await self._session.flush()
                    await uow.learning_progress.record_progress(
                        user_id=user_id,
                        learning_plan_id=plan.id,
                        milestone_id=milestone_row.id,
                        resource_id=None,
                        status=MilestoneStatus.NOT_STARTED,
                        progress_percent=0.0,
                    )
                    seq += 1

            exec_row = await uow.agent_executions.get_by_id(execution.id)
            if exec_row is not None:
                await uow.agent_executions.mark_finished(
                    exec_row,
                    status=AgentExecutionStatus.SUCCEEDED,
                    output_payload={"plan_id": str(plan.id), "total_weeks": total_weeks},
                )

        return await self.get_plan(plan_id=plan.id, user_id=user_id)

    async def regenerate(
        self,
        *,
        plan_id: UUID,
        user_id: UUID,
        hours_per_week: int,
        knowledge_level: KnowledgeLevel = "intermediate",
        learning_preference: LearningStylePreference = "balanced",
        preferred_resource_types: list[ResourceType] | None = None,
    ) -> LearningPlan:
        existing = await self.get_plan(plan_id=plan_id, user_id=user_id)
        career_title, strong, partial, prioritized, _ = await self._prepare_agent_inputs(
            user_id=user_id,
            career_role_id=existing.career_role_id,
            resume_id=None,
            skill_gap_analysis_id=existing.skill_gap_analysis_id,
        )

        graph = build_learning_plan_graph(llm_client=self._llm_client)
        final_state = await graph.ainvoke(
            {
                "user_id": user_id,
                "career_role_id": existing.career_role_id,
                "career_title": career_title,
                "existing_strongly_demonstrated": strong,
                "existing_partial_skills": partial,
                "prioritized_gaps": prioritized,
                "hours_per_week": hours_per_week,
                "knowledge_level": knowledge_level,
                "learning_preference": learning_preference,
                "preferred_resource_types": preferred_resource_types or [],
            }
        )

        phases = [LearningPhasePlan.model_validate(p) for p in final_state.get("phases", [])]
        total_weeks = int(final_state.get("total_weeks", 1))

        async with UnitOfWork(self._session) as uow:
            plan = await uow.learning_plans.get_for_user(plan_id, user_id)
            assert plan is not None
            await self._session.execute(
                delete(LearningProgress).where(LearningProgress.learning_plan_id == plan.id)
            )
            await self._session.execute(
                delete(LearningMilestone).where(LearningMilestone.learning_plan_id == plan.id)
            )
            plan.title = f"{career_title} Personalized Roadmap ({hours_per_week} hrs/week)"
            plan.hours_per_week = hours_per_week
            plan.estimated_total_weeks = total_weeks
            plan.roadmap = {
                "summary": str(final_state.get("roadmap_summary", "")),
                "knowledge_level": knowledge_level,
                "learning_preference": learning_preference,
                "skipped_mastered_skills": strong,
                "phases": [p.model_dump(mode="json") for p in phases],
            }

            seq = 1
            for phase in phases:
                for ms in phase.milestones:
                    milestone_row = LearningMilestone(
                        learning_plan_id=plan.id,
                        sequence_order=seq,
                        title=f"Week {ms.week_number}: {ms.title}",
                        description=(
                            f"Assignments: {'; '.join(ms.practical_assignments)} | "
                            f"Checkpoint: {ms.assessment_checkpoint}"
                        ),
                        target_skills=ms.skills_to_acquire,
                        estimated_hours=ms.estimated_hours,
                    )
                    self._session.add(milestone_row)
                    await self._session.flush()
                    await uow.learning_progress.record_progress(
                        user_id=user_id,
                        learning_plan_id=plan.id,
                        milestone_id=milestone_row.id,
                        resource_id=None,
                        status=MilestoneStatus.NOT_STARTED,
                        progress_percent=0.0,
                    )
                    seq += 1

        return await self.get_plan(plan_id=plan_id, user_id=user_id)
