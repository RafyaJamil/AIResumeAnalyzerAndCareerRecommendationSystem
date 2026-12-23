"""Pydantic API schemas for conversational career assistant sessions and Coordinator responses."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.core.constants import MessageRole


class CreateSessionRequest(BaseModel):
    title: str = Field(default="Career Advisory Session", min_length=1, max_length=255)
    resume_id: UUID | None = None
    career_role_id: UUID | None = None


class SendMessageRequest(BaseModel):
    content: str = Field(min_length=1, max_length=4000)
    user_approved: bool = False


class ConversationMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    session_id: UUID
    role: MessageRole
    content: str
    metadata_json: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class ConversationSessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    resume_id: UUID | None
    career_role_id: UUID | None
    title: str
    created_at: datetime
    updated_at: datetime
