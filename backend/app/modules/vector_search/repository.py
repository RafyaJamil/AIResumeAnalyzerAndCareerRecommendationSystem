"""pgvector cosine similarity search repository."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.career import CareerPath
from app.db.models.skill import Skill
from app.modules.vector_search.schemas import VectorSearchResult


class PgVectorSearchRepository:
    """Executes HNSW-backed cosine similarity queries against PostgreSQL pgvector."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def find_similar_career_paths(
        self,
        query_embedding: list[float],
        *,
        limit: int = 10,
    ) -> list[VectorSearchResult]:
        distance = CareerPath.embedding.cosine_distance(query_embedding).label("distance")
        stmt = (
            select(CareerPath.id, CareerPath.title, distance)
            .where(CareerPath.embedding.is_not(None))
            .order_by(distance)
            .limit(limit)
        )
        rows = (await self._session.execute(stmt)).all()
        return [
            VectorSearchResult(
                entity_id=row.id,
                label=row.title,
                similarity_score=max(-1.0, min(1.0, 1.0 - float(row.distance))),
            )
            for row in rows
        ]

    async def find_similar_skills(
        self,
        query_embedding: list[float],
        *,
        limit: int = 10,
    ) -> list[VectorSearchResult]:
        distance = Skill.embedding.cosine_distance(query_embedding).label("distance")
        stmt = (
            select(Skill.id, Skill.name, distance)
            .where(Skill.embedding.is_not(None))
            .order_by(distance)
            .limit(limit)
        )
        rows = (await self._session.execute(stmt)).all()
        return [
            VectorSearchResult(
                entity_id=row.id,
                label=row.name,
                similarity_score=max(-1.0, min(1.0, 1.0 - float(row.distance))),
            )
            for row in rows
        ]
