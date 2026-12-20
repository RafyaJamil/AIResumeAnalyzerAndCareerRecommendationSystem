"""Interfaces for skill extraction pipelines."""

from __future__ import annotations

from typing import Protocol

from app.modules.skill_extraction.schemas import ExtractedSkillCandidate


class SkillExtractor(Protocol):
    async def extract_skills(self, text: str) -> list[ExtractedSkillCandidate]: ...
