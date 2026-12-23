"""pgvector cosine similarity search repository with optional cross-encoder reranking."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import EmbeddingEntityType
from app.db.repositories.records import EmbeddingRepository
from app.modules.vector_search.reranker import Reranker
from app.modules.vector_search.schemas import VectorSearchResult


class PgVectorSearchRepository:
    """Executes HNSW-backed cosine similarity queries against the embeddings table."""

    def __init__(
        self,
        session: AsyncSession,
        *,
        reranker: Reranker | None = None,
    ) -> None:
        self._repo = EmbeddingRepository(session)
        self._reranker = reranker

    async def find_similar_career_roles(
        self,
        query_embedding: list[float],
        *,
        limit: int = 10,
        query_text: str | None = None,
    ) -> list[VectorSearchResult]:
        fetch_limit = limit * 3 if (query_text and self._reranker is not None) else limit
        matches = await self._repo.search_similar(
            query_embedding,
            entity_type=EmbeddingEntityType.CAREER_ROLE,
            limit=fetch_limit,
        )
        if query_text and self._reranker is not None and matches:
            pairs = [(query_text, m.content_text) for m in matches]
            scores = self._reranker.score_pairs(pairs)
            reranked = sorted(
                zip(matches, scores, strict=False),
                key=lambda item: item[1],
                reverse=True,
            )[:limit]
            return [
                VectorSearchResult(
                    entity_id=m.entity_id,
                    label=str(m.metadata_json.get("title", m.content_text[:80])),
                    similarity_score=max(-1.0, min(1.0, float(score))),
                )
                for m, score in reranked
            ]

        return [
            VectorSearchResult(
                entity_id=match.entity_id,
                label=str(match.metadata_json.get("title", match.content_text[:80])),
                similarity_score=match.similarity_score,
            )
            for match in matches[:limit]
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
