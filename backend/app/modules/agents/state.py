"""Typed state schema shared across all LangGraph agent nodes."""

from __future__ import annotations

from typing import Any, Literal, TypedDict
from uuid import UUID

AgentMode = Literal["full_analysis", "career_qa", "skill_gap_only", "roadmap_only"]


class CareerAgentState(TypedDict, total=False):
    session_id: UUID | None
    user_id: UUID
    resume_id: UUID | None
    resume_version_id: UUID | None
    target_career_role_id: UUID | None
    mode: AgentMode
    messages: list[dict[str, str]]
    extracted_text: str | None
    sections: list[dict[str, Any]]
    entities: list[dict[str, Any]]
    skills: list[dict[str, Any]]
    evaluation: dict[str, Any] | None
    career_matches: list[dict[str, Any]]
    skill_gap: dict[str, Any] | None
    learning_plan: dict[str, Any] | None
    retrieved_context: str | None
    quality_passed: bool
    retry_count: int
    final_response: str | None
    errors: list[str]
