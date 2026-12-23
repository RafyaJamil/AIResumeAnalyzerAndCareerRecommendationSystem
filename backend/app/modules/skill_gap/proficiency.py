"""Evidence-based proficiency estimation, prerequisite graph, and gap prioritization."""

from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any

from app.core.constants import SkillImportance
from app.modules.career_recommendation.knowledge_base import CAREER_KNOWLEDGE_BASE
from app.modules.skill_extraction.taxonomy import SkillTaxonomy
from app.modules.skill_gap.schemas import LearningDifficulty

# Prerequisite DAG (skill_slug -> prerequisite skill slugs)
SKILL_PREREQUISITES: dict[str, tuple[str, ...]] = {
    "fastapi": ("python",),
    "django": ("python",),
    "sqlalchemy": ("python", "sql"),
    "postgresql": ("sql",),
    "pytorch": ("python",),
    "ml": ("python",),
    "deep-learning": ("python", "ml"),
    "nlp": ("python", "ml"),
    "huggingface-transformers": ("python", "deep-learning", "nlp"),
    "langgraph": ("python", "llm-engineering"),
    "llm-engineering": ("python", "nlp"),
    "nextjs": ("typescript", "react"),
    "react": ("javascript",),
    "typescript": ("javascript",),
    "kubernetes": ("docker",),
    "celery": ("python", "redis"),
}

# Learning difficulty & baseline hours per skill slug
SKILL_LEARNING_METADATA: dict[str, tuple[LearningDifficulty, int]] = {
    "python": ("beginner", 30),
    "sql": ("beginner", 20),
    "git": ("beginner", 10),
    "docker": ("beginner", 18),
    "redis": ("beginner", 14),
    "communication": ("beginner", 12),
    "problem-solving": ("beginner", 15),
    "agile": ("beginner", 8),
    "fastapi": ("intermediate", 20),
    "postgresql": ("intermediate", 24),
    "typescript": ("intermediate", 22),
    "react": ("intermediate", 30),
    "nextjs": ("intermediate", 24),
    "celery": ("intermediate", 16),
    "ci-cd": ("intermediate", 20),
    "aws": ("intermediate", 35),
    "gcp": ("intermediate", 32),
    "azure": ("intermediate", 32),
    "ml": ("intermediate", 45),
    "nlp": ("intermediate", 36),
    "spacy": ("intermediate", 18),
    "rest-api-design": ("intermediate", 20),
    "linux": ("intermediate", 25),
    "kubernetes": ("advanced", 45),
    "pytorch": ("advanced", 40),
    "deep-learning": ("advanced", 50),
    "huggingface-transformers": ("advanced", 35),
    "llm-engineering": ("advanced", 35),
    "langgraph": ("advanced", 28),
    "network-security": ("advanced", 45),
}

_IMPACT_RE = re.compile(r"\b(?:architected|designed|built|production|led|deployed|optimized|scaled|\d+%)\b", re.IGNORECASE)


def get_career_market_skill_frequency() -> Counter[str]:
    """Count how many canonical career roles require or prefer each skill."""
    counts: Counter[str] = Counter()
    for role in CAREER_KNOWLEDGE_BASE:
        for req in role.skills:
            counts[req.skill_slug] += 1
    return counts


def estimate_skill_proficiency_from_evidence(
    *,
    skill_name: str,
    skill_aliases: list[str],
    experience: list[dict[str, Any]],
    projects: list[dict[str, Any]],
    education: list[dict[str, Any]],
    fallback_confidence: float = 0.5,
) -> tuple[float, list[str], str]:
    """Estimate proficiency from actual experience/project/education evidence, never raw mentions alone."""
    search_terms = [skill_name.lower(), *(a.lower() for a in skill_aliases)]

    def _matches(text: str) -> bool:
        low = text.lower()
        return any(
            re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", low)
            for term in search_terms
            if term
        )

    evidence_sources: list[str] = []
    exp_hits = 0
    exp_impact_hits = 0
    for exp in experience:
        blob = f"{exp.get('job_title', '')} {' '.join(exp.get('highlights', []))} {exp.get('evidence', '')}"
        if _matches(blob):
            exp_hits += 1
            if _IMPACT_RE.search(blob):
                exp_impact_hits += 1
            evidence_sources.append(f"Experience: {exp.get('job_title') or 'Role'}")

    proj_hits = 0
    for proj in projects:
        blob = f"{proj.get('name', '')} {proj.get('description', '')} {' '.join(proj.get('technologies', []))}"
        if _matches(blob):
            proj_hits += 1
            evidence_sources.append(f"Project: {proj.get('name') or 'Project'}")

    edu_hits = 0
    for edu in education:
        blob = f"{edu.get('degree', '')} {edu.get('field_of_study', '')} {edu.get('evidence', '')}"
        if _matches(blob):
            edu_hits += 1
            evidence_sources.append(f"Education: {edu.get('institution') or 'Degree'}")

    # Do NOT assume mastery just because a skill name appears in the Skills section.
    if exp_hits == 0 and proj_hits == 0 and edu_hits == 0:
        capped = round(min(0.32, max(0.20, fallback_confidence * 0.35)), 2)
        return capped, ["Skills section mention only (no project/experience proof)"], "mentioned_only_no_evidence"

    score = 0.35
    score += min(0.35, exp_hits * 0.18 + exp_impact_hits * 0.10)
    score += min(0.20, proj_hits * 0.14)
    score += min(0.10, edu_hits * 0.10)
    return round(min(0.95, score), 2), evidence_sources[:4], "resume_evidence_estimate"


def compute_learning_priority_score(
    *,
    importance: SkillImportance,
    market_frequency: int,
    prerequisites_met: bool,
    difficulty: LearningDifficulty,
    gap_magnitude: float,
    semantic_familiarity: float = 0.0,
) -> float:
    """Prioritize missing/underdeveloped skills across importance, market demand, prereqs, and difficulty."""
    imp_score = {
        SkillImportance.REQUIRED: 1.0,
        SkillImportance.PREFERRED: 0.65,
        SkillImportance.BONUS: 0.35,
    }[importance]
    freq_norm = min(1.0, market_frequency / 8.0)
    prereq_bonus = 1.0 if prerequisites_met else 0.4
    diff_ease = {"beginner": 1.0, "intermediate": 0.72, "advanced": 0.48}[difficulty]

    weighted = (
        0.38 * imp_score
        + 0.20 * freq_norm
        + 0.18 * prereq_bonus
        + 0.12 * diff_ease
        + 0.07 * min(1.0, gap_magnitude)
        + 0.05 * min(1.0, semantic_familiarity)
    )
    return round(weighted * 100.0, 2)


def cosine_similarity(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return max(0.0, min(1.0, dot / (na * nb))) if na > 0 and nb > 0 else 0.0
