"""Asynchronous Celery task definitions for resume processing and AI pipelines."""

from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime
from uuid import UUID

from app.core.config import get_settings
from app.core.constants import JobStatus
from app.core.logging import get_logger
from app.db.session import get_session_factory, init_db_engine
from app.db.unit_of_work import UnitOfWork
from app.modules.learning_plan.service import LearningPlanService
from app.modules.llm.client import OpenAICompatibleLLMClient
from app.modules.resume_evaluation.service import ResumeEvaluationService
from app.modules.resume_processing.service import ResumeProcessingService
from app.modules.resume_processing.storage import LocalFileStorage
from app.workers.celery_app import celery_app

logger = get_logger(__name__)


async def _run_resume_ingestion(job_id: str, resume_id: str, user_id: str) -> dict[str, object]:
    settings = get_settings()
    init_db_engine(settings)
    session_factory = get_session_factory()

    async with session_factory() as session:
        async with UnitOfWork(session) as uow:
            job = await uow.background_jobs.get_by_id(UUID(job_id))
            if job is not None:
                job.status = JobStatus.RUNNING.value
                job.started_at = datetime.now(UTC)

        try:
            service = ResumeProcessingService(
                session=session,
                storage=LocalFileStorage(settings.upload_dir),
                settings=settings,
            )
            profile = await service.process_resume(
                resume_id=UUID(resume_id),
                user_id=UUID(user_id),
            )
            summary = {
                "resume_id": resume_id,
                "skills_extracted": len(profile.skills),
                "embeddings_stored": profile.embeddings_stored,
            }
            async with UnitOfWork(session) as uow:
                job = await uow.background_jobs.get_by_id(UUID(job_id))
                if job is not None:
                    job.status = JobStatus.SUCCEEDED.value
                    job.result_summary = summary
                    job.completed_at = datetime.now(UTC)
            return summary
        except Exception as exc:
            async with UnitOfWork(session) as uow:
                job = await uow.background_jobs.get_by_id(UUID(job_id))
                if job is not None:
                    job.status = JobStatus.FAILED.value
                    job.error_message = str(exc)
                    job.completed_at = datetime.now(UTC)
            raise


@celery_app.task(bind=True, name="resume.ingest_and_parse")
def ingest_and_parse_resume(self, job_id: str, resume_id: str, user_id: str) -> dict[str, object]:
    """Extract text, normalize, segment sections, run NER/skills, and index embeddings."""
    logger.info("resume_ingestion_started", task=self.name, job_id=job_id, resume_id=resume_id)
    return asyncio.run(_run_resume_ingestion(job_id, resume_id, user_id))


async def _run_resume_evaluation(job_id: str, resume_id: str, user_id: str) -> dict[str, object]:
    settings = get_settings()
    init_db_engine(settings)
    session_factory = get_session_factory()

    async with session_factory() as session:
        async with UnitOfWork(session) as uow:
            job = await uow.background_jobs.get_by_id(UUID(job_id))
            if job is not None:
                job.status = JobStatus.RUNNING.value
                job.started_at = datetime.now(UTC)

        try:
            service = ResumeEvaluationService(
                session=session,
                llm_client=OpenAICompatibleLLMClient(settings) if settings.llm_configured else None,
            )
            analysis = await service.run_audit(
                resume_id=UUID(resume_id),
                user_id=UUID(user_id),
            )
            summary = {
                "analysis_id": str(analysis.id),
                "overall_score": analysis.overall_score,
                "issues_found": len(analysis.audit_suggestions),
            }
            async with UnitOfWork(session) as uow:
                job = await uow.background_jobs.get_by_id(UUID(job_id))
                if job is not None:
                    job.status = JobStatus.SUCCEEDED.value
                    job.result_summary = summary
                    job.completed_at = datetime.now(UTC)
            return summary
        except Exception as exc:
            async with UnitOfWork(session) as uow:
                job = await uow.background_jobs.get_by_id(UUID(job_id))
                if job is not None:
                    job.status = JobStatus.FAILED.value
                    job.error_message = str(exc)
                    job.completed_at = datetime.now(UTC)
            raise


@celery_app.task(bind=True, name="resume.evaluate")
def evaluate_resume(self, job_id: str, resume_id: str, user_id: str) -> dict[str, object]:
    """Run the LangGraph Resume Audit Agent asynchronously."""
    logger.info("resume_audit_started", task=self.name, job_id=job_id, resume_id=resume_id)
    return asyncio.run(_run_resume_evaluation(job_id, resume_id, user_id))


@celery_app.task(bind=True, name="embeddings.index_resume_version")
def index_resume_version_embedding(self, job_id: str, resume_version_id: str) -> dict[str, str]:
    """Compute Sentence Transformer embedding and store in pgvector (wired in Phase 3)."""
    logger.info("task_not_implemented", task=self.name, job_id=job_id, version_id=resume_version_id)
    raise NotImplementedError("Embedding indexing task implementation is scheduled for Phase 3.")


async def _run_learning_plan_generation(job_id: str, plan_request_json: str) -> dict[str, object]:
    settings = get_settings()
    init_db_engine(settings)
    session_factory = get_session_factory()
    req = json.loads(plan_request_json)

    async with session_factory() as session:
        async with UnitOfWork(session) as uow:
            job = await uow.background_jobs.get_by_id(UUID(job_id))
            if job is not None:
                job.status = JobStatus.RUNNING.value
                job.started_at = datetime.now(UTC)
        try:
            service = LearningPlanService(
                session=session,
                llm_client=OpenAICompatibleLLMClient(settings) if settings.llm_configured else None,
            )
            plan = await service.generate(
                user_id=UUID(req["user_id"]),
                career_role_id=UUID(req["career_role_id"]),
                resume_id=UUID(req["resume_id"]) if req.get("resume_id") else None,
                skill_gap_analysis_id=(
                    UUID(req["skill_gap_analysis_id"]) if req.get("skill_gap_analysis_id") else None
                ),
                hours_per_week=int(req.get("hours_per_week", 10)),
            )
            summary = {"plan_id": str(plan.id), "total_weeks": plan.estimated_total_weeks}
            async with UnitOfWork(session) as uow:
                job = await uow.background_jobs.get_by_id(UUID(job_id))
                if job is not None:
                    job.status = JobStatus.SUCCEEDED.value
                    job.result_summary = summary
                    job.completed_at = datetime.now(UTC)
            return summary
        except Exception as exc:
            async with UnitOfWork(session) as uow:
                job = await uow.background_jobs.get_by_id(UUID(job_id))
                if job is not None:
                    job.status = JobStatus.FAILED.value
                    job.error_message = str(exc)
                    job.completed_at = datetime.now(UTC)
            raise


@celery_app.task(bind=True, name="learning_plan.generate")
def generate_learning_plan(self, job_id: str, plan_request_json: str) -> dict[str, object]:
    """Execute LangGraph roadmap generation & quality validation asynchronously."""
    logger.info("learning_plan_generation_started", task=self.name, job_id=job_id)
    return asyncio.run(_run_learning_plan_generation(job_id, plan_request_json))
