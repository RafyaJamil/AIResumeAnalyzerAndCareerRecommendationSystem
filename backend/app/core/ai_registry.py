"""Central AI component registry allowing independent model swapping via Settings."""

from __future__ import annotations

from app.core.config import Settings
from app.modules.document_extraction.extractors import MultiFormatDocumentExtractor
from app.modules.document_extraction.interfaces import DocumentExtractor, OCRProvider
from app.modules.document_extraction.ocr import PaddleOCRProvider
from app.modules.llm.client import OpenAICompatibleLLMClient
from app.modules.llm.interfaces import LLMClient
from app.modules.ner.composite import CompositeNERExtractor
from app.modules.ner.gliner_adapter import GLiNERExtractor
from app.modules.ner.hf_adapter import HuggingFaceNERExtractor
from app.modules.ner.interfaces import NERExtractor
from app.modules.nlp_processing.classifiers import ZeroShotSectionClassifier
from app.modules.nlp_processing.interfaces import LinguisticProcessor, SectionClassifier
from app.modules.nlp_processing.linguistics import SpacyLinguisticProcessor
from app.modules.vector_search.embeddings import SentenceTransformerEmbeddingProvider
from app.modules.vector_search.interfaces import EmbeddingProvider
from app.modules.vector_search.reranker import CrossEncoderReranker, Reranker


class AIComponentRegistry:
    """Factory container decoupling domain services from concrete ML/LLM implementations."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def create_ocr_provider(self) -> OCRProvider | None:
        if not self._settings.enable_ocr_fallback:
            return None
        return PaddleOCRProvider(lang=self._settings.ocr_language)

    def create_document_extractor(self) -> DocumentExtractor:
        return MultiFormatDocumentExtractor(
            ocr_provider=self.create_ocr_provider(),
            enable_ocr_fallback=self._settings.enable_ocr_fallback,
            ocr_min_chars_per_page=self._settings.ocr_min_chars_per_page,
        )

    def create_linguistic_processor(self) -> LinguisticProcessor:
        return SpacyLinguisticProcessor(model_name=self._settings.spacy_model_name)

    def create_section_classifier(self) -> SectionClassifier:
        return ZeroShotSectionClassifier(self._settings)

    def create_ner_extractor(self) -> NERExtractor:
        return CompositeNERExtractor(
            extractors=[
                GLiNERExtractor(self._settings),
                HuggingFaceNERExtractor(self._settings),
            ],
            fail_open=True,
        )

    def create_embedding_provider(self) -> EmbeddingProvider:
        return SentenceTransformerEmbeddingProvider(self._settings)

    def create_reranker(self) -> Reranker | None:
        if not self._settings.enable_cross_encoder_reranking:
            return None
        return CrossEncoderReranker(self._settings)

    def create_llm_client(self) -> LLMClient | None:
        if not self._settings.llm_configured:
            return None
        return OpenAICompatibleLLMClient(self._settings)
