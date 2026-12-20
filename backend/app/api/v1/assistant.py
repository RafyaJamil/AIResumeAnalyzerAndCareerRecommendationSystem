"""Conversational AI career assistant session and messaging endpoints."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.exceptions import NotFoundError, PipelineNotImplementedError
from app.db.models.conversation import ConversationMessage, ConversationSession
from app.db.models.user import User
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
    record = ConversationSession(
        user_id=current_user.id,
        title=payload.title,
        resume_id=payload.resume_id,
        career_path_id=payload.career_path_id,
    )
    session.add(record)
    await session.commit()
    await session.refresh(record)
    return ConversationSessionResponse.model_validate(record)


@router.get("/sessions", response_model=list[ConversationSessionResponse])
async def list_sessions(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> list[ConversationSessionResponse]:
    stmt = (
        select(ConversationSession)
        .where(ConversationSession.user_id == current_user.id)
        .order_by(ConversationSession.updated_at.desc())
    )
    rows = list((await session.execute(stmt)).scalars().all())
    return [ConversationSessionResponse.model_validate(row) for row in rows]


@router.get("/sessions/{session_id}/messages", response_model=list[ConversationMessageResponse])
async def list_messages(
    session_id: UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> list[ConversationMessageResponse]:
    conv_stmt = select(ConversationSession).where(
        ConversationSession.id == session_id,
        ConversationSession.user_id == current_user.id,
    )
    conv = (await session.execute(conv_stmt)).scalar_one_or_none()
    if conv is None:
        raise NotFoundError("Conversation session not found.", error_code="session_not_found")

    msg_stmt = (
        select(ConversationMessage)
        .where(ConversationMessage.session_id == session_id)
        .order_by(ConversationMessage.created_at.asc())
    )
    messages = list((await session.execute(msg_stmt)).scalars().all())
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
