"""Skill gap application service orchestrating repository reads and deterministic scoring."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError, PipelineNotImplementedError
from app.db.models.learning import SkillGapReport
from app.modules.skill_gap.calculator import SkillGapCalculator


class SkillGapService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._calculator = SkillGapCalculator()

    async def get_report(self, *, report_id: UUID, user_id: UUID) -> SkillGapReport:
        stmt = select(SkillGapReport).where(
            SkillGapReport.id == report_id,
            SkillGapReport.user_id == user_id,
        )
        report = (await self._session.execute(stmt)).scalar_one_or_none()
        if report is None:
            raise NotFoundError("Skill gap report not found.", error_code="skill_gap_not_found")
        return report

    async def analyze(
        self,
        *,
        user_id: UUID,
        resume_version_id: UUID,
        career_path_id: UUID,
    ) -> SkillGapReport:
        raise PipelineNotImplementedError(
            "Database-backed skill gap report generation activates once resume skills and career paths are populated."
        )
