"""Database repository for career paths and recommendations."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.career import CareerPath, CareerRecommendation


class CareerRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_career_paths(self, *, limit: int = 50, offset: int = 0) -> list[CareerPath]:
        stmt = (
            select(CareerPath)
            .order_by(CareerPath.domain.asc(), CareerPath.title.asc())
            .limit(limit)
            .offset(offset)
        )
        return list((await self._session.execute(stmt)).scalars().all())

    async def list_recommendations_for_version(
        self,
        *,
        user_id: UUID,
        resume_version_id: UUID,
    ) -> list[CareerRecommendation]:
        stmt = (
            select(CareerRecommendation)
            .where(
                CareerRecommendation.user_id == user_id,
                CareerRecommendation.resume_version_id == resume_version_id,
            )
            .order_by(CareerRecommendation.overall_match_score.desc())
        )
        return list((await self._session.execute(stmt)).scalars().all())
