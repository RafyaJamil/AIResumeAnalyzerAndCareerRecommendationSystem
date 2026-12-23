"""Pluggable spaCy linguistic processor with deterministic lightweight fallback."""

from __future__ import annotations

import re
from typing import Any

from app.core.logging import get_logger

logger = get_logger(__name__)

_TOKEN_RE = re.compile(r"[A-Za-z0-9]+(?:[+#.\-/][A-Za-z0-9]+)*|[+#]+")
_ABBREVIATIONS = {
    "mr", "mrs", "ms", "dr", "prof", "inc", "ltd", "llc", "jr", "sr",
    "b.s", "m.s", "ph.d", "b.tech", "m.tech", "b.e", "m.e", "e.g", "i.e", "vs", "etc",
}
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9•\-*])")


class DeterministicLinguisticProcessor:
    """Abbreviation-aware regex tokenizer & sentence segmenter requiring zero ML weights."""

    def tokenize(self, text: str) -> list[str]:
        return _TOKEN_RE.findall(text)

    def extract_sentences(self, text: str) -> list[str]:
        if not text.strip():
            return []
        sentences: list[str] = []
        for raw_line in text.splitlines():
            line = re.sub(r"^\s*[-*•◦▪‣]\s+", "", raw_line).strip()
            if not line:
                continue
            parts = _SENTENCE_SPLIT_RE.split(line)
            merged: list[str] = []
            for part in parts:
                chunk = part.strip()
                if not chunk:
                    continue
                if merged:
                    prev_last_word = merged[-1].rstrip(".").split()[-1].lower()
                    if prev_last_word in _ABBREVIATIONS:
                        merged[-1] = f"{merged[-1]} {chunk}"
                        continue
                merged.append(chunk)
            sentences.extend(merged)
        return sentences


class SpacyLinguisticProcessor:
    """Lazy-loading spaCy adapter for tokenization and sentence extraction with fallback."""

    def __init__(
        self,
        model_name: str = "en_core_web_sm",
        fallback: DeterministicLinguisticProcessor | None = None,
    ) -> None:
        self._model_name = model_name
        self._fallback = fallback or DeterministicLinguisticProcessor()
        self._nlp: Any | None = None
        self._load_failed = False

    def _load(self) -> Any | None:
        if self._nlp is not None:
            return self._nlp
        if self._load_failed:
            return None
        try:
            import spacy

            self._nlp = spacy.load(self._model_name)
            return self._nlp
        except Exception as exc:
            logger.warning("spacy_model_unavailable_using_fallback", model=self._model_name, error=str(exc))
            self._load_failed = True
            return None

    def tokenize(self, text: str) -> list[str]:
        nlp = self._load()
        if nlp is None:
            return self._fallback.tokenize(text)
        doc = nlp(text)
        return [tok.text for tok in doc if not tok.is_space and not tok.is_punct]

    def extract_sentences(self, text: str) -> list[str]:
        nlp = self._load()
        if nlp is None:
            return self._fallback.extract_sentences(text)
        doc = nlp(text)
        return [sent.text.strip() for sent in doc.sents if sent.text.strip()]
