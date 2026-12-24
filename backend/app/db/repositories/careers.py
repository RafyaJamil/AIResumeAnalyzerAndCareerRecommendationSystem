"""Repositories for career roles, role skills, and career recommendations."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.db.models.career import CareerRecommendation, CareerRole, CareerSkill
from app.db.repositories.base import BaseRepository


class CareerRoleRepository(BaseRepository[CareerRole]):
    model = CareerRole

    async def list_catalog(self, *, limit: int = 50, offset: int = 0) -> list[CareerRole]:
        stmt = (
            select(CareerRole)
            .order_by(CareerRole.career_category.asc(), CareerRole.title.asc())
            .limit(limit)
            .offset(offset)
        )
        return list((await self._session.execute(stmt)).scalars().all())

    async def list_catalog_with_skills(self, *, limit: int = 100) -> list[CareerRole]:
        """Eager-load role_skills and Skill in a single query batch to eliminate N+1 reads."""
        stmt = (
            select(CareerRole)
            .options(selectinload(CareerRole.role_skills).selectinload(CareerSkill.skill))
            .order_by(CareerRole.career_category.asc(), CareerRole.title.asc())
            .limit(limit)
        )
        return list((await self._session.execute(stmt)).scalars().all())

    async def get_by_slug(self, slug: str) -> CareerRole | None:
        stmt = (
            select(CareerRole)
            .where(CareerRole.slug == slug.lower())
            .options(selectinload(CareerRole.role_skills).selectinload(CareerSkill.skill))
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def get_with_skills(self, career_role_id: UUID) -> CareerRole | None:
        stmt = (
            select(CareerRole)
            .where(CareerRole.id == career_role_id)
            .options(selectinload(CareerRole.role_skills).selectinload(CareerSkill.skill))
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()


class CareerRecommendationRepository(BaseRepository[CareerRecommendation]):
    model = CareerRecommendation

    async def list_for_user(
        self,
        *,
        user_id: UUID,
        resume_id: UUID | None = None,
    ) -> list[CareerRecommendation]:
        stmt = select(CareerRecommendation).where(CareerRecommendation.user_id == user_id)
        if resume_id is not None:
            stmt = stmt.where(CareerRecommendation.resume_id == resume_id)
        stmt = stmt.order_by(CareerRecommendation.match_score.desc())
        return list((await self._session.execute(stmt)).scalars().all())

    async def upsert_recommendation(
        self,
        *,
        user_id: UUID,
        resume_id: UUID,
        career_role_id: UUID,
        match_score: float,
        semantic_similarity_score: float | None,
        skill_overlap_score: float | None,
        explanation: str,
        score_breakdown: dict,
    ) -> CareerRecommendation:
        stmt = select(CareerRecommendation).where(
            CareerRecommendation.user_id == user_id,
            CareerRecommendation.resume_id == resume_id,
            CareerRecommendation.career_role_id == career_role_id,
        )
        record = (await self._session.execute(stmt)).scalar_one_or_none()
        if record is None:
            record = CareerRecommendation(
                user_id=user_id,
                resume_id=resume_id,
                career_role_id=career_role_id,
                match_score=match_score,
            )
            self._session.add(record)
        record.match_score = match_score
        record.semantic_similarity_score = semantic_similarity_score
        record.skill_overlap_score = skill_overlap_score
        record.explanation = explanation
        record.score_breakdown = score_breakdown
        await self._session.flush()
        return record
