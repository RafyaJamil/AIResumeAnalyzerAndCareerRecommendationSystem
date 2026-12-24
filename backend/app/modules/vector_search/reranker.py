"""Cross-encoder reranking interface and cached Sentence Transformers adapter."""

from __future__ import annotations

from typing import Any, Protocol

from app.core.cache import TTLLRUCache
from app.core.config import Settings
from app.core.exceptions import ServiceNotConfiguredError


class Reranker(Protocol):
    """Scores (query, document) pairs jointly for high-precision semantic reranking."""

    @property
    def model_name(self) -> str: ...

    def score_pairs(self, pairs: list[tuple[str, str]]) -> list[float]: ...


class CrossEncoderReranker:
    """Lazy-loading cross-encoder adapter with pair-score memoization."""

    def __init__(
        self,
        settings: Settings,
        model_name: str | None = None,
        *,
        cache: TTLLRUCache[float] | None = None,
    ) -> None:
        self._model_name = model_name or settings.cross_encoder_model_name
        self._device = settings.ml_device
        self._model: Any | None = None
        self._cache = cache or TTLLRUCache(max_size=4096, ttl_seconds=3600.0)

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
        scores: list[float | None] = [None] * len(pairs)
        missing_idx: list[int] = []
        missing_pairs: list[tuple[str, str]] = []

        for idx, (q, d) in enumerate(pairs):
            key = TTLLRUCache.make_key(self._model_name, q, d)
            cached = self._cache.get(key)
            if cached is not None:
                scores[idx] = cached
            else:
                missing_idx.append(idx)
                missing_pairs.append((q, d))

        if missing_pairs:
            model = self._load()
            raw_scores = model.predict(missing_pairs, batch_size=32)
            for idx, (q, d), val in zip(missing_idx, missing_pairs, raw_scores, strict=False):
                fval = float(val)
                self._cache.set(TTLLRUCache.make_key(self._model_name, q, d), fval)
                scores[idx] = fval

        return [s for s in scores if s is not None]
