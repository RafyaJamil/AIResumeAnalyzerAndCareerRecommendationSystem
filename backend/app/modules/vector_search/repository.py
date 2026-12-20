"""pgvector cosine similarity search repository backed by the unified embeddings table."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import EmbeddingEntityType
from app.db.repositories.records import EmbeddingRepository
from app.modules.vector_search.schemas import VectorSearchResult


class PgVectorSearchRepository:
    """Executes HNSW-backed cosine similarity queries against the embeddings table."""

    def __init__(self, session: AsyncSession) -> None:
        self._repo = EmbeddingRepository(session)

    async def find_similar_career_roles(
        self,
        query_embedding: list[float],
        *,
        limit: int = 10,
    ) -> list[VectorSearchResult]:
        matches = await self._repo.search_similar(
            query_embedding,
            entity_type=EmbeddingEntityType.CAREER_ROLE,
            limit=limit,
        )
        return [
            VectorSearchResult(
                entity_id=match.entity_id,
                label=str(match.metadata_json.get("title", match.content_text[:80])),
                similarity_score=match.similarity_score,
            )
            for match in matches
        ]

    async def find_similar_skills(
        self,
        query_embedding: list[float],
        *,
        limit: int = 10,
    ) -> list[VectorSearchResult]:
        matches = await self._repo.search_similar(
            query_embedding,
            entity_type=EmbeddingEntityType.SKILL,
            limit=limit,
        )
        return [
            VectorSearchResult(
                entity_id=match.entity_id,
                label=str(match.metadata_json.get("skill_name", match.content_text[:80])),
                similarity_score=match.similarity_score,
            )
            for match in matches
        ]
