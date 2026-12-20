"""Repositories for conversation sessions, chat messages, agent runs, embeddings, and jobs."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select

from app.core.constants import AgentExecutionStatus, EmbeddingEntityType, MessageRole
from app.db.models.agent import AgentExecution
from app.db.models.conversation import ConversationMessage, ConversationSession
from app.db.models.embedding import VectorEmbedding
from app.db.models.job import BackgroundJob
from app.db.repositories.base import BaseRepository
from app.db.schemas import VectorEmbeddingMatch


class ConversationRepository(BaseRepository[ConversationSession]):
    model = ConversationSession

    async def list_for_user(self, user_id: UUID) -> list[ConversationSession]:
        stmt = (
            select(ConversationSession)
            .where(ConversationSession.user_id == user_id)
            .order_by(ConversationSession.updated_at.desc())
        )
        return list((await self._session.execute(stmt)).scalars().all())

    async def get_for_user(self, session_id: UUID, user_id: UUID) -> ConversationSession | None:
        stmt = select(ConversationSession).where(
            ConversationSession.id == session_id,
            ConversationSession.user_id == user_id,
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def list_messages(self, session_id: UUID) -> list[ConversationMessage]:
        stmt = (
            select(ConversationMessage)
            .where(ConversationMessage.session_id == session_id)
            .order_by(ConversationMessage.created_at.asc())
        )
        return list((await self._session.execute(stmt)).scalars().all())

    async def add_message(
        self,
        *,
        session_id: UUID,
        role: MessageRole,
        content: str,
        metadata_json: dict | None = None,
    ) -> ConversationMessage:
        msg = ConversationMessage(
            session_id=session_id,
            role=role.value,
            content=content,
            metadata_json=metadata_json or {},
        )
        self._session.add(msg)
        await self._session.flush()
        return msg


class AgentExecutionRepository(BaseRepository[AgentExecution]):
    model = AgentExecution

    async def mark_running(self, execution: AgentExecution, *, current_node: str | None = None) -> None:
        execution.status = AgentExecutionStatus.RUNNING.value
        execution.current_node = current_node
        execution.started_at = execution.started_at or datetime.now(UTC)
        await self._session.flush()

    async def mark_finished(
        self,
        execution: AgentExecution,
        *,
        status: AgentExecutionStatus,
        output_payload: dict | None = None,
        token_usage: dict | None = None,
        error_message: str | None = None,
    ) -> None:
        now = datetime.now(UTC)
        execution.status = status.value
        execution.output_payload = output_payload
        if token_usage is not None:
            execution.token_usage = token_usage
        execution.error_message = error_message
        execution.completed_at = now
        if execution.started_at is not None:
            execution.duration_ms = max(0, int((now - execution.started_at).total_seconds() * 1000))
        await self._session.flush()


class EmbeddingRepository(BaseRepository[VectorEmbedding]):
    """pgvector-backed repository for storing and retrieving chunked dense embeddings."""

    model = VectorEmbedding

    async def upsert(
        self,
        *,
        entity_type: EmbeddingEntityType,
        entity_id: UUID,
        chunk_index: int,
        content_text: str,
        embedding: list[float],
        model_name: str,
        metadata_json: dict | None = None,
    ) -> VectorEmbedding:
        stmt = select(VectorEmbedding).where(
            VectorEmbedding.entity_type == entity_type.value,
            VectorEmbedding.entity_id == entity_id,
            VectorEmbedding.chunk_index == chunk_index,
            VectorEmbedding.model_name == model_name,
        )
        record = (await self._session.execute(stmt)).scalar_one_or_none()
        if record is None:
            record = VectorEmbedding(
                entity_type=entity_type.value,
                entity_id=entity_id,
                chunk_index=chunk_index,
                model_name=model_name,
                content_text=content_text,
                embedding=embedding,
                metadata_json=metadata_json or {},
            )
            self._session.add(record)
        else:
            record.content_text = content_text
            record.embedding = embedding
            record.metadata_json = metadata_json or {}
        await self._session.flush()
        return record

    async def search_similar(
        self,
        query_embedding: list[float],
        *,
        entity_type: EmbeddingEntityType | None = None,
        model_name: str | None = None,
        limit: int = 10,
    ) -> list[VectorEmbeddingMatch]:
        distance = VectorEmbedding.embedding.cosine_distance(query_embedding).label("distance")
        stmt = select(VectorEmbedding, distance)
        if entity_type is not None:
            stmt = stmt.where(VectorEmbedding.entity_type == entity_type.value)
        if model_name is not None:
            stmt = stmt.where(VectorEmbedding.model_name == model_name)
        stmt = stmt.order_by(distance).limit(limit)
        rows = (await self._session.execute(stmt)).all()
        return [
            VectorEmbeddingMatch(
                id=record.id,
                entity_type=EmbeddingEntityType(record.entity_type),
                entity_id=record.entity_id,
                chunk_index=record.chunk_index,
                content_text=record.content_text,
                similarity_score=max(-1.0, min(1.0, 1.0 - float(dist))),
                model_name=record.model_name,
                metadata_json=record.metadata_json,
            )
            for record, dist in rows
        ]


class BackgroundJobRepository(BaseRepository[BackgroundJob]):
    model = BackgroundJob

    async def get_for_user(self, job_id: UUID, user_id: UUID) -> BackgroundJob | None:
        stmt = select(BackgroundJob).where(
            BackgroundJob.id == job_id,
            BackgroundJob.user_id == user_id,
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()
