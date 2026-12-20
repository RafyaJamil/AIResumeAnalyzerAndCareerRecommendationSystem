"""High-level transactional database service wrapping UnitOfWork operations."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import (
    AgentExecutionStatus,
    EmbeddingEntityType,
    MilestoneStatus,
    ResumeProcessingStatus,
)
from app.core.exceptions import NotFoundError
from app.db.models.agent import AgentExecution
from app.db.models.learning import LearningProgress
from app.db.models.resume import Resume, ResumeProfile
from app.db.schemas import ResumeProfileUpsert, ResumeSkillUpsert, VectorEmbeddingUpsert
from app.db.unit_of_work import UnitOfWork


class DatabaseService:
    """Orchestrates multi-table atomic writes across repositories."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save_parsed_resume_bundle(
        self,
        *,
        resume_id: UUID,
        user_id: UUID,
        extracted_text: str,
        profile_data: ResumeProfileUpsert,
        skills: list[ResumeSkillUpsert],
        embeddings: list[VectorEmbeddingUpsert] | None = None,
    ) -> ResumeProfile:
        """Atomically persist extracted text, structured profile, skills, and embeddings."""
        async with UnitOfWork(self._session) as uow:
            resume: Resume | None = await uow.resumes.get_for_user(resume_id, user_id)
            if resume is None:
                raise NotFoundError("Resume not found.", error_code="resume_not_found")

            resume.extracted_text = extracted_text
            resume.processing_status = ResumeProcessingStatus.READY.value

            profile = await uow.resumes.upsert_profile(
                resume_id,
                education=profile_data.education,
                experience=profile_data.experience,
                projects=profile_data.projects,
                certifications=profile_data.certifications,
                summary=profile_data.summary,
                extracted_entities=profile_data.extracted_entities,
                contact_metadata=profile_data.contact_metadata,
            )

            for item in skills:
                await uow.resume_skills.upsert(
                    resume_id=resume_id,
                    skill_id=item.skill_id,
                    proficiency_estimate=item.proficiency_estimate,
                    evidence=item.evidence,
                    confidence_score=item.confidence_score,
                    extraction_source=item.extraction_source,
                )

            if embeddings:
                for vec in embeddings:
                    await uow.embeddings.upsert(
                        entity_type=EmbeddingEntityType(vec.entity_type),
                        entity_id=vec.entity_id,
                        chunk_index=vec.chunk_index,
                        content_text=vec.content_text,
                        embedding=vec.embedding,
                        model_name=vec.model_name,
                        metadata_json=vec.metadata_json,
                    )

            return profile

    async def start_agent_execution(
        self,
        *,
        user_id: UUID,
        workflow_name: str,
        mode: str,
        session_id: UUID | None = None,
        resume_id: UUID | None = None,
        input_payload: dict | None = None,
    ) -> AgentExecution:
        async with UnitOfWork(self._session) as uow:
            execution = AgentExecution(
                user_id=user_id,
                workflow_name=workflow_name,
                mode=mode,
                session_id=session_id,
                resume_id=resume_id,
                input_payload=input_payload or {},
                status=AgentExecutionStatus.PENDING.value,
            )
            await uow.agent_executions.add(execution)
            await uow.agent_executions.mark_running(execution)
            return execution

    async def record_learning_progress(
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
        async with UnitOfWork(self._session) as uow:
            plan = await uow.learning_plans.get_for_user(learning_plan_id, user_id)
            if plan is None:
                raise NotFoundError("Learning plan not found.", error_code="learning_plan_not_found")
            return await uow.learning_progress.record_progress(
                user_id=user_id,
                learning_plan_id=learning_plan_id,
                milestone_id=milestone_id,
                resource_id=resource_id,
                status=status,
                progress_percent=progress_percent,
                notes=notes,
            )
