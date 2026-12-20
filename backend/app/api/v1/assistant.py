"""Conversational AI career assistant session and messaging endpoints."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.exceptions import NotFoundError, PipelineNotImplementedError
from app.db.models.conversation import ConversationSession
from app.db.models.user import User
from app.db.repositories.records import ConversationRepository
from app.db.session import get_db_session
from app.modules.agents.schemas import (
    ConversationMessageResponse,
    ConversationSessionResponse,
    CreateSessionRequest,
    SendMessageRequest,
)

router = APIRouter(prefix="/assistant", tags=["AI Career Assistant"])


@router.post("/sessions", response_model=ConversationSessionResponse, status_code=status.HTTP_201_CREATED)
async def create_session(
    payload: CreateSessionRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> ConversationSessionResponse:
    repo = ConversationRepository(session)
    record = await repo.add(
        ConversationSession(
            user_id=current_user.id,
            title=payload.title,
            resume_id=payload.resume_id,
            career_role_id=payload.career_role_id,
        )
    )
    await session.commit()
    await session.refresh(record)
    return ConversationSessionResponse.model_validate(record)


@router.get("/sessions", response_model=list[ConversationSessionResponse])
async def list_sessions(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> list[ConversationSessionResponse]:
    rows = await ConversationRepository(session).list_for_user(current_user.id)
    return [ConversationSessionResponse.model_validate(row) for row in rows]


@router.get("/sessions/{session_id}/messages", response_model=list[ConversationMessageResponse])
async def list_messages(
    session_id: UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> list[ConversationMessageResponse]:
    repo = ConversationRepository(session)
    conv = await repo.get_for_user(session_id, current_user.id)
    if conv is None:
        raise NotFoundError("Conversation session not found.", error_code="session_not_found")
    messages = await repo.list_messages(session_id)
    return [ConversationMessageResponse.model_validate(msg) for msg in messages]


@router.post("/sessions/{session_id}/messages", response_model=ConversationMessageResponse)
async def send_message(
    session_id: UUID,
    payload: SendMessageRequest,
    current_user: User = Depends(get_current_user),
) -> ConversationMessageResponse:
    raise PipelineNotImplementedError(
        "LangGraph conversational assistant execution is scheduled for Phase 4."
    )
