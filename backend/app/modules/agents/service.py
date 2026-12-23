"""Conversational AI Career Assistant service powered by the LangGraph Coordinator."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import AgentExecutionStatus, MessageRole
from app.core.exceptions import NotFoundError
from app.db.models.agent import AgentExecution
from app.db.models.conversation import ConversationMessage
from app.db.unit_of_work import UnitOfWork
from app.modules.agents.checkpointer import get_checkpoint_manager
from app.modules.agents.coordinator import (
    CoordinatorResponsePayload,
    build_career_coordinator_graph,
)
from app.modules.agents.tools import CareerToolbelt
from app.modules.llm.interfaces import LLMClient
from app.modules.vector_search.interfaces import EmbeddingProvider
from app.modules.vector_search.reranker import Reranker


class CareerAssistantService:
    """Manages persistent sessions, checkpoints, execution logs, and Coordinator runs."""

    def __init__(
        self,
        session: AsyncSession,
        *,
        llm_client: LLMClient | None = None,
        embedding_provider: EmbeddingProvider | None = None,
        reranker: Reranker | None = None,
    ) -> None:
        self._session = session
        self._llm_client = llm_client
        self._embedding_provider = embedding_provider
        self._reranker = reranker
        self._checkpoints = get_checkpoint_manager()

    async def send_message(
        self,
        *,
        session_id: UUID,
        user_id: UUID,
        content: str,
        user_approved: bool = False,
    ) -> ConversationMessage:
        async with UnitOfWork(self._session) as uow:
            conv = await uow.conversations.get_for_user(session_id, user_id)
            if conv is None:
                raise NotFoundError(
                    "Conversation session not found.",
                    error_code="session_not_found",
                )

            await uow.conversations.add_message(
                session_id=session_id,
                role=MessageRole.USER,
                content=content,
            )
            history_rows = await uow.conversations.list_messages(session_id)
            history = [
                {"role": m.role, "content": m.content}
                for m in history_rows[-10:]
            ]

            execution = AgentExecution(
                user_id=user_id,
                session_id=session_id,
                resume_id=conv.resume_id,
                workflow_name="career_intelligence_coordinator",
                mode="conversational",
                status=AgentExecutionStatus.RUNNING.value,
                input_payload={
                    "session_id": str(session_id),
                    "user_message": content,
                    "user_approved": user_approved,
                },
                started_at=datetime.now(UTC),
            )
            await uow.agent_executions.add(execution)

        toolbelt = CareerToolbelt(
            self._session,
            llm_client=self._llm_client,
            embedding_provider=self._embedding_provider,
            reranker=self._reranker,
        )
        graph = build_career_coordinator_graph(
            toolbelt=toolbelt,
            llm_client=self._llm_client,
            checkpointer=self._checkpoints.saver,
        )

        try:
            final_state = await graph.ainvoke(
                {
                    "user_id": user_id,
                    "session_id": session_id,
                    "resume_id": conv.resume_id,
                    "user_message": content,
                    "user_approved": user_approved,
                    "conversation_history": history,
                },
                config=self._checkpoints.thread_config(str(session_id)),
            )
            payload = CoordinatorResponsePayload.model_validate(final_state["structured_payload"])
        except Exception as exc:
            async with UnitOfWork(self._session) as uow:
                exec_row = await uow.agent_executions.get_by_id(execution.id)
                if exec_row is not None:
                    await uow.agent_executions.mark_finished(
                        exec_row,
                        status=AgentExecutionStatus.FAILED,
                        error_message=str(exc),
                    )
            raise

        async with UnitOfWork(self._session) as uow:
            assistant_msg = await uow.conversations.add_message(
                session_id=session_id,
                role=MessageRole.ASSISTANT,
                content=payload.answer,
                metadata_json={
                    "agents_invoked": payload.agents_invoked,
                    "tools_used": payload.tools_used,
                    "requires_approval": payload.requires_approval,
                    "pending_action": payload.pending_action,
                    "evidence_citations": payload.evidence_citations,
                    "structured_data": payload.structured_data,
                    "agent_execution_id": str(execution.id),
                },
            )
            exec_row = await uow.agent_executions.get_by_id(execution.id)
            if exec_row is not None:
                await uow.agent_executions.mark_finished(
                    exec_row,
                    status=AgentExecutionStatus.SUCCEEDED,
                    output_payload=payload.model_dump(mode="json"),
                )
            return assistant_msg
