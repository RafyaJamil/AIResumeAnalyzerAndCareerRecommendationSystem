"""Interfaces for learning roadmap generators."""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from app.db.models.learning import LearningPlan


class LearningPlanGenerator(Protocol):
    async def generate(
        self,
        *,
        user_id: UUID,
        career_path_id: UUID,
        skill_gap_report_id: UUID | None,
        hours_per_week: int,
    ) -> LearningPlan: ...
