"""Unit tests for document extraction, 10-stage NLP, hybrid skill extraction, and pipeline."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest

from app.core.constants import ResumeFileFormat, ResumeSectionType, SkillCategory
from app.core.exceptions import ValidationDomainError
from app.modules.document_extraction.extractors import MultiFormatDocumentExtractor
from app.modules.ner.schemas import RecognizedEntity
from app.modules.nlp_processing.pipeline import ResumeTextPreprocessor
from app.modules.nlp_processing.temporal import compute_merged_duration_months, extract_date_ranges
from app.modules.resume_processing.pipeline import ResumeProcessingPipeline
from app.modules.skill_extraction.service import HybridSkillExtractor
from app.modules.skill_extraction.taxonomy import SkillTaxonomy

SAMPLE_RESUME_BACKEND_ML = """
Jane Doe
jane.doe@example.com | +1 (415) 555-0199 | https://linkedin.com/in/janedoe | https://github.com/janedoe

Professional Summary
Senior Backend and Machine Learning Engineer with 6+ years building distributed Python APIs,
Postgres data platforms, and production NLP services.

Work Experience
Senior ML Backend Engineer | Acme AI Labs | Jan 2022 - Present
- Architected FastAPI microservices and Celery pipelines backed by Postgres and Redis.
- Led a team of 4 engineers deploying Machine Learning models with Docker and Kubernetes on AWS.

Software Engineer | DataCorp | Jun 2019 - Dec 2021
- Built REST APIs in Python and SQLAlchemy serving 50M requests/day.
- Maintained CI/CD workflows using GitHub Actions.

Education
M.S. in Computer Science | Stanford University | 2017 - 2019
GPA: 3.92/4.0

Projects
CareerLens AI | Python, FastAPI, LangGraph
- Designed an agentic resume analyzer using Hugging Face Transformers and pgvector.

Certifications
AWS Certified Solutions Architect - Associate | Amazon Web Services | May 2023
"""

SAMPLE_RESUME_FRONTEND_CLOUD = """
Alex Rivera
alex.rivera@example.com | https://github.com/arivera

Summary
Frontend & Cloud Platform Engineer specializing in ReactJS, TypeScript, and Google Cloud.

Experience
Staff Frontend Engineer | CloudScale Inc | 03/2021 - Present
- Delivered Next.js and TypeScript design systems with strong stakeholder communication.
- Automated Kubernetes deployments on GCP with Agile sprint leadership.

Education
B.S. in Software Engineering | University of Washington | 2016 - 2020
"""

SAMPLE_RESUME_NLP_SCIENTIST = """
Priya Nair
priya.nair@example.com

Profile
Applied NLP Scientist focused on Deep Learning, spaCy, PyTorch, and Large Language Models.

Experience
NLP Research Engineer | DeepText Corp | Feb 2020 - Feb 2024
- Fine-tuned BERT and GLiNER models with Hugging Face for named entity recognition.
- Built RAG and LangGraph pipelines evaluated with cross-encoder reranking.

Projects
Domain NER Benchmark | PyTorch, spaCy
- Open-source entity extraction benchmark: https://github.com/pnair/ner-bench
"""


class _StubNERExtractor:
    def __init__(self, entities: list[RecognizedEntity]) -> None:
        self._entities = entities

    def extract_entities(self, text: str) -> list[RecognizedEntity]:
        return list(self._entities)


class _StubEmbeddingProvider:
    model_name = "stub/bge-test"
    dimension = 4

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for t in texts:
            low = t.lower()
            is_db = 1.0 if ("postgres" in low or "database" in low or "sql" in low) else 0.0
            is_ml = 1.0 if ("machine learning" in low or "ml" in low or "neural" in low) else 0.0
            is_cloud = 1.0 if ("aws" in low or "kubernetes" in low or "docker" in low) else 0.0
            is_web = 1.0 if ("react" in low or "typescript" in low or "fastapi" in low) else 0.0
            vectors.append([is_db, is_ml, is_cloud, is_web])
        return vectors

    def embed_query(self, text: str) -> list[float]:
        return self.embed_texts([text])[0]


class _StubReranker:
    model_name = "stub/cross-encoder"

    def score_pairs(self, pairs: list[tuple[str, str]]) -> list[float]:
        scores: list[float] = []
        for query, doc in pairs:
            q_low = query.lower()
            d_low = doc.lower()
            overlap = any(tok in d_low for tok in q_low.split(":")[0].lower().split())
            scores.append(2.5 if overlap else -1.5)
        return scores


class _StubOCRProvider:
    def __init__(self, text: str) -> None:
        self._text = text
        self.calls = 0

    def extract_text_from_image(self, image_bytes: bytes) -> str:
        self.calls += 1
        return self._text


def test_skill_taxonomy_normalizes_synonyms() -> None:
    taxonomy = SkillTaxonomy()
    pg = taxonomy.resolve("Postgres")
    assert pg is not None
    assert pg.canonical_name == "PostgreSQL"
    assert pg.category == SkillCategory.DATABASE

    ml = taxonomy.resolve("Machine Learning")
    assert ml is not None
    assert ml.canonical_name == "ML"
    assert ml.category == SkillCategory.DOMAIN

    k8s = taxonomy.resolve("k8s")
    assert k8s is not None
    assert k8s.canonical_name == "Kubernetes"
    assert k8s.category == SkillCategory.CLOUD_AND_DEVOPS


def test_temporal_extraction_and_overlapping_duration() -> None:
    ref = datetime(2026, 12, 1, tzinfo=UTC)
    ranges = extract_date_ranges(
        "Job A: Jan 2022 - Dec 2023\nJob B: Jun 2023 - Dec 2024",
        reference_date=ref,
    )
    assert len(ranges) == 2
    # Jan 2022 .. Dec 2024 inclusive = 36 months (overlap Jun-Dec 2023 merged)
    assert compute_merged_duration_months(ranges, reference_date=ref) == 36


@pytest.mark.parametrize(
    ("sample_text", "expected_min_skills", "expected_slugs"),
    [
        (SAMPLE_RESUME_BACKEND_ML, 8, {"python", "fastapi", "postgresql", "ml", "docker", "aws"}),
        (SAMPLE_RESUME_FRONTEND_CLOUD, 5, {"react", "typescript", "nextjs", "gcp", "kubernetes"}),
        (SAMPLE_RESUME_NLP_SCIENTIST, 6, {"pytorch", "spacy", "nlp", "deep-learning", "llm-engineering"}),
    ],
)
async def test_nlp_and_hybrid_skill_extraction_across_sample_resumes(
    sample_text: str,
    expected_min_skills: int,
    expected_slugs: set[str],
) -> None:
    ref = datetime(2026, 12, 1, tzinfo=UTC)
    preprocessor = ResumeTextPreprocessor(reference_date=ref)
    processed = preprocessor.process(sample_text)

    assert processed.word_count > 30
    assert len(processed.sections) >= 3
    assert len(processed.tokens) > 30
    assert len(processed.sentences) >= 3
    assert processed.total_experience_months > 0

    ner = _StubNERExtractor(
        [
            RecognizedEntity(
                label="database",
                text="Postgres",
                start_char=0,
                end_char=8,
                confidence=0.92,
                source_model="stub-gliner",
            ),
            RecognizedEntity(
                label="skill",
                text="Machine Learning",
                start_char=10,
                end_char=26,
                confidence=0.95,
                source_model="stub-gliner",
            ),
        ]
    )
    extractor = HybridSkillExtractor(
        ner_extractor=ner,
        embedding_provider=_StubEmbeddingProvider(),
        reranker=_StubReranker(),
    )
    skills = await extractor.extract_skills(
        processed.cleaned_text,
        sentences=processed.sentences,
    )
    found_slugs = {s.slug for s in skills}
    assert len(skills) >= expected_min_skills
    assert expected_slugs.issubset(found_slugs)
    for s in skills:
        assert 0.0 <= s.confidence_score <= 1.0
        assert s.evidence_snippet


def test_backend_ml_resume_structured_sections() -> None:
    ref = datetime(2026, 12, 1, tzinfo=UTC)
    processed = ResumeTextPreprocessor(reference_date=ref).process(SAMPLE_RESUME_BACKEND_ML)

    assert processed.contact.email == "jane.doe@example.com"
    assert processed.contact.linkedin_url is not None
    assert processed.contact.github_url is not None
    assert any(s.section_type == ResumeSectionType.EXPERIENCE for s in processed.sections)
    assert len(processed.experience) == 2
    assert processed.experience[0].job_title == "Senior ML Backend Engineer"
    assert processed.experience[0].organization == "Acme AI Labs"
    assert len(processed.education) == 1
    assert processed.education[0].institution == "Stanford University"
    assert processed.education[0].gpa == "3.92/4.0"
    assert len(processed.projects) == 1
    assert processed.projects[0].name == "CareerLens AI"
    assert len(processed.certifications) == 1


def test_document_extractor_rejects_empty_and_corrupted_files(tmp_path: Path) -> None:
    extractor = MultiFormatDocumentExtractor()

    empty_pdf = tmp_path / "empty.pdf"
    empty_pdf.write_bytes(b"")
    with pytest.raises(ValidationDomainError):
        extractor.extract(empty_pdf, ResumeFileFormat.PDF)

    bad_pdf = tmp_path / "corrupt.pdf"
    bad_pdf.write_bytes(b"NOT_A_PDF_HEADER_12345")
    with pytest.raises(ValidationDomainError):
        extractor.extract(bad_pdf, ResumeFileFormat.PDF)

    bad_docx = tmp_path / "corrupt.docx"
    bad_docx.write_bytes(b"NOT_A_ZIP_CONTAINER")
    with pytest.raises(ValidationDomainError):
        extractor.extract(bad_docx, ResumeFileFormat.DOCX)


async def test_end_to_end_pipeline_with_txt_and_embeddings(tmp_path: Path) -> None:
    resume_file = tmp_path / "sample_resume.txt"
    resume_file.write_text(SAMPLE_RESUME_BACKEND_ML, encoding="utf-8")

    ner = _StubNERExtractor([])
    emb = _StubEmbeddingProvider()
    pipeline = ResumeProcessingPipeline(
        document_extractor=MultiFormatDocumentExtractor(),
        text_preprocessor=ResumeTextPreprocessor(reference_date=datetime(2026, 12, 1, tzinfo=UTC)),
        ner_extractor=ner,
        skill_extractor=HybridSkillExtractor(ner_extractor=ner, embedding_provider=emb),
        embedding_provider=emb,
    )

    result = await pipeline.run(file_path=resume_file, file_format=ResumeFileFormat.TXT)
    assert result.extracted_document.page_count == 1
    assert len(result.chunks) >= 3
    assert len(result.chunk_embeddings) == len(result.chunks)
    assert result.embedding_model == "stub/bge-test"
    assert any(s.slug == "postgresql" for s in result.skills)
    assert any(s.slug == "ml" for s in result.skills)


def test_education_extraction_handles_pipe_formats_and_multiline_entries() -> None:
    from app.modules.nlp_processing.section_extractors import extract_education

    content = (
        "M.S. in Data Science | Carnegie Mellon University | 2020 - 2022\n"
        "GPA: 3.95/4.0\n"
        "- Dean's Fellowship\n"
        "B.Tech. in Computer Engineering | Indian Institute of Technology Delhi | 2016 - 2020\n"
        "Georgia Institute of Technology | B.S. in Computer Science | 2012 - 2016"
    )
    entries = extract_education(content)
    assert len(entries) == 3
    assert entries[0].institution == "Carnegie Mellon University"
    assert entries[0].gpa == "3.95/4.0"
    assert entries[0].degree == "M.S"
    assert entries[1].institution == "Indian Institute of Technology Delhi"
    assert entries[2].institution == "Georgia Institute of Technology"
    assert entries[2].degree == "B.S"
