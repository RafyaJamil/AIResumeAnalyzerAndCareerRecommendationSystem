"""Skill gap application service backed by SkillGapRepository."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError, PipelineNotImplementedError
from app.db.models.learning import SkillGapAnalysis
from app.db.repositories.learning import SkillGapRepository
from app.modules.skill_gap.calculator import SkillGapCalculator


class SkillGapService:
    def __init__(self, session: AsyncSession) -> None:
        self._repo = SkillGapRepository(session)
        self._calculator = SkillGapCalculator()

    async def get_report(self, *, report_id: UUID, user_id: UUID) -> SkillGapAnalysis:
        report = await self._repo.get_for_user(report_id, user_id)
        if report is None:
            raise NotFoundError("Skill gap analysis not found.", error_code="skill_gap_not_found")
        return report

    async def analyze(
        self,
        *,
        user_id: UUID,
        resume_id: UUID,
        career_role_id: UUID,
    ) -> SkillGapAnalysis:
        raise PipelineNotImplementedError(
            "Database-backed skill gap analysis activates once resume skills and career roles are populated."
        )
