"""Reproducible 7-component AI model & system evaluation runner.

Runs all components available in the current Python environment without fabricating
metrics for missing optional dependencies (e.g., PyTorch/Transformers/PyMuPDF).
"""

from __future__ import annotations

import asyncio
import importlib.util
import json
import sys
import time
from pathlib import Path
from typing import Any

# Ensure backend/ is on sys.path when executed as a standalone script
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from evaluation.dataset import LABELED_AGENT_QUERIES, LABELED_RESUMES
from evaluation.metrics import (
    ndcg_at_k,
    percentile,
    precision_at_k,
    precision_recall_f1,
    recall_at_k,
)


def _has_pkg(name: str) -> bool:
    return importlib.util.find_spec(name) is not None


def evaluate_dependencies() -> dict[str, bool]:
    return {
        "pydantic": _has_pkg("pydantic"),
        "pymupdf_fitz": _has_pkg("fitz"),
        "python_docx": _has_pkg("docx"),
        "paddleocr": _has_pkg("paddleocr"),
        "spacy": _has_pkg("spacy"),
        "transformers": _has_pkg("transformers"),
        "gliner": _has_pkg("gliner"),
        "sentence_transformers": _has_pkg("sentence_transformers"),
        "langgraph": _has_pkg("langgraph"),
        "sqlalchemy": _has_pkg("sqlalchemy"),
    }


def evaluate_cache_and_concurrency() -> dict[str, Any]:
    from app.core.cache import TTLLRUCache

    cache: TTLLRUCache[list[float]] = TTLLRUCache(max_size=512, ttl_seconds=60.0)
    sample_vec = [0.1] * 384

    # Measure cold write vs warm hit latency
    t0 = time.perf_counter()
    for i in range(500):
        cache.set(TTLLRUCache.make_key("model", f"text-{i}"), sample_vec)
    write_ms = (time.perf_counter() - t0) * 1000.0

    hit_latencies_ms: list[float] = []
    for i in range(500):
        s = time.perf_counter()
        val = cache.get(TTLLRUCache.make_key("model", f"text-{i}"))
        assert val is not None
        hit_latencies_ms.append((time.perf_counter() - s) * 1000.0)

    return {
        "status": "measured",
        "items": 500,
        "write_total_ms": round(write_ms, 3),
        "cache_hit_p50_ms": percentile(hit_latencies_ms, 50),
        "cache_hit_p95_ms": percentile(hit_latencies_ms, 95),
        "cache_stats": cache.stats,
    }


async def evaluate_full_backend_components() -> dict[str, Any]:
    results: dict[str, Any] = {}

    # 1. Resume Parsing & NLP Section Segmentation
    try:
        from app.modules.nlp_processing.pipeline import ResumeTextPreprocessor

        preprocessor = ResumeTextPreprocessor()
        sec_scores: list[dict[str, float]] = []
        parse_latencies: list[float] = []
        for sample in LABELED_RESUMES:
            t0 = time.perf_counter()
            processed = preprocessor.process(sample.text)
            parse_latencies.append((time.perf_counter() - t0) * 1000.0)
            pred_sections = [s.section_type.value for s in processed.sections]
            sec_scores.append(precision_recall_f1(pred_sections, sample.expected_sections))

        results["1_resume_parsing_and_nlp"] = {
            "status": "measured",
            "samples": len(LABELED_RESUMES),
            "avg_section_precision": round(sum(s["precision"] for s in sec_scores) / len(sec_scores), 4),
            "avg_section_recall": round(sum(s["recall"] for s in sec_scores) / len(sec_scores), 4),
            "avg_section_f1": round(sum(s["f1"] for s in sec_scores) / len(sec_scores), 4),
            "latency_p50_ms": percentile(parse_latencies, 50),
            "latency_p95_ms": percentile(parse_latencies, 95),
        }
    except Exception as exc:
        results["1_resume_parsing_and_nlp"] = {"status": "skipped", "reason": str(exc)}

    # 2. Skill Extraction (Taxonomy + Context) & NER Comparison
    try:
        from app.modules.skill_extraction.service import HybridSkillExtractor

        extractor = HybridSkillExtractor(ner_extractor=None, embedding_provider=None)
        skill_scores: list[dict[str, float]] = []
        for sample in LABELED_RESUMES:
            extracted = await extractor.extract_skills(sample.text)
            pred_slugs = [s.slug for s in extracted]
            skill_scores.append(precision_recall_f1(pred_slugs, sample.gold_skills))

        results["2_ner_and_skill_extraction"] = {
            "status": "measured_baseline_taxonomy_context",
            "gliner_available": _has_pkg("gliner"),
            "transformers_bert_available": _has_pkg("transformers"),
            "avg_skill_precision": round(sum(s["precision"] for s in skill_scores) / len(skill_scores), 4),
            "avg_skill_recall": round(sum(s["recall"] for s in skill_scores) / len(skill_scores), 4),
            "avg_skill_f1": round(sum(s["f1"] for s in skill_scores) / len(skill_scores), 4),
            "note": "GLiNER & BERT NER live F1 skipped because optional [ml] packages are not installed in this Python env.",
        }
    except Exception as exc:
        results["2_ner_and_skill_extraction"] = {"status": "skipped", "reason": str(exc)}

    # 3 & 4. Semantic Matching & Career Recommendation (Precision@K, Recall@K, NDCG@K)
    try:
        from app.modules.career_recommendation.engine import HybridCareerRecommendationEngine
        from app.modules.nlp_processing.pipeline import ResumeTextPreprocessor
        from app.modules.skill_extraction.service import HybridSkillExtractor

        preprocessor = ResumeTextPreprocessor()
        skill_ext = HybridSkillExtractor()
        engine = HybridCareerRecommendationEngine(embedding_provider=None, reranker=None)

        p_at_3, r_at_3, ndcg_3, div_3 = [], [], [], []
        rec_latencies: list[float] = []

        for sample in LABELED_RESUMES:
            nlp = preprocessor.process(sample.text)
            skills = await skill_ext.extract_skills(nlp.cleaned_text, sentences=nlp.sentences)
            t0 = time.perf_counter()
            recs = engine.recommend(
                raw_text=nlp.cleaned_text,
                user_skills=[{"skill_name": s.canonical_name, "slug": s.slug} for s in skills],
                education=[e.model_dump() for e in nlp.education],
                experience=[e.model_dump() for e in nlp.experience],
                projects=[p.model_dump() for p in nlp.projects],
                certifications=[c.model_dump() for c in nlp.certifications],
                total_experience_months=nlp.total_experience_months,
                top_k=5,
            )
            rec_latencies.append((time.perf_counter() - t0) * 1000.0)
            ranked_slugs = [r.career_slug for r in recs]
            relevant = {slug for slug, rel in sample.gold_career_relevance.items() if rel >= 2.0}
            p_at_3.append(precision_at_k(ranked_slugs, relevant, 3))
            r_at_3.append(recall_at_k(ranked_slugs, relevant, 3))
            ndcg_3.append(ndcg_at_k(ranked_slugs, sample.gold_career_relevance, 3))
            categories = {r.career_category for r in recs[:3]}
            div_3.append(len(categories) / 3.0)

        results["3_and_4_career_recommendation"] = {
            "status": "measured_tfidf_skill_edu_exp",
            "embedding_models_available": _has_pkg("sentence_transformers"),
            "precision_at_3": round(sum(p_at_3) / len(p_at_3), 4),
            "recall_at_3": round(sum(r_at_3) / len(r_at_3), 4),
            "ndcg_at_3": round(sum(ndcg_3) / len(ndcg_3), 4),
            "category_diversity_at_3": round(sum(div_3) / len(div_3), 4),
            "latency_p50_ms": percentile(rec_latencies, 50),
            "latency_p95_ms": percentile(rec_latencies, 95),
        }
    except Exception as exc:
        results["3_and_4_career_recommendation"] = {"status": "skipped", "reason": str(exc)}

    # 5. Resume Auditing (Issue Detection + False Positives)
    try:
        from app.modules.nlp_processing.pipeline import ResumeTextPreprocessor
        from app.modules.resume_evaluation.analyzers import run_all_deterministic_audit_modules
        from app.modules.skill_extraction.service import HybridSkillExtractor

        preprocessor = ResumeTextPreprocessor()
        skill_ext = HybridSkillExtractor()
        audit_scores: list[dict[str, float]] = []
        false_positive_violations = 0

        for sample in LABELED_RESUMES:
            nlp = preprocessor.process(sample.text)
            skills = await skill_ext.extract_skills(nlp.cleaned_text, sentences=nlp.sentences)
            issues = run_all_deterministic_audit_modules(
                raw_text=sample.text,
                nlp=nlp,
                extracted_skills=[{"skill_name": s.canonical_name, "category": s.category.value} for s in skills],
            )
            found_cats = {i.issue_category.value for i in issues}
            if sample.expected_audit_categories:
                audit_scores.append(precision_recall_f1(found_cats, sample.expected_audit_categories))
            for forbidden in sample.expected_no_false_positive_categories:
                if forbidden in found_cats:
                    false_positive_violations += 1

        results["5_resume_auditing"] = {
            "status": "measured_deterministic_nlp",
            "flawed_sample_precision": audit_scores[0]["precision"] if audit_scores else None,
            "flawed_sample_recall": audit_scores[0]["recall"] if audit_scores else None,
            "flawed_sample_f1": audit_scores[0]["f1"] if audit_scores else None,
            "false_positive_guard_violations": false_positive_violations,
        }
    except Exception as exc:
        results["5_resume_auditing"] = {"status": "skipped", "reason": str(exc)}

    # 6. Agent Coordinator Routing & Tool Selection Accuracy
    try:
        from app.modules.agents.coordinator import _classify_intent

        intent_hits = 0
        agent_f1s: list[float] = []
        route_latencies: list[float] = []
        for q in LABELED_AGENT_QUERIES:
            t0 = time.perf_counter()
            intent, agents, _ = _classify_intent(q.query)
            route_latencies.append((time.perf_counter() - t0) * 1000.0)
            if intent == q.expected_intent:
                intent_hits += 1
            agent_f1s.append(precision_recall_f1(agents, q.expected_agents)["f1"])

        results["6_agent_routing"] = {
            "status": "measured",
            "queries": len(LABELED_AGENT_QUERIES),
            "intent_accuracy": round(intent_hits / len(LABELED_AGENT_QUERIES), 4),
            "avg_agent_selection_f1": round(sum(agent_f1s) / len(agent_f1s), 4),
            "latency_p50_ms": percentile(route_latencies, 50),
        }
    except Exception as exc:
        results["6_agent_routing"] = {"status": "skipped", "reason": str(exc)}

    return results


async def main() -> None:
    deps = evaluate_dependencies()
    report: dict[str, Any] = {
        "python_version": sys.version.split()[0],
        "available_dependencies": deps,
        "cache_benchmark": evaluate_cache_and_concurrency(),
    }
    report["components"] = await evaluate_full_backend_components()
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
