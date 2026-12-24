"""Lazy-loading Sentence Transformers embedding adapter with TTL-LRU query caching."""

from __future__ import annotations

from typing import Any

from app.core.cache import TTLLRUCache
from app.core.config import Settings
from app.core.exceptions import ServiceNotConfiguredError


class SentenceTransformerEmbeddingProvider:
    """Generates L2-normalized dense embeddings via Sentence Transformers with caching."""

    def __init__(
        self,
        settings: Settings,
        *,
        cache: TTLLRUCache[list[float]] | None = None,
    ) -> None:
        self._model_name = settings.embedding_model_name
        self._dimension = settings.embedding_dimension
        self._device = settings.ml_device
        self._cache_folder = str(settings.hf_cache_dir) if settings.hf_cache_dir else None
        self._model: Any | None = None
        self._cache = cache or TTLLRUCache(max_size=4096, ttl_seconds=3600.0)

    @property
    def model_name(self) -> str:
        return self._model_name

    @property
    def dimension(self) -> int:
        return self._dimension

    @property
    def cache_stats(self) -> dict[str, int | float]:
        return self._cache.stats

    def _load_model(self) -> Any:
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
            except ImportError as exc:
                raise ServiceNotConfiguredError(
                    "Optional ML dependencies are not installed. Install with 'pip install .[ml]'."
                ) from exc

            self._model = SentenceTransformer(
                self._model_name,
                device=self._device,
                cache_folder=self._cache_folder,
            )
        return self._model

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        results: list[list[float] | None] = [None] * len(texts)
        missing_indices: list[int] = []
        missing_texts: list[str] = []

        for idx, text in enumerate(texts):
            key = TTLLRUCache.make_key(self._model_name, text)
            cached = self._cache.get(key)
            if cached is not None:
                results[idx] = cached
            else:
                missing_indices.append(idx)
                missing_texts.append(text)

        if missing_texts:
            model = self._load_model()
            vectors = model.encode(
                missing_texts,
                batch_size=32,
                normalize_embeddings=True,
                convert_to_numpy=True,
            )
            for idx, text, vec in zip(missing_indices, missing_texts, vectors, strict=False):
                vec_list = vec.tolist()
                self._cache.set(TTLLRUCache.make_key(self._model_name, text), vec_list)
                results[idx] = vec_list

        return [r for r in results if r is not None]

    def embed_query(self, text: str) -> list[float]:
        return self.embed_texts([text])[0]
