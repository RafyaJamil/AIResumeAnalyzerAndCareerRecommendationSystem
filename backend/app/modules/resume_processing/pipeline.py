"""End-to-end modular resume extraction, 10-stage NLP, skill, and embedding pipeline."""

from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, Field

from app.core.constants import ResumeFileFormat
from app.core.logging import get_logger
from app.modules.document_extraction.interfaces import DocumentExtractor
from app.modules.document_extraction.schemas import ExtractedDocument
from app.modules.ner.interfaces import NERExtractor
from app.modules.ner.schemas import RecognizedEntity
from app.modules.nlp_processing.interfaces import TextPreprocessor
from app.modules.nlp_processing.schemas import ProcessedResumeText
from app.modules.skill_extraction.interfaces import SkillExtractor
from app.modules.skill_extraction.schemas import ExtractedSkillCandidate
from app.modules.vector_search.chunker import TextChunk, chunk_resume_sections
from app.modules.vector_search.interfaces import EmbeddingProvider

logger = get_logger(__name__)


class ResumePipelineResult(BaseModel):
    extracted_document: ExtractedDocument
    processed_text: ProcessedResumeText
    entities: list[RecognizedEntity] = Field(default_factory=list)
    skills: list[ExtractedSkillCandidate] = Field(default_factory=list)
    chunks: list[TextChunk] = Field(default_factory=list)
    chunk_embeddings: list[list[float]] = Field(default_factory=list)
    embedding_model: str | None = None


class ResumeProcessingPipeline:
    """Orchestrates document extraction, 10-stage NLP, NER, skill extraction, and embeddings."""

    def __init__(
        self,
        *,
        document_extractor: DocumentExtractor,
        text_preprocessor: TextPreprocessor,
        skill_extractor: SkillExtractor,
        ner_extractor: NERExtractor | None = None,
        embedding_provider: EmbeddingProvider | None = None,
    ) -> None:
        self._document_extractor = document_extractor
        self._text_preprocessor = text_preprocessor
        self._ner_extractor = ner_extractor
        self._skill_extractor = skill_extractor
        self._embedding_provider = embedding_provider

    async def run(self, *, file_path: Path, file_format: ResumeFileFormat) -> ResumePipelineResult:
        # Stage 0: Document extraction (PyMuPDF / python-docx / TXT + PaddleOCR fallback)
        extracted_doc = self._document_extractor.extract(file_path, file_format)

        # Stages 1–4 & 7–10: Cleaning, segmentation, tokens, sentences, dates, edu/exp/proj/certs
        processed = self._text_preprocessor.process(
            extracted_doc.text,
            layout_blocks=extracted_doc.blocks,
        )

        # Stage 5: Named Entity Recognition (GLiNER / BERT / Composite)
        entities: list[RecognizedEntity] = []
        if self._ner_extractor is not None:
            try:
                entities = self._ner_extractor.extract_entities(processed.cleaned_text)
            except Exception as exc:
                logger.warning("pipeline_ner_skipped", error=str(exc))

        # Stage 6: Hybrid Skill Extraction (NER + Semantic Embeddings + Cross-Encoder + Taxonomy)
        skills = await self._skill_extractor.extract_skills(
            processed.cleaned_text,
            sentences=processed.sentences,
            entities=entities,
        )

        # Stage 11: Section-aware chunking & dense embeddings for pgvector retrieval
        chunks = chunk_resume_sections(processed.sections)
        if not chunks and processed.cleaned_text:
            chunks = [
                TextChunk(
                    chunk_index=0,
                    content=processed.cleaned_text[:2000],
                    section_type="other",
                )
            ]

        chunk_embeddings: list[list[float]] = []
        embedding_model: str | None = None
        if self._embedding_provider is not None and chunks:
            try:
                chunk_embeddings = self._embedding_provider.embed_texts(
                    [c.content for c in chunks]
                )
                embedding_model = self._embedding_provider.model_name
            except Exception as exc:
                logger.warning("pipeline_embeddings_skipped", error=str(exc))
                chunk_embeddings = []

        return ResumePipelineResult(
            extracted_document=extracted_doc,
            processed_text=processed,
            entities=entities,
            skills=skills,
            chunks=chunks,
            chunk_embeddings=chunk_embeddings,
            embedding_model=embedding_model,
        )
