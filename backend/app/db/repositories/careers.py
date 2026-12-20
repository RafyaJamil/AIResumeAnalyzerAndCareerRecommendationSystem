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
