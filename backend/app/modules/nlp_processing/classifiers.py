"""Hugging Face zero-shot classification adapter for ambiguous resume headings."""

from __future__ import annotations

from typing import Any

from app.core.config import Settings
from app.core.constants import ResumeSectionType
from app.core.exceptions import ServiceNotConfiguredError

_LABEL_TO_SECTION: dict[str, ResumeSectionType] = {
    "professional summary or objective": ResumeSectionType.SUMMARY,
    "work experience and employment history": ResumeSectionType.EXPERIENCE,
    "education and academic background": ResumeSectionType.EDUCATION,
    "technical and soft skills": ResumeSectionType.SKILLS,
    "software or research projects": ResumeSectionType.PROJECTS,
    "certifications and licenses": ResumeSectionType.CERTIFICATIONS,
    "publications and papers": ResumeSectionType.PUBLICATIONS,
    "other miscellaneous information": ResumeSectionType.OTHER,
}


class ZeroShotSectionClassifier:
    """Lazy-loaded HF zero-shot classifier (e.g. MoritzLaurer/DeBERTa-v3-base-mnli-fever-anli)."""

    def __init__(self, settings: Settings, model_name: str | None = None) -> None:
        self._model_name = model_name or settings.hf_zero_shot_model_name
        self._device = settings.ml_device
        self._cache_dir = str(settings.hf_cache_dir) if settings.hf_cache_dir else None
        self._pipeline: Any | None = None

    def _load(self) -> Any:
        if self._pipeline is None:
            try:
                from transformers import pipeline
            except ImportError as exc:
                raise ServiceNotConfiguredError(
                    "Optional ML dependencies are not installed. Install with 'pip install .[ml]'."
                ) from exc
            device_index = 0 if self._device.startswith("cuda") else -1
            model_kwargs = {"cache_dir": self._cache_dir} if self._cache_dir else {}
            self._pipeline = pipeline(
                task="zero-shot-classification",
                model=self._model_name,
                device=device_index,
                model_kwargs=model_kwargs,
            )
        return self._pipeline

    def classify_heading(self, heading: str) -> tuple[ResumeSectionType, float]:
        clf = self._load()
        labels = list(_LABEL_TO_SECTION.keys())
        result = clf(heading, candidate_labels=labels, multi_label=False)
        top_label = str(result["labels"][0])
        top_score = float(result["scores"][0])
        return _LABEL_TO_SECTION.get(top_label, ResumeSectionType.OTHER), round(top_score, 4)
