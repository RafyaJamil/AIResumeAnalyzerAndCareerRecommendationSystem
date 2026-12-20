"""Resume evaluation service backed by the normalized ResumeRepository."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import PipelineNotImplementedError
from app.db.models.resume import ResumeAnalysis
from app.db.repositories.resumes import ResumeRepository
from app.modules.llm.interfaces import LLMClient
from app.modules.resume_evaluation.schemas import ResumeEvaluationResponse


class ResumeEvaluationService:
    def __init__(self, session: AsyncSession, llm_client: LLMClient) -> None:
        self._repo = ResumeRepository(session)
        self._llm_client = llm_client

    async def get_latest_evaluation(self, resume_id: UUID) -> ResumeAnalysis | None:
        return await self._repo.get_latest_analysis(resume_id)

    async def evaluate(
        self,
        *,
        resume_id: UUID,
        cleaned_text: str,
        target_role_hint: str | None = None,
    ) -> ResumeEvaluationResponse:
        raise PipelineNotImplementedError(
            "LLM-assisted resume evaluation pipeline is scheduled for Phase 3."
        )
