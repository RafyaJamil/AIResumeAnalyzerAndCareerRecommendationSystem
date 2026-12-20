"""Lazy-loading Hugging Face Transformers token-classification NER adapter."""

from __future__ import annotations

from typing import Any

from app.core.config import Settings
from app.core.exceptions import ServiceNotConfiguredError
from app.modules.ner.schemas import RecognizedEntity


class HuggingFaceNERExtractor:
    """Wraps a Hugging Face token-classification pipeline loaded lazily on first call."""

    def __init__(self, settings: Settings, model_name: str | None = None) -> None:
        self._model_name = model_name or settings.hf_ner_model_name
        self._device = settings.ml_device
        self._cache_dir = str(settings.hf_cache_dir) if settings.hf_cache_dir else None
        self._pipeline: Any | None = None

    def _load_pipeline(self) -> Any:
        if self._pipeline is None:
            try:
                from transformers import pipeline
            except ImportError as exc:
                raise ServiceNotConfiguredError(
                    "Optional ML dependencies are not installed. Install with 'pip install .[ml]'."
                ) from exc

            model_kwargs = {"cache_dir": self._cache_dir} if self._cache_dir else {}
            device_index = 0 if self._device.startswith("cuda") else -1
            self._pipeline = pipeline(
                task="token-classification",
                model=self._model_name,
                aggregation_strategy="simple",
                device=device_index,
                model_kwargs=model_kwargs,
            )
        return self._pipeline

    def extract_entities(self, text: str) -> list[RecognizedEntity]:
        if not text.strip():
            return []
        ner_pipeline = self._load_pipeline()
        raw_entities = ner_pipeline(text)
        return [
            RecognizedEntity(
                label=str(item["entity_group"]),
                text=str(item["word"]).strip(),
                start_char=int(item["start"]),
                end_char=int(item["end"]),
                confidence=float(item["score"]),
                source_model=self._model_name,
            )
            for item in raw_entities
        ]
