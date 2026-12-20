"""Hybrid skill extraction service contract (implemented in Phase 2)."""

from __future__ import annotations

from app.core.exceptions import PipelineNotImplementedError
from app.modules.ner.interfaces import NERExtractor
from app.modules.skill_extraction.schemas import ExtractedSkillCandidate
from app.modules.vector_search.interfaces import EmbeddingProvider


class HybridSkillExtractor:
    """Combines domain NER, canonical taxonomy lookup, and pgvector semantic matching."""

    def __init__(
        self,
        ner_extractor: NERExtractor,
        embedding_provider: EmbeddingProvider,
    ) -> None:
        self._ner_extractor = ner_extractor
        self._embedding_provider = embedding_provider

    async def extract_skills(self, text: str) -> list[ExtractedSkillCandidate]:
        raise PipelineNotImplementedError(
            "Hybrid skill extraction pipeline is scheduled for Phase 2 once taxonomy is seeded."
        )
