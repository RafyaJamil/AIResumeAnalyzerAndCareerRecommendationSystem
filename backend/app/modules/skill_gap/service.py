"""Skill Gap Analysis Agent service with PostgreSQL persistence and multi-career comparison."""

from __future__ import annotations

from collections import Counter
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import AgentExecutionStatus
from app.core.exceptions import NotFoundError, ValidationDomainError
from app.db.models.agent import AgentExecution
from app.db.models.learning import SkillGapAnalysis
from app.db.unit_of_work import UnitOfWork
from app.modules.llm.interfaces import LLMClient
from app.modules.nlp_processing.pipeline import ResumeTextPreprocessor
from app.modules.skill_gap.agent_graph import build_skill_gap_graph
from app.modules.skill_gap.calculator import SkillGapCalculator
from app.modules.skill_gap.schemas import (
    DetailedSkillGapReport,
    SkillGapComparisonItem,
    SkillGapComparisonResponse,
)
from app.modules.vector_search.interfaces import EmbeddingProvider


class SkillGapService:
    def __init__(
        self,
        session: AsyncSession,
        *,
        embedding_provider: EmbeddingProvider | None = None,
        llm_client: LLMClient | None = None,
    ) -> None:
        self._session = session
        self._embedding_provider = embedding_provider
        self._llm_client = llm_client
        self._calculator = SkillGapCalculator()

    async def get_report(self, *, report_id: UUID, user_id: UUID) -> SkillGapAnalysis:
        async with UnitOfWork(self._session) as uow:
            report = await uow.skill_gaps.get_for_user(report_id, user_id)
            if report is None:
                raise NotFoundError("Skill gap analysis not found.", error_code="skill_gap_not_found")
            return report

    async def list_reports(self, *, user_id: UUID) -> list[SkillGapAnalysis]:
        async with UnitOfWork(self._session) as uow:
            return await uow.skill_gaps.list_for_user(user_id)

    async def _load_resume_context(self, *, user_id: UUID, resume_id: UUID) -> dict[str, Any]:
        async with UnitOfWork(self._session) as uow:
            resume = await uow.resumes.get_for_user(resume_id, user_id)
            if resume is None:
                raise NotFoundError("Resume not found.", error_code="resume_not_found")
            if not resume.extracted_text:
                raise ValidationDomainError(
                    "Resume has not been parsed yet. Process the resume first.",
                    error_code="resume_not_parsed",
                )
            resume_skills = await uow.resume_skills.list_for_resume(resume.id)
            user_skills = [
                {
                    "skill_name": rs.skill.skill_name,
                    "slug": rs.skill.slug,
                    "confidence_score": rs.confidence_score,
                }
                for rs in resume_skills
            ]
            if resume.profile is not None:
                experience = resume.profile.experience
                projects = resume.profile.projects
                education = resume.profile.education
            else:
                nlp = ResumeTextPreprocessor().process(resume.extracted_text)
                experience = [e.model_dump() for e in nlp.experience]
                projects = [p.model_dump() for p in nlp.projects]
                education = [e.model_dump() for e in nlp.education]

            return {
                "user_skills": user_skills,
                "experience": experience,
                "projects": projects,
                "education": education,
            }

    async def analyze(
        self,
        *,
        user_id: UUID,
        resume_id: UUID,
        career_role_id: UUID,
    ) -> SkillGapAnalysis:
        ctx = await self._load_resume_context(user_id=user_id, resume_id=resume_id)

        async with UnitOfWork(self._session) as uow:
            role = await uow.career_roles.get_with_skills(career_role_id)
            if role is None:
                raise NotFoundError("Career role not found.", error_code="career_role_not_found")
            requirements = [
                {
                    "skill_slug": link.skill.slug,
                    "skill_name": link.skill.skill_name,
                    "importance": link.importance_level,
                    "weight": link.weight,
                    "target_proficiency": link.target_proficiency,
                }
                for link in role.role_skills
            ]
            execution = AgentExecution(
                user_id=user_id,
                resume_id=resume_id,
                workflow_name="skill_gap_agent",
                mode="analyze",
                status=AgentExecutionStatus.RUNNING.value,
                input_payload={"resume_id": str(resume_id), "career_role_id": str(career_role_id)},
                started_at=datetime.now(UTC),
            )
            await uow.agent_executions.add(execution)

        graph = build_skill_gap_graph(
            embedding_provider=self._embedding_provider,
            llm_client=self._llm_client,
        )
        final_state = await graph.ainvoke(
            {
                "user_id": user_id,
                "resume_id": resume_id,
                "career_role_id": career_role_id,
                "career_title": role.title,
                "career_description": role.description,
                "career_requirements": requirements,
                **ctx,
            }
        )
        detailed = DetailedSkillGapReport.model_validate(final_state["report"])

        async with UnitOfWork(self._session) as uow:
            record = SkillGapAnalysis(
                user_id=user_id,
                resume_id=resume_id,
                career_role_id=career_role_id,
                readiness_score=detailed.readiness_score,
                existing_skills=[s.model_dump(mode="json") for s in detailed.already_possessed_skills],
                weak_skills=[s.model_dump(mode="json") for s in detailed.partially_demonstrated_skills],
                missing_skills=[m.model_dump(mode="json") for m in detailed.missing_skills],
                gap_summary={
                    "career_title": detailed.career_title,
                    "skill_coverage_percentage": detailed.skill_coverage_percentage,
                    "strongly_demonstrated": [
                        s.model_dump(mode="json") for s in detailed.strongly_demonstrated_skills
                    ],
                    "optional_additional": [
                        s.model_dump(mode="json") for s in detailed.optional_additional_skills
                    ],
                    "critical_skill_gaps": detailed.critical_skill_gaps,
                    "recommended_learning_priority": [
                        p.model_dump(mode="json") for p in detailed.recommended_learning_priority
                    ],
                    "estimated_learning_difficulty": detailed.estimated_learning_difficulty,
                    "estimated_total_learning_hours": detailed.estimated_total_learning_hours,
                    "proficiency_disclaimer": detailed.proficiency_disclaimer,
                },
            )
            await uow.skill_gaps.add(record)
            exec_row = await uow.agent_executions.get_by_id(execution.id)
            if exec_row is not None:
                await uow.agent_executions.mark_finished(
                    exec_row,
                    status=AgentExecutionStatus.SUCCEEDED,
                    output_payload={
                        "report_id": str(record.id),
                        "readiness_score": detailed.readiness_score,
                        "coverage_pct": detailed.skill_coverage_percentage,
                    },
                )
            return record

    async def compare_careers(
        self,
        *,
        user_id: UUID,
        resume_id: UUID,
        career_role_ids: list[UUID],
    ) -> SkillGapComparisonResponse:
        ctx = await self._load_resume_context(user_id=user_id, resume_id=resume_id)
        graph = build_skill_gap_graph(
            embedding_provider=self._embedding_provider,
            llm_client=None,
        )

        comparisons: list[SkillGapComparisonItem] = []
        missing_counter: Counter[str] = Counter()

        async with UnitOfWork(self._session) as uow:
            roles_data: list[tuple[UUID, str, str, list[dict[str, Any]]]] = []
            for role_id in career_role_ids:
                role = await uow.career_roles.get_with_skills(role_id)
                if role is None:
                    raise NotFoundError(
                        f"Career role '{role_id}' not found.",
                        error_code="career_role_not_found",
                    )
                reqs = [
                    {
                        "skill_slug": link.skill.slug,
                        "skill_name": link.skill.skill_name,
                        "importance": link.importance_level,
                        "weight": link.weight,
                        "target_proficiency": link.target_proficiency,
                    }
                    for link in role.role_skills
                ]
                roles_data.append((role.id, role.title, role.description, reqs))

        for role_id, title, desc, reqs in roles_data:
            state = await graph.ainvoke(
                {
                    "user_id": user_id,
                    "resume_id": resume_id,
                    "career_role_id": role_id,
                    "career_title": title,
                    "career_description": desc,
                    "career_requirements": reqs,
                    **ctx,
                }
            )
            detailed = DetailedSkillGapReport.model_validate(state["report"])
            for m in detailed.missing_skills:
                missing_counter[m.skill_name] += 1
            comparisons.append(
                SkillGapComparisonItem(
                    career_role_id=role_id,
                    career_title=title,
                    skill_coverage_percentage=detailed.skill_coverage_percentage,
                    readiness_score=detailed.readiness_score,
                    critical_skill_gaps=detailed.critical_skill_gaps,
                    top_learning_priorities=[
                        p.skill_name for p in detailed.recommended_learning_priority[:4]
                    ],
                    estimated_learning_difficulty=detailed.estimated_learning_difficulty,
                    estimated_total_learning_hours=detailed.estimated_total_learning_hours,
                )
            )

        comparisons.sort(key=lambda c: c.readiness_score, reverse=True)
        shared_missing = [
            name for name, count in missing_counter.items() if count >= len(career_role_ids)
        ]
        return SkillGapComparisonResponse(
            resume_id=resume_id,
            comparisons=comparisons,
            shared_missing_skills=shared_missing,
            easiest_transition_career=comparisons[0].career_title if comparisons else None,
        )
