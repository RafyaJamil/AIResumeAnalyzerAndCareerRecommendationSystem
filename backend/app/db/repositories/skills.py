"""Repositories for canonical skills and resume-skill associations."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.db.models.skill import ResumeSkill, Skill
from app.db.repositories.base import BaseRepository


class SkillRepository(BaseRepository[Skill]):
    model = Skill

    async def get_by_slug(self, slug: str) -> Skill | None:
        stmt = select(Skill).where(Skill.slug == slug.lower())
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def get_by_name(self, skill_name: str) -> Skill | None:
        stmt = select(Skill).where(Skill.skill_name == skill_name)
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def list_by_category(self, category: str) -> list[Skill]:
        stmt = select(Skill).where(Skill.category == category).order_by(Skill.skill_name.asc())
        return list((await self._session.execute(stmt)).scalars().all())


class ResumeSkillRepository(BaseRepository[ResumeSkill]):
    model = ResumeSkill

    async def list_for_resume(self, resume_id: UUID) -> list[ResumeSkill]:
        stmt = (
            select(ResumeSkill)
            .where(ResumeSkill.resume_id == resume_id)
            .options(selectinload(ResumeSkill.skill))
        )
        return list((await self._session.execute(stmt)).scalars().all())

    async def upsert(
        self,
        *,
        resume_id: UUID,
        skill_id: UUID,
        proficiency_estimate: float | None,
        evidence: str | None,
        confidence_score: float,
        extraction_source: str = "hybrid",
    ) -> ResumeSkill:
        stmt = select(ResumeSkill).where(
            ResumeSkill.resume_id == resume_id,
            ResumeSkill.skill_id == skill_id,
        )
        record = (await self._session.execute(stmt)).scalar_one_or_none()
        if record is None:
            record = ResumeSkill(
                resume_id=resume_id,
                skill_id=skill_id,
                confidence_score=confidence_score,
            )
            self._session.add(record)
        record.proficiency_estimate = proficiency_estimate
        record.evidence = evidence
        record.confidence_score = confidence_score
        record.extraction_source = extraction_source
        await self._session.flush()
        return record
