"""Schemas for vector similarity search results."""

from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, Field


class VectorSearchResult(BaseModel):
    entity_id: UUID
    label: str
    similarity_score: float = Field(ge=-1.0, le=1.0)
