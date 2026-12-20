"""Lazy-loading Sentence Transformers embedding adapter."""

from __future__ import annotations

from typing import Any

from app.core.config import Settings
from app.core.exceptions import ServiceNotConfiguredError


class SentenceTransformerEmbeddingProvider:
    """Generates L2-normalized dense embeddings via Sentence Transformers."""

    def __init__(self, settings: Settings) -> None:
        self._model_name = settings.embedding_model_name
        self._dimension = settings.embedding_dimension
        self._device = settings.ml_device
        self._cache_folder = str(settings.hf_cache_dir) if settings.hf_cache_dir else None
        self._model: Any | None = None

    @property
    def model_name(self) -> str:
        return self._model_name

    @property
    def dimension(self) -> int:
        return self._dimension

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
        model = self._load_model()
        vectors = model.encode(texts, normalize_embeddings=True, convert_to_numpy=True)
        return [vec.tolist() for vec in vectors]

    def embed_query(self, text: str) -> list[float]:
        return self.embed_texts([text])[0]
