"""Pluggable protocols for NLP pipeline components."""

from __future__ import annotations

from typing import Protocol

from app.core.constants import ResumeSectionType
from app.modules.document_extraction.schemas import LayoutBlock
from app.modules.nlp_processing.schemas import ProcessedResumeText


class LinguisticProcessor(Protocol):
    """Provides tokenization and sentence boundary extraction."""

    def tokenize(self, text: str) -> list[str]: ...
    def extract_sentences(self, text: str) -> list[str]: ...


class SectionClassifier(Protocol):
    """Classifies ambiguous resume heading strings into canonical section types."""

    def classify_heading(self, heading: str) -> tuple[ResumeSectionType, float]: ...


class TextPreprocessor(Protocol):
    def process(
        self,
        raw_text: str,
        *,
        layout_blocks: list[LayoutBlock] | None = None,
    ) -> ProcessedResumeText: ...
