"""Explainable 6-dimension resume scoring engine with explicit rubric limitations."""

from __future__ import annotations

import re

from app.core.constants import AuditIssueCategory, IssueSeverity, ResumeSectionType
from app.modules.nlp_processing.schemas import ProcessedResumeText
from app.modules.resume_evaluation.schemas import (
    AuditIssue,
    ExplainableResumeScore,
    ExplainableScoreDimension,
)

_METRIC_RE = re.compile(
    r"(?:\d+(?:\.\d+)?\s*%|\$\s*\d[\d,]*(?:[KMBkmb])?|\b\d+(?:\.\d+)?\s*(?:x|ms|s|hrs?|hours?|days?|users?|requests?|req/s|rps|clients?)\b|\b\d{2,}[+]?\b)",
    re.IGNORECASE,
)

DEFAULT_SCORE_LIMITATIONS: list[str] = [
    "This score evaluates structural clarity, completeness, and evidence-backed writing using an interpretable rubric; it is NOT a universal hiring score or probability of getting hired.",
    "Employer-specific ATS filters, domain seniority expectations, and cultural/role fit vary widely across organizations and are not modeled here.",
    "Automated checks cannot verify the factual truthfulness of claims, dates, or credentials.",
]


def _clamp(value: float) -> float:
    return round(max(0.0, min(100.0, value)), 2)


def compute_explainable_score(
    *,
    nlp: ProcessedResumeText,
    issues: list[AuditIssue],
    extracted_skills_count: int,
) -> ExplainableResumeScore:
    """Compute a transparent weighted rubric score across 6 explainable dimensions."""
    by_cat: dict[AuditIssueCategory, list[AuditIssue]] = {}
    for issue in issues:
        by_cat.setdefault(issue.issue_category, []).append(issue)

    def _penalty(cats: tuple[AuditIssueCategory, ...]) -> float:
        total = 0.0
        for c in cats:
            for item in by_cat.get(c, []):
                if item.severity == IssueSeverity.CRITICAL:
                    total += 16.0
                elif item.severity == IssueSeverity.WARNING:
                    total += 9.0
                else:
                    total += 4.0
        return total

    # 1. Content quality (0.20)
    content_score = _clamp(
        92.0 - _penalty((AuditIssueCategory.EXPERIENCE_DESCRIPTION, AuditIssueCategory.PROJECT_DESCRIPTION, AuditIssueCategory.EDUCATION))
    )
    content_dim = ExplainableScoreDimension(
        score=content_score,
        weight=0.20,
        rationale="Measures depth and specificity of experience, project contributions, and education details.",
    )

    # 2. Clarity (0.15)
    clarity_score = _clamp(
        94.0 - _penalty((AuditIssueCategory.GRAMMAR_AND_SPELLING, AuditIssueCategory.WEAK_VERBS_AND_VAGUENESS, AuditIssueCategory.REDUNDANCY))
    )
    clarity_dim = ExplainableScoreDimension(
        score=clarity_score,
        weight=0.15,
        rationale="Evaluates grammar, active-verb usage, conciseness, and absence of repetitive phrasing.",
    )

    # 3. Relevance (0.15)
    skill_bonus = min(10.0, extracted_skills_count * 1.0)
    relevance_score = _clamp(
        85.0 + skill_bonus - _penalty((AuditIssueCategory.SKILLS_RELEVANCE, AuditIssueCategory.IRRELEVANT_INFO, AuditIssueCategory.PROFESSIONAL_SUMMARY))
    )
    relevance_dim = ExplainableScoreDimension(
        score=relevance_score,
        weight=0.15,
        rationale="Assesses alignment between listed skills and experience/projects, and absence of irrelevant personal details.",
    )

    # 4. Completeness (0.20)
    present_types = {s.section_type for s in nlp.sections}
    core_count = sum(
        1
        for st in (
            ResumeSectionType.SUMMARY,
            ResumeSectionType.EXPERIENCE,
            ResumeSectionType.EDUCATION,
            ResumeSectionType.SKILLS,
        )
        if st in present_types
    )
    completeness_base = 40.0 + core_count * 15.0
    completeness_score = _clamp(
        completeness_base - _penalty((AuditIssueCategory.SECTION_COMPLETENESS, AuditIssueCategory.MISSING_INFO))
    )
    completeness_dim = ExplainableScoreDimension(
        score=completeness_score,
        weight=0.20,
        rationale=f"Checks presence of core sections ({core_count}/4 present) and essential contact/timeline information.",
    )

    # 5. Professional presentation (0.10)
    presentation_score = _clamp(92.0 - _penalty((AuditIssueCategory.FORMATTING,)))
    presentation_dim = ExplainableScoreDimension(
        score=presentation_score,
        weight=0.10,
        rationale="Evaluates word-count balance, bullet structure, and scannable layout formatting.",
    )

    # 6. Achievement descriptions (0.20)
    bullets = [h for exp in nlp.experience for h in exp.highlights] + [p.description for p in nlp.projects]
    if bullets:
        quantified = sum(1 for b in bullets if _METRIC_RE.search(b))
        ratio = quantified / len(bullets)
        achievement_base = 45.0 + 55.0 * ratio
    else:
        ratio = 0.0
        achievement_base = 35.0
    achievement_score = _clamp(
        achievement_base - _penalty((AuditIssueCategory.ACHIEVEMENT_AND_IMPACT,)) * 0.5
    )
    achievement_dim = ExplainableScoreDimension(
        score=achievement_score,
        weight=0.20,
        rationale=f"Reflects measurable impact density ({round(ratio * 100)}% of experience/project bullets include metrics).",
    )

    overall = round(
        content_dim.score * content_dim.weight
        + clarity_dim.score * clarity_dim.weight
        + relevance_dim.score * relevance_dim.weight
        + completeness_dim.score * completeness_dim.weight
        + presentation_dim.score * presentation_dim.weight
        + achievement_dim.score * achievement_dim.weight,
        2,
    )

    return ExplainableResumeScore(
        overall_score=overall,
        content_quality=content_dim,
        clarity=clarity_dim,
        relevance=relevance_dim,
        completeness=completeness_dim,
        professional_presentation=presentation_dim,
        achievement_descriptions=achievement_dim,
        scoring_formula=(
            "0.20*content_quality + 0.15*clarity + 0.15*relevance + "
            "0.20*completeness + 0.10*professional_presentation + 0.20*achievement_descriptions"
        ),
        limitations=list(DEFAULT_SCORE_LIMITATIONS),
    )
