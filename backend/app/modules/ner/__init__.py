"""Named Entity Recognition module (BERT, GLiNER, and composite adapters)."""

from app.modules.ner.composite import CompositeNERExtractor
from app.modules.ner.gliner_adapter import DEFAULT_RESUME_ENTITY_LABELS, GLiNERExtractor
from app.modules.ner.hf_adapter import HuggingFaceNERExtractor
from app.modules.ner.interfaces import NERExtractor
from app.modules.ner.schemas import RecognizedEntity

__all__ = [
    "CompositeNERExtractor",
    "DEFAULT_RESUME_ENTITY_LABELS",
    "GLiNERExtractor",
    "HuggingFaceNERExtractor",
    "NERExtractor",
    "RecognizedEntity",
]
