"""Cross-encoder reranking interface and Sentence Transformers adapter."""

from __future__ import annotations

from typing import Any, Protocol

from app.core.config import Settings
from app.core.exceptions import ServiceNotConfiguredError


class Reranker(Protocol):
    """Scores (query, document) pairs jointly for high-precision semantic reranking."""

    @property
    def model_name(self) -> str: ...

    def score_pairs(self, pairs: list[tuple[str, str]]) -> list[float]: ...


class CrossEncoderReranker:
    """Lazy-loading cross-encoder adapter (default: cross-encoder/ms-marco-MiniLM-L-6-v2)."""

    def __init__(self, settings: Settings, model_name: str | None = None) -> None:
        self._model_name = model_name or settings.cross_encoder_model_name
        self._device = settings.ml_device
        self._model: Any | None = None

    @property
    def model_name(self) -> str:
        return self._model_name

    def _load(self) -> Any:
        if self._model is None:
            try:
                from sentence_transformers import CrossEncoder
            except ImportError as exc:
                raise ServiceNotConfiguredError(
                    "Optional ML dependencies are not installed. Install with 'pip install .[ml]'."
                ) from exc
            self._model = CrossEncoder(self._model_name, device=self._device)
        return self._model

    def score_pairs(self, pairs: list[tuple[str, str]]) -> list[float]:
        if not pairs:
            return []
        model = self._load()
        raw_scores = model.predict(pairs)
        return [float(score) for score in raw_scores]
