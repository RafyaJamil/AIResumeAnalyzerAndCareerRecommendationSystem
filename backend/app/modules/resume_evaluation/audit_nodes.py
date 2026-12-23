"""LangGraph state and nodes for the contextual Resume Audit Agent."""

from __future__ import annotations

import json
import math
from typing import Any, TypedDict
from uuid import UUID

from app.core.constants import AuditIssueCategory, IssueSeverity
from app.core.exceptions import ServiceNotConfiguredError
from app.core.logging import get_logger
from app.modules.llm.interfaces import LLMClient
from app.modules.llm.schemas import LLMMessage
from app.modules.nlp_processing.schemas import ProcessedResumeText
from app.modules.resume_evaluation.analyzers import run_all_deterministic_audit_modules
from app.modules.resume_evaluation.schemas import AuditIssue, ExplainableResumeScore
from app.modules.resume_evaluation.scoring import compute_explainable_score
from app.modules.vector_search.interfaces import EmbeddingProvider

logger = get_logger(__name__)

_GENERIC_EXPLANATION_PHRASES = {
    "improve your project description.",
    "improve your experience description.",
    "remove this information.",
    "fix grammar.",
    "needs improvement.",
}


class ResumeAuditState(TypedDict, total=False):
    resume_id: UUID
    user_id: UUID
    raw_text: str
    nlp_profile: dict[str, Any]
    extracted_skills: list[dict[str, Any]]
    target_role_hint: str | None
    require_llm: bool
    deterministic_issues: list[dict[str, Any]]
    semantic_issues: list[dict[str, Any]]
    llm_issues: list[dict[str, Any]]
    merged_issues: list[dict[str, Any]]
    strengths: list[str]
    weaknesses: list[str]
    explainable_score: dict[str, Any]
    llm_used: bool
    llm_model: str | None
    quality_passed: bool
    errors: list[str]


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na > 0 and nb > 0 else 0.0


async def deterministic_nlp_audit_node(state: ResumeAuditState) -> ResumeAuditState:
    nlp = ProcessedResumeText.model_validate(state["nlp_profile"])
    issues = run_all_deterministic_audit_modules(
        raw_text=state["raw_text"],
        nlp=nlp,
        extracted_skills=state.get("extracted_skills", []),
        target_role_hint=state.get("target_role_hint"),
    )
    return {
        **state,
        "deterministic_issues": [i.model_dump(mode="json") for i in issues],
    }


def make_semantic_audit_node(embedding_provider: EmbeddingProvider | None):
    """Build node using Sentence Transformers to detect semantic bullet redundancy."""

    async def semantic_audit_node(state: ResumeAuditState) -> ResumeAuditState:
        if embedding_provider is None:
            return {**state, "semantic_issues": []}

        nlp = ProcessedResumeText.model_validate(state["nlp_profile"])
        bullets = [h for exp in nlp.experience for h in exp.highlights]
        if len(bullets) < 2:
            return {**state, "semantic_issues": []}

        try:
            vectors = embedding_provider.embed_texts(bullets)
        except Exception as exc:
            logger.warning("semantic_audit_skipped", error=str(exc))
            return {**state, "semantic_issues": []}

        semantic_issues: list[dict[str, Any]] = []
        for i in range(len(bullets)):
            for j in range(i + 1, len(bullets)):
                sim = _cosine(vectors[i], vectors[j])
                if sim >= 0.86:
                    issue = AuditIssue(
                        section_name="Work Experience",
                        original_text=bullets[j][:260],
                        issue_category=AuditIssueCategory.REDUNDANCY,
                        severity=IssueSeverity.WARNING,
                        explanation=(
                            f"Semantic similarity ({round(sim, 2)}) indicates this bullet conveys nearly the same "
                            f"information as '{bullets[i][:90]}...', reducing informational diversity."
                        ),
                        recommended_improvement="Differentiate this bullet by highlighting a distinct technical constraint, architecture choice, or business metric.",
                        suggested_rewrite=f"Focus on a unique outcome or scale metric distinct from: {bullets[i][:100]}",
                        confidence_score=round(min(0.95, sim), 2),
                        source_module=f"semantic:{embedding_provider.model_name}",
                    )
                    semantic_issues.append(issue.model_dump(mode="json"))
                    break
        return {**state, "semantic_issues": semantic_issues}

    return semantic_audit_node


def make_llm_contextual_audit_node(llm_client: LLMClient | None):
    """Build node invoking the provider-agnostic LLM for contextual audit & rewrites."""

    async def llm_contextual_audit_node(state: ResumeAuditState) -> ResumeAuditState:
        if llm_client is None:
            if state.get("require_llm"):
                raise ServiceNotConfiguredError("LLM client is required but not configured.")
            return {**state, "llm_issues": [], "llm_used": False, "llm_model": None}

        system_prompt = (
            "You are an expert technical resume auditor. Analyze the resume text and extracted profile "
            "across grammar, formatting, completeness, summary, experience, projects, skills relevance, "
            "education, redundancy, irrelevant details, missing info, weak verbs, and measurable impact. "
            "NEVER give generic feedback like 'Improve your project description'. Always explain WHY an "
            "issue matters and provide a concrete rewritten version. Return strict JSON with keys: "
            "'issues' (list of objects with section_name, original_text, issue_category, severity, "
            "explanation, recommended_improvement, suggested_rewrite, confidence_score), 'strengths' (list[str]), "
            "and 'weaknesses' (list[str]). Valid issue_category values: "
            + ", ".join(c.value for c in AuditIssueCategory)
            + ". Valid severity values: critical, warning, info."
        )
        user_payload = {
            "target_role_hint": state.get("target_role_hint"),
            "extracted_skills": [s.get("skill_name") for s in state.get("extracted_skills", [])][:25],
            "preliminary_findings_count": len(state.get("deterministic_issues", [])),
            "resume_text": state["raw_text"][:7000],
        }

        try:
            response = await llm_client.complete(
                [
                    LLMMessage(role="system", content=system_prompt),
                    LLMMessage(role="user", content=json.dumps(user_payload)),
                ],
                temperature=0.2,
                json_mode=True,
            )
            parsed = json.loads(response.content)
        except ServiceNotConfiguredError:
            if state.get("require_llm"):
                raise
            return {**state, "llm_issues": [], "llm_used": False, "llm_model": None}
        except Exception as exc:
            logger.warning("llm_contextual_audit_failed", error=str(exc))
            if state.get("require_llm"):
                raise
            errors = list(state.get("errors", []))
            errors.append(f"LLM contextual audit skipped: {exc}")
            return {**state, "llm_issues": [], "llm_used": False, "llm_model": None, "errors": errors}

        validated_issues: list[dict[str, Any]] = []
        for raw_item in parsed.get("issues", []):
            try:
                issue = AuditIssue(
                    section_name=str(raw_item["section_name"]),
                    original_text=str(raw_item["original_text"]),
                    issue_category=AuditIssueCategory(str(raw_item["issue_category"])),
                    severity=IssueSeverity(str(raw_item["severity"]).lower()),
                    explanation=str(raw_item["explanation"]),
                    recommended_improvement=str(raw_item["recommended_improvement"]),
                    suggested_rewrite=str(raw_item["suggested_rewrite"]),
                    confidence_score=float(raw_item.get("confidence_score", 0.82)),
                    source_module=f"llm:{response.model}",
                )
                validated_issues.append(issue.model_dump(mode="json"))
            except Exception:
                continue

        return {
            **state,
            "llm_issues": validated_issues,
            "strengths": [str(s) for s in parsed.get("strengths", [])][:8],
            "weaknesses": [str(w) for w in parsed.get("weaknesses", [])][:8],
            "llm_used": True,
            "llm_model": response.model,
        }

    return llm_contextual_audit_node


async def explainable_scoring_node(state: ResumeAuditState) -> ResumeAuditState:
    all_raw = [
        *state.get("deterministic_issues", []),
        *state.get("semantic_issues", []),
        *state.get("llm_issues", []),
    ]
    # Deduplicate by (issue_category, normalized original_text[:80]) keeping highest confidence
    dedup: dict[tuple[str, str], AuditIssue] = {}
    for raw in all_raw:
        issue = AuditIssue.model_validate(raw)
        if issue.explanation.strip().lower() in _GENERIC_EXPLANATION_PHRASES or len(issue.explanation.strip()) < 25:
            continue
        key = (issue.issue_category.value, issue.original_text.strip().lower()[:80])
        existing = dedup.get(key)
        if existing is None or issue.confidence_score > existing.confidence_score:
            dedup[key] = issue

    merged = sorted(
        dedup.values(),
        key=lambda i: (
            0 if i.severity == IssueSeverity.CRITICAL else (1 if i.severity == IssueSeverity.WARNING else 2),
            -i.confidence_score,
        ),
    )

    nlp = ProcessedResumeText.model_validate(state["nlp_profile"])
    score = compute_explainable_score(
        nlp=nlp,
        issues=merged,
        extracted_skills_count=len(state.get("extracted_skills", [])),
    )

    strengths = list(state.get("strengths", []))
    if not strengths:
        if score.completeness.score >= 80:
            strengths.append("Core resume sections are clearly structured and easy to navigate.")
        if score.achievement_descriptions.score >= 75:
            strengths.append("Strong use of quantitative metrics to substantiate impact.")
        if len(state.get("extracted_skills", [])) >= 6:
            strengths.append("Broad technical skill coverage backed by taxonomy normalization.")

    weaknesses = list(state.get("weaknesses", []))
    if not weaknesses:
        for issue in merged[:4]:
            weaknesses.append(f"[{issue.section_name}] {issue.explanation}")

    return {
        **state,
        "merged_issues": [i.model_dump(mode="json") for i in merged],
        "explainable_score": score.model_dump(mode="json"),
        "strengths": strengths,
        "weaknesses": weaknesses,
        "quality_passed": True,
    }


async def regenerate_rewrite_with_llm_or_rule(
    *,
    llm_client: LLMClient | None,
    section_name: str,
    original_text: str,
    explanation: str,
    previous_rewrite: str,
    user_feedback: str | None = None,
    version_number: int = 2,
) -> tuple[str, str]:
    """Generate an alternative rewrite for HITL 'request_another_version'."""
    if llm_client is not None:
        try:
            prompt = (
                "Produce an alternative, concrete resume rewrite addressing the issue and user feedback. "
                "Return strict JSON: {\"suggested_rewrite\": \"...\"}."
            )
            payload = {
                "section_name": section_name,
                "original_text": original_text,
                "issue_explanation": explanation,
                "previous_rewrite": previous_rewrite,
                "user_feedback": user_feedback or "Provide a clearer, impact-oriented alternative.",
                "version_number": version_number,
            }
            resp = await llm_client.complete(
                [
                    LLMMessage(role="system", content=prompt),
                    LLMMessage(role="user", content=json.dumps(payload)),
                ],
                temperature=0.5,
                json_mode=True,
            )
            data = json.loads(resp.content)
            candidate = str(data.get("suggested_rewrite", "")).strip()
            if candidate and candidate != previous_rewrite:
                return candidate, f"llm:{resp.model}"
        except Exception as exc:
            logger.warning("hitl_rewrite_llm_fallback", error=str(exc))

    # Deterministic alternative phrasing when LLM is unavailable
    feedback_note = f" (Tailored to feedback: {user_feedback.strip()})" if user_feedback else ""
    alt = (
        f"[v{version_number} Alternative] Spearheaded {original_text.lstrip('- ').strip().rstrip('.')} "
        f"— quantify scope, architecture decision, and measurable outcome{feedback_note}."
    )
    return alt, "deterministic_fallback"
