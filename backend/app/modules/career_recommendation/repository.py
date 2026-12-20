"""Module repository adapter delegating to db career repositories."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.career import CareerRecommendation, CareerRole
from app.db.repositories.careers import (
    CareerRecommendationRepository,
    CareerRoleRepository,
)


class CareerRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._roles = CareerRoleRepository(session)
        self._recs = CareerRecommendationRepository(session)

    async def list_career_roles(self, *, limit: int = 50, offset: int = 0) -> list[CareerRole]:
        return await self._roles.list_catalog(limit=limit, offset=offset)

    async def list_recommendations_for_user(
        self,
        *,
        user_id: UUID,
        resume_id: UUID | None = None,
    ) -> list[CareerRecommendation]:
        return await self._recs.list_for_user(user_id=user_id, resume_id=resume_id)
