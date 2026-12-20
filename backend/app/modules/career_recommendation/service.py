"""Career recommendation service combining pgvector similarity and skill overlap."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import PipelineNotImplementedError
from app.db.models.career import CareerRecommendation, CareerRole
from app.modules.career_recommendation.repository import CareerRepository
from app.modules.vector_search.repository import PgVectorSearchRepository


class CareerRecommendationService:
    def __init__(self, session: AsyncSession) -> None:
        self._repo = CareerRepository(session)
        self._vector_repo = PgVectorSearchRepository(session)

    async def list_career_roles(self, *, limit: int = 50, offset: int = 0) -> list[CareerRole]:
        return await self._repo.list_career_roles(limit=limit, offset=offset)

    async def get_recommendations(
        self,
        *,
        user_id: UUID,
        resume_id: UUID,
    ) -> list[CareerRecommendation]:
        return await self._repo.list_recommendations_for_user(
            user_id=user_id,
            resume_id=resume_id,
        )

    async def generate_recommendations(
        self,
        *,
        user_id: UUID,
        resume_id: UUID,
        top_k: int = 5,
    ) -> list[CareerRecommendation]:
        raise PipelineNotImplementedError(
            "Hybrid pgvector + skill-overlap career recommendation is scheduled for Phase 3."
        )
