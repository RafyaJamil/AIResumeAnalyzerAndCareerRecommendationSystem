"""Interfaces for NER extractors."""

from __future__ import annotations

from typing import Protocol

from app.modules.ner.schemas import RecognizedEntity


class NERExtractor(Protocol):
    def extract_entities(self, text: str) -> list[RecognizedEntity]: ...
