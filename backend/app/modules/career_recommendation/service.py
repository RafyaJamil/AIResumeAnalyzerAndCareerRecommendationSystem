"""Career Discovery Agent service orchestrating LangGraph ranking, Q&A, and PostgreSQL persistence."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import AgentExecutionStatus
from app.core.exceptions import NotFoundError, ValidationDomainError
from app.db.models.agent import AgentExecution
from app.db.models.career import CareerRecommendation, CareerRole
from app.db.unit_of_work import UnitOfWork
from app.modules.career_recommendation.agent_graph import build_career_discovery_graph
from app.modules.career_recommendation.engine import (
    ArtifactMLCareerRanker,
    HybridCareerRecommendationEngine,
)
from app.modules.career_recommendation.knowledge_base import seed_career_knowledge_base
from app.modules.career_recommendation.repository import CareerRepository
from app.modules.career_recommendation.schemas import (
    CareerAskResponse,
    CareerRecommendationItem,
    CareerRoleDetailResponse,
)
from app.modules.llm.interfaces import LLMClient
from app.modules.nlp_processing.pipeline import ResumeTextPreprocessor
from app.modules.vector_search.interfaces import EmbeddingProvider
from app.modules.vector_search.reranker import Reranker


class CareerRecommendationService:
    def __init__(
        self,
        session: AsyncSession,
        *,
        embedding_provider: EmbeddingProvider | None = None,
        reranker: Reranker | None = None,
        llm_client: LLMClient | None = None,
        ml_ranker: ArtifactMLCareerRanker | None = None,
    ) -> None:
        self._session = session
        self._repo = CareerRepository(session)
        self._embedding_provider = embedding_provider
        self._llm_client = llm_client
        self._engine = HybridCareerRecommendationEngine(
            embedding_provider=embedding_provider,
            reranker=reranker,
            ml_ranker=ml_ranker,
        )

    async def seed_knowledge_base(self) -> dict[str, int]:
        return await seed_career_knowledge_base(
            self._session,
            embedding_provider=self._embedding_provider,
        )

    async def list_career_roles(self, *, limit: int = 50, offset: int = 0) -> list[CareerRole]:
        return await self._repo.list_career_roles(limit=limit, offset=offset)

    async def get_career_role_detail(self, role_id: UUID) -> CareerRoleDetailResponse:
        async with UnitOfWork(self._session) as uow:
            role = await uow.career_roles.get_with_skills(role_id)
            if role is None:
                raise NotFoundError("Career role not found.", error_code="career_role_not_found")
            return CareerRoleDetailResponse(
                id=role.id,
                slug=role.slug,
                title=role.title,
                description=role.description,
                career_category=role.career_category,
                seniority_level=role.seniority_level,
                typical_responsibilities=role.typical_responsibilities,
                required_skills=[
                    {
                        "skill_id": str(link.skill.id),
                        "skill_slug": link.skill.slug,
                        "skill_name": link.skill.skill_name,
                        "category": link.skill.category,
                        "importance_level": link.importance_level,
                        "weight": link.weight,
                        "target_proficiency": link.target_proficiency,
                    }
                    for link in role.role_skills
                ],
            )

    async def get_recommendations(
        self,
        *,
        user_id: UUID,
        resume_id: UUID,
    ) -> list[CareerRecommendation]:
        return await self._repo.list_recommendations_for_user(
            user_id=user_id,
            resume_id=resume_id,
        )

    async def _load_user_context(
        self,
        *,
        user_id: UUID,
        resume_id: UUID,
    ) -> dict[str, Any]:
        async with UnitOfWork(self._session) as uow:
            resume = await uow.resumes.get_for_user(resume_id, user_id)
            if resume is None:
                raise NotFoundError("Resume not found.", error_code="resume_not_found")
            if not resume.extracted_text:
                raise ValidationDomainError(
                    "Resume has not been processed yet. Process the resume first.",
                    error_code="resume_not_parsed",
                )

            roles = await uow.career_roles.list_catalog(limit=200)
            if not roles:
                await seed_career_knowledge_base(
                    self._session,
                    embedding_provider=self._embedding_provider,
                )
                roles = await uow.career_roles.list_catalog(limit=200)
            role_id_map = {r.slug: r.id for r in roles}

            resume_skills = await uow.resume_skills.list_for_resume(resume.id)
            skills_payload = [
                {
                    "skill_name": rs.skill.skill_name,
                    "slug": rs.skill.slug,
                    "category": rs.skill.category,
                    "confidence_score": rs.confidence_score,
                }
                for rs in resume_skills
            ]

            if resume.profile is not None:
                education = resume.profile.education
                experience = resume.profile.experience
                projects = resume.profile.projects
                certifications = resume.profile.certifications
                total_exp_months = int(
                    resume.profile.extracted_entities.get("total_experience_months", 0)
                )
            else:
                nlp = ResumeTextPreprocessor().process(resume.extracted_text)
                education = [e.model_dump() for e in nlp.education]
                experience = [e.model_dump() for e in nlp.experience]
                projects = [p.model_dump() for p in nlp.projects]
                certifications = [c.model_dump() for c in nlp.certifications]
                total_exp_months = nlp.total_experience_months

            return {
                "raw_text": resume.extracted_text,
                "user_skills": skills_payload,
                "education": education,
                "experience": experience,
                "projects": projects,
                "certifications": certifications,
                "total_experience_months": total_exp_months,
                "role_id_map": role_id_map,
            }

    async def generate_recommendations(
        self,
        *,
        user_id: UUID,
        resume_id: UUID,
        user_interests: list[str] | None = None,
        preferred_career_goals: list[str] | None = None,
        top_k: int = 5,
    ) -> list[CareerRecommendationItem]:
        ctx = await self._load_user_context(user_id=user_id, resume_id=resume_id)

        async with UnitOfWork(self._session) as uow:
            execution = AgentExecution(
                user_id=user_id,
                resume_id=resume_id,
                workflow_name="career_discovery_agent",
                mode="recommend",
                status=AgentExecutionStatus.RUNNING.value,
                input_payload={"resume_id": str(resume_id), "top_k": top_k},
                started_at=datetime.now(UTC),
            )
            await uow.agent_executions.add(execution)

        graph = build_career_discovery_graph(
            engine=self._engine,
            llm_client=self._llm_client,
        )
        final_state = await graph.ainvoke(
            {
                "mode": "recommend",
                "user_id": user_id,
                "resume_id": resume_id,
                **ctx,
                "user_interests": user_interests or [],
                "preferred_career_goals": preferred_career_goals or [],
                "top_k": top_k,
            }
        )

        items = [
            CareerRecommendationItem.model_validate(item)
            for item in final_state.get("recommendations", [])
        ]

        async with UnitOfWork(self._session) as uow:
            for item in items:
                if item.career_role_id is None:
                    continue
                await uow.career_recommendations.upsert_recommendation(
                    user_id=user_id,
                    resume_id=resume_id,
                    career_role_id=item.career_role_id,
                    match_score=item.match_percentage,
                    semantic_similarity_score=item.score_breakdown.get("semantic_similarity"),
                    skill_overlap_score=item.score_breakdown.get("skill_overlap"),
                    explanation=item.why_this_career_suits_you,
                    score_breakdown={
                        **item.score_breakdown,
                        "matching_skills": item.matching_skills,
                        "missing_skills": item.missing_skills,
                        "relevant_projects": item.relevant_projects,
                        "possible_challenges": item.possible_challenges,
                        "recommended_next_steps": item.recommended_next_steps,
                    },
                )
            exec_row = await uow.agent_executions.get_by_id(execution.id)
            if exec_row is not None:
                await uow.agent_executions.mark_finished(
                    exec_row,
                    status=AgentExecutionStatus.SUCCEEDED,
                    output_payload={"recommendations_count": len(items)},
                )

        return items

    async def ask_career_question(
        self,
        *,
        user_id: UUID,
        resume_id: UUID,
        question: str,
        user_interests: list[str] | None = None,
        preferred_career_goals: list[str] | None = None,
    ) -> CareerAskResponse:
        ctx = await self._load_user_context(user_id=user_id, resume_id=resume_id)
        graph = build_career_discovery_graph(
            engine=self._engine,
            llm_client=self._llm_client,
        )
        final_state = await graph.ainvoke(
            {
                "mode": "qa",
                "user_id": user_id,
                "resume_id": resume_id,
                **ctx,
                "user_interests": user_interests or [],
                "preferred_career_goals": preferred_career_goals or [],
                "question": question,
            }
        )
        return CareerAskResponse(
            question=question,
            answer=str(final_state.get("qa_answer") or ""),
            referenced_careers=list(final_state.get("referenced_careers", [])),
            evidence_used=list(final_state.get("evidence_used", [])),
            llm_used=bool(final_state.get("llm_used", False)),
        )
