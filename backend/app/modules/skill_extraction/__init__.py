"""Skill extraction module with taxonomy normalization and hybrid semantic/NER scoring."""

from app.modules.skill_extraction.interfaces import SkillExtractor
from app.modules.skill_extraction.schemas import ExtractedSkillCandidate
from app.modules.skill_extraction.service import HybridSkillExtractor
from app.modules.skill_extraction.taxonomy import (
    DEFAULT_SKILL_TAXONOMY,
    SkillTaxonomy,
    SkillTaxonomyEntry,
)

__all__ = [
    "DEFAULT_SKILL_TAXONOMY",
    "ExtractedSkillCandidate",
    "HybridSkillExtractor",
    "SkillExtractor",
    "SkillTaxonomy",
    "SkillTaxonomyEntry",
]
