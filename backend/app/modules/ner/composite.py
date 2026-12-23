"""Composite NER extractor merging spans from multiple pluggable models."""

from __future__ import annotations

from app.core.logging import get_logger
from app.modules.ner.interfaces import NERExtractor
from app.modules.ner.schemas import RecognizedEntity

logger = get_logger(__name__)


class CompositeNERExtractor:
    """Combines outputs of multiple NER adapters (e.g. GLiNER + BERT), keeping best spans."""

    def __init__(self, extractors: list[NERExtractor], *, fail_open: bool = True) -> None:
        self._extractors = extractors
        self._fail_open = fail_open

    def extract_entities(self, text: str) -> list[RecognizedEntity]:
        collected: list[RecognizedEntity] = []
        for extractor in self._extractors:
            try:
                collected.extend(extractor.extract_entities(text))
            except Exception as exc:
                if not self._fail_open:
                    raise
                logger.warning(
                    "ner_extractor_skipped",
                    extractor=type(extractor).__name__,
                    error=str(exc),
                )

        # Deduplicate overlapping spans with the same normalized label by highest confidence.
        collected.sort(key=lambda e: (-e.confidence, e.start_char))
        kept: list[RecognizedEntity] = []
        for candidate in collected:
            duplicate = any(
                existing.label.lower() == candidate.label.lower()
                and candidate.start_char < existing.end_char
                and candidate.end_char > existing.start_char
                for existing in kept
            )
            if not duplicate:
                kept.append(candidate)

        kept.sort(key=lambda e: e.start_char)
        return kept
