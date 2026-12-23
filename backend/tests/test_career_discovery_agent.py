"""Unit tests for the ESCO/O*NET Career KB, Hybrid Recommendation Engine, and LangGraph Q&A."""

from __future__ import annotations

from uuid import uuid4

import pytest

from app.modules.career_recommendation.agent_graph import build_career_discovery_graph
from app.modules.career_recommendation.engine import (
    ArtifactMLCareerRanker,
    HybridCareerRecommendationEngine,
)
from app.modules.career_recommendation.knowledge_base import CAREER_KNOWLEDGE_BASE
from app.modules.career_recommendation.schemas import CareerRecommendationItem


class _StubEmbeddingProvider:
    model_name = "stub/bge-career"
    dimension = 4

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        vecs: list[list[float]] = []
        for t in texts:
            low = t.lower()
            ai = 1.0 if any(k in low for k in ("ai", "llm", "langgraph", "nlp", "transformer")) else 0.0
            ml = 1.0 if any(k in low for k in ("machine learning", "pytorch", "deep learning", "data")) else 0.0
            be = 1.0 if any(k in low for k in ("backend", "fastapi", "postgres", "redis", "api")) else 0.0
            sec = 1.0 if any(k in low for k in ("cyber", "security", "network", "linux")) else 0.0
            vecs.append([ai, ml, be, sec])
        return vecs

    def embed_query(self, text: str) -> list[float]:
        return self.embed_texts([text])[0]


class _StubReranker:
    model_name = "stub/cross-encoder"

    def score_pairs(self, pairs: list[tuple[str, str]]) -> list[float]:
        scores: list[float] = []
        for q, doc in pairs:
            q_set = set(q.lower().split())
            d_set = set(doc.lower().split())
            overlap = len(q_set & d_set)
            scores.append(min(3.0, overlap * 0.25))
        return scores


def _sample_ai_backend_context() -> dict:
    return {
        "raw_text": "Senior Python, FastAPI, PostgreSQL, LangGraph, and Hugging Face Transformers engineer.",
        "user_skills": [
            {"skill_name": "Python", "slug": "python"},
            {"skill_name": "FastAPI", "slug": "fastapi"},
            {"skill_name": "PostgreSQL", "slug": "postgresql"},
            {"skill_name": "Docker", "slug": "docker"},
            {"skill_name": "LangGraph", "slug": "langgraph"},
            {"skill_name": "LLM Engineering", "slug": "llm-engineering"},
            {"skill_name": "Hugging Face Transformers", "slug": "huggingface-transformers"},
            {"skill_name": "NLP", "slug": "nlp"},
        ],
        "education": [{"degree": "M.S.", "field_of_study": "Computer Science", "institution": "State Univ"}],
        "experience": [
            {
                "job_title": "AI Backend Engineer",
                "organization": "Acme AI",
                "highlights": ["Built LangGraph RAG microservices with FastAPI and pgvector."],
            }
        ],
        "projects": [
            {
                "name": "CareerLens AI",
                "description": "Agentic resume analyzer using LangGraph, Hugging Face Transformers, and pgvector.",
                "technologies": ["Python", "FastAPI", "LangGraph", "PostgreSQL"],
            }
        ],
        "certifications": [],
        "total_experience_months": 36,
    }


def test_career_knowledge_base_contains_all_required_roles() -> None:
    titles = {role.title for role in CAREER_KNOWLEDGE_BASE}
    expected = {
        "AI Engineer",
        "Machine Learning Engineer",
        "Data Scientist",
        "Data Analyst",
        "Backend Developer",
        "Full Stack Developer",
        "Cybersecurity Analyst",
        "Cloud Engineer",
        "DevOps Engineer",
        "Software Engineer",
        "NLP Engineer",
        "Computer Vision Engineer",
    }
    assert expected.issubset(titles)
    for role in CAREER_KNOWLEDGE_BASE:
        assert role.onet_code
        assert role.esco_uri.startswith("http")
        assert len(role.skills) >= 5


def test_ml_ranker_does_not_fabricate_without_artifact() -> None:
    ranker = ArtifactMLCareerRanker(model_path=None)
    assert ranker.is_available is False
    assert ranker.predict_score({"skill_overlap": 0.8}) is None


def test_hybrid_recommendation_engine_ranks_and_explains() -> None:
    engine = HybridCareerRecommendationEngine(
        embedding_provider=_StubEmbeddingProvider(),
        reranker=_StubReranker(),
    )
    ctx = _sample_ai_backend_context()
    recs = engine.recommend(
        **ctx,
        user_interests=["Agentic AI"],
        preferred_career_goals=["AI Engineer"],
        top_k=5,
    )

    assert len(recs) == 5
    assert recs[0].career_title == "AI Engineer"
    assert recs[0].match_percentage >= 70.0
    assert "Python" in recs[0].matching_skills
    assert "CareerLens AI" in recs[0].relevant_projects
    assert recs[0].why_this_career_suits_you
    assert recs[0].possible_challenges
    assert recs[0].recommended_next_steps
    assert "lexical_tfidf" in recs[0].score_breakdown
    assert "semantic_similarity" in recs[0].score_breakdown
    assert "cross_encoder_rerank" in recs[0].score_breakdown
    assert "skill_overlap" in recs[0].score_breakdown


@pytest.mark.parametrize(
    ("question", "expected_career"),
    [
        ("Which careers are best for me?", "AI Engineer"),
        ("Can I become an AI Engineer?", "AI Engineer"),
        ("Why did you recommend Data Science?", "Data Scientist"),
        ("What should I learn to enter cybersecurity?", "Cybersecurity Analyst"),
    ],
)
async def test_langgraph_career_discovery_qa_retrieves_evidence(
    question: str,
    expected_career: str,
) -> None:
    engine = HybridCareerRecommendationEngine(
        embedding_provider=_StubEmbeddingProvider(),
        reranker=_StubReranker(),
    )
    graph = build_career_discovery_graph(engine=engine, llm_client=None)
    ctx = _sample_ai_backend_context()

    final_state = await graph.ainvoke(
        {
            "mode": "qa",
            "user_id": uuid4(),
            "resume_id": uuid4(),
            **ctx,
            "question": question,
        }
    )

    assert expected_career in final_state["referenced_careers"]
    assert final_state["qa_answer"]
    assert len(final_state["evidence_used"]) >= 2


async def test_langgraph_career_discovery_recommend_mode() -> None:
    engine = HybridCareerRecommendationEngine(embedding_provider=_StubEmbeddingProvider())
    graph = build_career_discovery_graph(engine=engine, llm_client=None)
    ctx = _sample_ai_backend_context()

    final_state = await graph.ainvoke(
        {
            "mode": "recommend",
            "user_id": uuid4(),
            "resume_id": uuid4(),
            **ctx,
            "top_k": 4,
        }
    )
    recs = [CareerRecommendationItem.model_validate(r) for r in final_state["recommendations"]]
    assert len(recs) == 4
    assert recs[0].match_percentage >= recs[1].match_percentage
