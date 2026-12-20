"""Skill extraction module."""

from app.modules.skill_extraction.interfaces import SkillExtractor
from app.modules.skill_extraction.service import HybridSkillExtractor

__all__ = ["HybridSkillExtractor", "SkillExtractor"]
