"""Interfaces for resume evaluation engines."""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from app.modules.resume_evaluation.schemas import ResumeEvaluationResponse


class ResumeEvaluator(Protocol):
    async def evaluate(
        self,
        *,
        resume_version_id: UUID,
        cleaned_text: str,
        target_role_hint: str | None = None,
    ) -> ResumeEvaluationResponse: ...
