"""Named Entity Recognition module."""

from app.modules.ner.hf_adapter import HuggingFaceNERExtractor
from app.modules.ner.interfaces import NERExtractor

__all__ = ["HuggingFaceNERExtractor", "NERExtractor"]
