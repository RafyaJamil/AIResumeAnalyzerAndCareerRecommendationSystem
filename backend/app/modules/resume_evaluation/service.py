"""Resume evaluation service contract (no hardcoded fake AI scores)."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import PipelineNotImplementedError
from app.db.models.resume import ResumeAnalysis
from app.modules.llm.interfaces import LLMClient
from app.modules.resume_evaluation.schemas import ResumeEvaluationResponse


class ResumeEvaluationService:
    def __init__(self, session: AsyncSession, llm_client: LLMClient) -> None:
        self._session = session
        self._llm_client = llm_client

    async def get_latest_evaluation(self, resume_version_id: UUID) -> ResumeAnalysis | None:
        stmt = (
            select(ResumeAnalysis)
            .where(ResumeAnalysis.resume_version_id == resume_version_id)
            .order_by(ResumeAnalysis.created_at.desc())
            .limit(1)
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def evaluate(
        self,
        *,
        resume_version_id: UUID,
        cleaned_text: str,
        target_role_hint: str | None = None,
    ) -> ResumeEvaluationResponse:
        raise PipelineNotImplementedError(
            "LLM-assisted resume evaluation pipeline is scheduled for Phase 3."
        )
