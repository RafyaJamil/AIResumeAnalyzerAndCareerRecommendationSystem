"""Normalized pgvector embeddings store for semantic retrieval across entities."""

from __future__ import annotations

from uuid import UUID

from pgvector.sqlalchemy import Vector
from sqlalchemy import CheckConstraint, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

from app.db.base import DEFAULT_EMBEDDING_DIM, Base, TimestampMixin, UUIDPrimaryKeyMixin
from sqlalchemy.orm import Mapped, mapped_column


class VectorEmbedding(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Stores dense chunk/entity embeddings with HNSW cosine indexing in PostgreSQL."""

    __tablename__ = "embeddings"
    __table_args__ = (
        UniqueConstraint(
            "entity_type",
            "entity_id",
            "chunk_index",
            "model_name",
            name="uq_embedding_entity_chunk_model",
        ),
        CheckConstraint("chunk_index >= 0", name="ck_embedding_chunk_non_negative"),
        Index("ix_embeddings_entity_lookup", "entity_type", "entity_id"),
        Index(
            "ix_embeddings_vector_hnsw",
            "embedding",
            postgresql_using="hnsw",
            postgresql_with={"m": 16, "ef_construction": 64},
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
    )

    entity_type: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    entity_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), index=True, nullable=False)
    chunk_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    content_text: Mapped[str] = mapped_column(Text, nullable=False)
    embedding: Mapped[list[float]] = mapped_column(Vector(DEFAULT_EMBEDDING_DIM), nullable=False)
    model_name: Mapped[str] = mapped_column(String(160), index=True, nullable=False)
    metadata_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
