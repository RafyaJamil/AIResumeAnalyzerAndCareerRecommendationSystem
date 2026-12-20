"""Deterministic text normalization utilities (section classifier expanded in Phase 2)."""

from __future__ import annotations

import re
import unicodedata

from app.modules.nlp_processing.schemas import ProcessedResumeText

_WHITESPACE_RE = re.compile(r"[ \t]+")
_BLANK_LINES_RE = re.compile(r"\n{3,}")
_BULLET_LINE_RE = re.compile(r"^\s*(?:[-*•◦▪])\s+", re.MULTILINE)


class ResumeTextPreprocessor:
    """Normalizes extracted resume text prior to NER, skill extraction, and embedding."""

    def normalize(self, raw_text: str) -> str:
        text = unicodedata.normalize("NFKC", raw_text)
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        text = "\n".join(_WHITESPACE_RE.sub(" ", line).strip() for line in text.split("\n"))
        return _BLANK_LINES_RE.sub("\n\n", text).strip()

    def process(self, raw_text: str) -> ProcessedResumeText:
        cleaned = self.normalize(raw_text)
        words = cleaned.split() if cleaned else []
        bullets = _BULLET_LINE_RE.findall(cleaned)
        return ProcessedResumeText(
            cleaned_text=cleaned,
            sections=[],  # Section segmentation implemented in Phase 2
            word_count=len(words),
            bullet_count=len(bullets),
        )
