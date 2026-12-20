"""Asynchronous Celery task definitions for resume processing and AI pipelines."""

from __future__ import annotations

from app.core.logging import get_logger
from app.workers.celery_app import celery_app

logger = get_logger(__name__)


@celery_app.task(bind=True, name="resume.ingest_and_parse")
def ingest_and_parse_resume(self, job_id: str, resume_version_id: str) -> dict[str, str]:
    """Extract text, normalize, segment sections, and run NER/skills (wired in Phase 2)."""
    logger.info("task_not_implemented", task=self.name, job_id=job_id, version_id=resume_version_id)
    raise NotImplementedError("Resume ingestion task implementation is scheduled for Phase 2.")


@celery_app.task(bind=True, name="resume.evaluate")
def evaluate_resume(self, job_id: str, resume_version_id: str) -> dict[str, str]:
    """Generate structured diagnostics and context-aware suggestions (wired in Phase 3)."""
    logger.info("task_not_implemented", task=self.name, job_id=job_id, version_id=resume_version_id)
    raise NotImplementedError("Resume evaluation task implementation is scheduled for Phase 3.")


@celery_app.task(bind=True, name="embeddings.index_resume_version")
def index_resume_version_embedding(self, job_id: str, resume_version_id: str) -> dict[str, str]:
    """Compute Sentence Transformer embedding and store in pgvector (wired in Phase 3)."""
    logger.info("task_not_implemented", task=self.name, job_id=job_id, version_id=resume_version_id)
    raise NotImplementedError("Embedding indexing task implementation is scheduled for Phase 3.")


@celery_app.task(bind=True, name="learning_plan.generate")
def generate_learning_plan(self, job_id: str, plan_request_json: str) -> dict[str, str]:
    """Execute LangGraph roadmap generation & quality validation (wired in Phase 4)."""
    logger.info("task_not_implemented", task=self.name, job_id=job_id)
    raise NotImplementedError("Learning plan generation task implementation is scheduled for Phase 4.")
