"""Factory assembling the modular resume processing pipeline from Settings."""

from __future__ import annotations

from app.core.config import Settings
from app.modules.document_extraction.extractors import MultiFormatDocumentExtractor
from app.modules.document_extraction.ocr import PaddleOCRProvider
from app.modules.ner.composite import CompositeNERExtractor
from app.modules.ner.gliner_adapter import GLiNERExtractor
from app.modules.ner.hf_adapter import HuggingFaceNERExtractor
from app.modules.nlp_processing.classifiers import ZeroShotSectionClassifier
from app.modules.nlp_processing.linguistics import SpacyLinguisticProcessor
from app.modules.nlp_processing.pipeline import ResumeTextPreprocessor
from app.modules.resume_processing.pipeline import ResumeProcessingPipeline
from app.modules.skill_extraction.service import HybridSkillExtractor
from app.modules.skill_extraction.taxonomy import SkillTaxonomy
from app.modules.vector_search.embeddings import SentenceTransformerEmbeddingProvider
from app.modules.vector_search.reranker import CrossEncoderReranker


def build_resume_pipeline(settings: Settings) -> ResumeProcessingPipeline:
    """Construct the default modular pipeline; individual adapters can be swapped freely."""
    ocr_provider = (
        PaddleOCRProvider(lang=settings.ocr_language) if settings.enable_ocr_fallback else None
    )
    document_extractor = MultiFormatDocumentExtractor(
        ocr_provider=ocr_provider,
        enable_ocr_fallback=settings.enable_ocr_fallback,
        ocr_min_chars_per_page=settings.ocr_min_chars_per_page,
    )

    linguistics = SpacyLinguisticProcessor(model_name=settings.spacy_model_name)
    section_classifier = ZeroShotSectionClassifier(settings)
    text_preprocessor = ResumeTextPreprocessor(
        linguistic_processor=linguistics,
        section_classifier=section_classifier,
    )

    ner_extractor = CompositeNERExtractor(
        extractors=[
            GLiNERExtractor(settings),
            HuggingFaceNERExtractor(settings),
        ],
        fail_open=True,
    )

    embedding_provider = SentenceTransformerEmbeddingProvider(settings)
    reranker = CrossEncoderReranker(settings) if settings.enable_cross_encoder_reranking else None
    skill_extractor = HybridSkillExtractor(
        ner_extractor=ner_extractor,
        embedding_provider=embedding_provider,
        reranker=reranker,
        taxonomy=SkillTaxonomy(),
    )

    return ResumeProcessingPipeline(
        document_extractor=document_extractor,
        text_preprocessor=text_preprocessor,
        ner_extractor=ner_extractor,
        skill_extractor=skill_extractor,
        embedding_provider=embedding_provider,
    )
