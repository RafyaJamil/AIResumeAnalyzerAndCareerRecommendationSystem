"""Lazy-loading GLiNER adapter for flexible zero-shot resume entity extraction."""

from __future__ import annotations

from typing import Any

from app.core.config import Settings
from app.core.exceptions import ServiceNotConfiguredError
from app.modules.ner.schemas import RecognizedEntity

DEFAULT_RESUME_ENTITY_LABELS: tuple[str, ...] = (
    "skill",
    "technology",
    "programming language",
    "framework",
    "database",
    "cloud platform",
    "job title",
    "company",
    "university",
    "degree",
    "certification",
    "project",
    "date",
    "location",
)


class GLiNERExtractor:
    """Wraps GLiNER (e.g. urchade/gliner_medium-v2.1) for zero-shot entity recognition."""

    def __init__(
        self,
        settings: Settings,
        *,
        model_name: str | None = None,
        labels: tuple[str, ...] = DEFAULT_RESUME_ENTITY_LABELS,
        threshold: float = 0.4,
    ) -> None:
        self._model_name = model_name or settings.gliner_model_name
        self._labels = list(labels)
        self._threshold = threshold
        self._device = settings.ml_device
        self._model: Any | None = None

    def _load_model(self) -> Any:
        if self._model is None:
            try:
                from gliner import GLiNER
            except ImportError as exc:
                raise ServiceNotConfiguredError(
                    "GLiNER is not installed. Install optional ML extras with 'pip install .[ml]'."
                ) from exc
            model = GLiNER.from_pretrained(self._model_name)
            if self._device.startswith("cuda") and hasattr(model, "to"):
                model = model.to(self._device)
            self._model = model
        return self._model

    def extract_entities(self, text: str) -> list[RecognizedEntity]:
        if not text.strip():
            return []
        model = self._load_model()
        raw_entities = model.predict_entities(text, self._labels, threshold=self._threshold)
        return [
            RecognizedEntity(
                label=str(item["label"]),
                text=str(item["text"]).strip(),
                start_char=int(item["start"]),
                end_char=int(item["end"]),
                confidence=round(float(item["score"]), 4),
                source_model=self._model_name,
            )
            for item in raw_entities
            if str(item.get("text", "")).strip()
        ]
