"""Interfaces for text normalization and resume section segmentation."""

from __future__ import annotations

from typing import Protocol

from app.modules.nlp_processing.schemas import ProcessedResumeText


class TextPreprocessor(Protocol):
    def process(self, raw_text: str) -> ProcessedResumeText: ...
