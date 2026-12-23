"""Hybrid Career Recommendation Engine: TF-IDF, Embeddings, Cross-Encoder, Skills, Edu/Exp, ML Ranker."""

from __future__ import annotations

import math
import re
from collections import Counter
from pathlib import Path
from typing import Any, Protocol
from uuid import UUID

from app.core.constants import SkillImportance
from app.core.logging import get_logger
from app.modules.career_recommendation.knowledge_base import (
    CAREER_KNOWLEDGE_BASE,
    CareerRoleSpec,
)
from app.modules.career_recommendation.schemas import CareerRecommendationItem
from app.modules.skill_extraction.taxonomy import SkillTaxonomy
from app.modules.vector_search.interfaces import EmbeddingProvider
from app.modules.vector_search.reranker import Reranker

logger = get_logger(__name__)

_TOKEN_RE = re.compile(r"[a-z0-9+#.]+")


class MLCareerRanker(Protocol):
    """Optional ML ranker (XGBoost/LightGBM) trained on real labeled career-fit data."""

    @property
    def is_available(self) -> bool: ...

    def predict_score(self, features: dict[str, float]) -> float | None: ...


class ArtifactMLCareerRanker:
    """Loads a pre-trained XGBoost or LightGBM model artifact if provided (never trains on fake data)."""

    def __init__(self, model_path: Path | None = None) -> None:
        self._model_path = model_path
        self._model: Any | None = None
        self._loaded = False

    @property
    def is_available(self) -> bool:
        return self._model_path is not None and self._model_path.exists()

    def _load(self) -> Any | None:
        if self._loaded:
            return self._model
        self._loaded = True
        if not self.is_available:
            return None
        try:
            import joblib

            self._model = joblib.load(self._model_path)
        except Exception as exc:
            logger.warning("ml_career_ranker_load_failed", path=str(self._model_path), error=str(exc))
            self._model = None
        return self._model

    def predict_score(self, features: dict[str, float]) -> float | None:
        model = self._load()
        if model is None:
            return None
        ordered = [
            features.get("tfidf_similarity", 0.0),
            features.get("semantic_similarity", 0.0),
            features.get("cross_encoder_score", 0.0),
            features.get("skill_overlap", 0.0),
            features.get("education_relevance", 0.0),
            features.get("experience_relevance", 0.0),
        ]
        try:
            pred = model.predict([ordered])[0]
            return max(0.0, min(1.0, float(pred)))
        except Exception as exc:
            logger.warning("ml_career_ranker_predict_failed", error=str(exc))
            return None


def _tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


def _compute_tfidf_cosine(query_text: str, documents: list[str]) -> list[float]:
    """Compute TF-IDF cosine similarity between query_text and each document."""
    doc_tokens = [_tokenize(doc) for doc in documents]
    query_tokens = _tokenize(query_text)
    if not query_tokens or not doc_tokens:
        return [0.0] * len(documents)

    n_docs = len(doc_tokens)
    df: Counter[str] = Counter()
    for tokens in doc_tokens:
        df.update(set(tokens))

    def _tfidf(tokens: list[str]) -> dict[str, float]:
        tf = Counter(tokens)
        total = max(len(tokens), 1)
        return {
            tok: (cnt / total) * (math.log((1 + n_docs) / (1 + df.get(tok, 0))) + 1.0)
            for tok, cnt in tf.items()
        }

    q_vec = _tfidf(query_tokens)
    q_norm = math.sqrt(sum(v * v for v in q_vec.values()))
    if q_norm == 0.0:
        return [0.0] * len(documents)

    scores: list[float] = []
    for tokens in doc_tokens:
        d_vec = _tfidf(tokens)
        d_norm = math.sqrt(sum(v * v for v in d_vec.values()))
        if d_norm == 0.0:
            scores.append(0.0)
            continue
        dot = sum(q_vec[t] * d_vec[t] for t in q_vec if t in d_vec)
        scores.append(max(0.0, min(1.0, dot / (q_norm * d_norm))))
    return scores


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return max(0.0, min(1.0, dot / (na * nb))) if na > 0 and nb > 0 else 0.0


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, x))))


class HybridCareerRecommendationEngine:
    """Combines TF-IDF, BGE/SBERT embeddings, cross-encoder, skills, edu/exp, and optional ML ranker."""

    def __init__(
        self,
        *,
        embedding_provider: EmbeddingProvider | None = None,
        reranker: Reranker | None = None,
        ml_ranker: MLCareerRanker | None = None,
        career_specs: tuple[CareerRoleSpec, ...] = CAREER_KNOWLEDGE_BASE,
    ) -> None:
        self._embedding_provider = embedding_provider
        self._reranker = reranker
        self._ml_ranker = ml_ranker
        self._career_specs = career_specs
        self._taxonomy = SkillTaxonomy()

    def _role_document(self, spec: CareerRoleSpec) -> str:
        skills_str = ", ".join(s.skill_name for s in spec.skills)
        resp_str = " ".join(spec.typical_responsibilities)
        return f"{spec.title} ({spec.career_category}): {spec.description} Skills: {skills_str}. {resp_str}"

    def _build_user_query_text(
        self,
        *,
        raw_text: str,
        skills: list[str],
        education: list[dict[str, Any]],
        experience: list[dict[str, Any]],
        projects: list[dict[str, Any]],
        certifications: list[dict[str, Any]],
        user_interests: list[str],
        preferred_career_goals: list[str],
    ) -> str:
        parts: list[str] = []
        if preferred_career_goals:
            parts.append(f"Preferred career goals: {', '.join(preferred_career_goals)}.")
        if user_interests:
            parts.append(f"User interests: {', '.join(user_interests)}.")
        if skills:
            parts.append(f"Skills: {', '.join(skills)}.")
        for edu in education:
            parts.append(f"Education: {edu.get('degree', '')} {edu.get('field_of_study', '')} {edu.get('institution', '')}.")
        for exp in experience:
            parts.append(f"Experience: {exp.get('job_title', '')} at {exp.get('organization', '')}. {' '.join(exp.get('highlights', []))}")
        for proj in projects:
            parts.append(f"Project: {proj.get('name', '')} - {proj.get('description', '')}")
        for cert in certifications:
            parts.append(f"Certification: {cert.get('name', '')}")
        if not parts:
            parts.append(raw_text[:3000])
        return "\n".join(parts)

    def recommend(
        self,
        *,
        raw_text: str,
        user_skills: list[dict[str, Any]],
        education: list[dict[str, Any]],
        experience: list[dict[str, Any]],
        projects: list[dict[str, Any]],
        certifications: list[dict[str, Any]],
        total_experience_months: int = 0,
        user_interests: list[str] | None = None,
        preferred_career_goals: list[str] | None = None,
        role_id_map: dict[str, UUID] | None = None,
        top_k: int = 5,
    ) -> list[CareerRecommendationItem]:
        interests = user_interests or []
        goals = preferred_career_goals or []
        role_docs = [self._role_document(spec) for spec in self._career_specs]

        # Normalize user skills into canonical slugs
        user_skill_slugs: dict[str, str] = {}
        for sk in user_skills:
            slug = str(sk.get("slug", "")).lower()
            name = str(sk.get("skill_name", slug))
            if slug:
                user_skill_slugs[slug] = name
            resolved = self._taxonomy.resolve(name)
            if resolved is not None:
                user_skill_slugs[resolved.slug] = resolved.canonical_name

        user_query = self._build_user_query_text(
            raw_text=raw_text,
            skills=list(user_skill_slugs.values()),
            education=education,
            experience=experience,
            projects=projects,
            certifications=certifications,
            user_interests=interests,
            preferred_career_goals=goals,
        )

        # 1. TF-IDF lexical similarity
        tfidf_scores = _compute_tfidf_cosine(user_query, role_docs)

        # 2 & 3. Semantic embeddings + cosine similarity
        semantic_scores = [0.0] * len(self._career_specs)
        embeddings_active = False
        if self._embedding_provider is not None:
            try:
                user_vec = self._embedding_provider.embed_query(user_query[:3000])
                role_vecs = self._embedding_provider.embed_texts(role_docs)
                semantic_scores = [_cosine(user_vec, rv) for rv in role_vecs]
                embeddings_active = True
            except Exception as exc:
                logger.warning("career_semantic_embedding_skipped", error=str(exc))

        # 4. Cross-encoder reranking
        rerank_scores = [0.0] * len(self._career_specs)
        reranker_active = False
        if self._reranker is not None:
            try:
                pairs = [(user_query[:1500], doc) for doc in role_docs]
                rerank_scores = [_sigmoid(s) for s in self._reranker.score_pairs(pairs)]
                reranker_active = True
            except Exception as exc:
                logger.warning("career_cross_encoder_skipped", error=str(exc))

        recommendations: list[CareerRecommendationItem] = []
        edu_text = " ".join(
            f"{e.get('degree', '')} {e.get('field_of_study', '')} {e.get('evidence', '')}"
            for e in education
        ).lower()
        goal_text = " ".join([*interests, *goals]).lower()

        for idx, spec in enumerate(self._career_specs):
            # 5. Weighted skill matching
            total_w = sum(r.weight for r in spec.skills) or 1.0
            matched_w = 0.0
            matching_skills: list[str] = []
            missing_skills: list[str] = []
            for req in spec.skills:
                if req.skill_slug in user_skill_slugs:
                    matched_w += req.weight
                    matching_skills.append(req.skill_name)
                else:
                    missing_skills.append(req.skill_name)
            skill_overlap = matched_w / total_w

            # 6. Education & experience relevance
            edu_match = 0.4
            if any(field in edu_text for field in spec.preferred_education_fields):
                edu_match = 1.0
            elif education:
                edu_match = 0.6

            exp_ratio = (
                min(1.0, total_experience_months / max(spec.min_experience_months, 1))
                if spec.min_experience_months > 0
                else 1.0
            )
            goal_bonus = 0.08 if (spec.title.lower() in goal_text or spec.career_category.lower() in goal_text) else 0.0
            edu_exp_score = min(1.0, 0.45 * edu_match + 0.55 * exp_ratio)

            # Identify relevant user projects
            role_skill_names = {r.skill_name.lower() for r in spec.skills}
            relevant_projects: list[str] = []
            for proj in projects:
                proj_text = f"{proj.get('name', '')} {proj.get('description', '')} {' '.join(proj.get('technologies', []))}".lower()
                if any(s in proj_text for s in role_skill_names) or spec.career_category.lower() in proj_text:
                    relevant_projects.append(str(proj.get("name", "Project")))

            # Weighted hybrid combination (adapts cleanly when optional encoders/ML ranker are active)
            tfidf_s = tfidf_scores[idx]
            sem_s = semantic_scores[idx] if embeddings_active else tfidf_s
            ce_s = rerank_scores[idx] if reranker_active else sem_s

            hybrid_0_1 = (
                0.42 * skill_overlap
                + 0.14 * tfidf_s
                + 0.18 * sem_s
                + 0.12 * ce_s
                + 0.14 * edu_exp_score
                + goal_bonus
            )
            hybrid_0_1 = max(0.0, min(1.0, hybrid_0_1))

            ml_score: float | None = None
            if self._ml_ranker is not None and self._ml_ranker.is_available:
                ml_score = self._ml_ranker.predict_score(
                    {
                        "tfidf_similarity": tfidf_s,
                        "semantic_similarity": sem_s,
                        "cross_encoder_score": ce_s,
                        "skill_overlap": skill_overlap,
                        "education_relevance": edu_match,
                        "experience_relevance": exp_ratio,
                    }
                )
                if ml_score is not None:
                    hybrid_0_1 = 0.7 * hybrid_0_1 + 0.3 * ml_score

            match_pct = round(hybrid_0_1 * 100.0, 2)

            why_suits = _build_evidence_rationale(
                spec=spec,
                matching_skills=matching_skills,
                relevant_projects=relevant_projects,
                total_experience_months=total_experience_months,
                goal_matched=goal_bonus > 0,
            )
            challenges = _build_challenges(
                spec=spec,
                missing_skills=missing_skills,
                total_experience_months=total_experience_months,
            )
            next_steps = _build_next_steps(spec=spec, missing_skills=missing_skills)

            breakdown = {
                "skill_overlap": round(skill_overlap * 100.0, 2),
                "lexical_tfidf": round(tfidf_s * 100.0, 2),
                "semantic_similarity": round(sem_s * 100.0, 2),
                "cross_encoder_rerank": round(ce_s * 100.0, 2),
                "education_experience_relevance": round(edu_exp_score * 100.0, 2),
                "goal_alignment_bonus": round(goal_bonus * 100.0, 2),
            }
            if ml_score is not None:
                breakdown["ml_ranker_score"] = round(ml_score * 100.0, 2)

            recommendations.append(
                CareerRecommendationItem(
                    career_role_id=(role_id_map or {}).get(spec.slug),
                    career_slug=spec.slug,
                    career_title=spec.title,
                    career_category=spec.career_category,
                    onet_code=spec.onet_code,
                    esco_uri=spec.esco_uri,
                    match_percentage=match_pct,
                    matching_skills=matching_skills,
                    missing_skills=missing_skills,
                    relevant_projects=relevant_projects,
                    why_this_career_suits_you=why_suits,
                    possible_challenges=challenges,
                    recommended_next_steps=next_steps,
                    score_breakdown=breakdown,
                )
            )

        recommendations.sort(key=lambda r: r.match_percentage, reverse=True)
        return recommendations[:top_k]


def _build_evidence_rationale(
    *,
    spec: CareerRoleSpec,
    matching_skills: list[str],
    relevant_projects: list[str],
    total_experience_months: int,
    goal_matched: bool,
) -> str:
    parts: list[str] = []
    if matching_skills:
        parts.append(
            f"Your resume demonstrates {len(matching_skills)}/{len(spec.skills)} core {spec.title} skills "
            f"({', '.join(matching_skills[:5])})."
        )
    else:
        parts.append(f"Your background aligns conceptually with {spec.career_category} responsibilities.")
    if relevant_projects:
        parts.append(f"Relevant project evidence: {', '.join(relevant_projects[:3])}.")
    if total_experience_months > 0:
        parts.append(f"You bring ~{total_experience_months} months of documented experience.")
    if goal_matched:
        parts.append("This path directly matches your stated career interests/goals.")
    return " ".join(parts)


def _build_challenges(
    *,
    spec: CareerRoleSpec,
    missing_skills: list[str],
    total_experience_months: int,
) -> list[str]:
    challenges: list[str] = []
    required_missing = [
        r.skill_name
        for r in spec.skills
        if r.importance == SkillImportance.REQUIRED and r.skill_name in missing_skills
    ]
    if required_missing:
        challenges.append(
            f"Missing core required skills for {spec.title}: {', '.join(required_missing[:4])}."
        )
    if total_experience_months < spec.min_experience_months:
        challenges.append(
            f"Typical {spec.title} roles expect ~{spec.min_experience_months} months of experience "
            f"(resume currently evidences {total_experience_months} months)."
        )
    if not challenges:
        challenges.append(
            f"To stand out for senior {spec.title} interviews, deepen production-scale system design and measurable case studies."
        )
    return challenges


def _build_next_steps(*, spec: CareerRoleSpec, missing_skills: list[str]) -> list[str]:
    steps: list[str] = []
    if missing_skills:
        steps.append(f"Prioritize learning and building hands-on evidence in: {', '.join(missing_skills[:3])}.")
    steps.append(
        f"Build or highlight a portfolio project demonstrating {spec.typical_responsibilities[0].lower()}."
    )
    steps.append(
        f"Tailor your resume bullets to emphasize measurable outcomes relevant to {spec.title} (O*NET {spec.onet_code})."
    )
    return steps
