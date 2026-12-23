"""LangGraph Skill Gap Analysis Agent classifying, prioritizing, and explaining gaps."""

from __future__ import annotations

import json
from typing import Any, TypedDict
from uuid import UUID

from langgraph.graph import END, START, StateGraph

from app.core.constants import SkillImportance
from app.core.logging import get_logger
from app.modules.llm.interfaces import LLMClient
from app.modules.llm.schemas import LLMMessage
from app.modules.skill_extraction.taxonomy import SkillTaxonomy
from app.modules.skill_gap.proficiency import (
    SKILL_LEARNING_METADATA,
    SKILL_PREREQUISITES,
    compute_learning_priority_score,
    cosine_similarity,
    estimate_skill_proficiency_from_evidence,
    get_career_market_skill_frequency,
)
from app.modules.skill_gap.schemas import (
    DetailedSkillGapReport,
    LearningDifficulty,
    PrioritizedSkillGapItem,
    SkillEvidenceAssessment,
)
from app.modules.vector_search.interfaces import EmbeddingProvider

logger = get_logger(__name__)

PROFICIENCY_DISCLAIMER = (
    "All proficiency scores are estimates inferred from resume evidence (projects, experience, "
    "and education) — NOT verified technical assessments or live coding evaluations."
)


class SkillGapAgentState(TypedDict, total=False):
    user_id: UUID
    resume_id: UUID
    career_role_id: UUID | None
    career_title: str
    career_description: str
    career_requirements: list[dict[str, Any]]
    user_skills: list[dict[str, Any]]
    experience: list[dict[str, Any]]
    projects: list[dict[str, Any]]
    education: list[dict[str, Any]]
    evidence_map: dict[str, dict[str, Any]]
    report: dict[str, Any]


def build_skill_gap_graph(
    *,
    embedding_provider: EmbeddingProvider | None = None,
    llm_client: LLMClient | None = None,
    checkpointer: Any | None = None,
) -> Any:
    """Compile the reusable LangGraph StateGraph for skill gap analysis."""
    taxonomy = SkillTaxonomy()
    market_freq = get_career_market_skill_frequency()

    async def assess_evidence_node(state: SkillGapAgentState) -> SkillGapAgentState:
        evidence_map: dict[str, dict[str, Any]] = {}
        experience = state.get("experience", [])
        projects = state.get("projects", [])
        education = state.get("education", [])

        for raw_skill in state.get("user_skills", []):
            raw_name = str(raw_skill.get("skill_name", "")).strip()
            raw_slug = str(raw_skill.get("slug", "")).strip().lower()
            resolved = taxonomy.resolve(raw_name) or (taxonomy.get_by_slug(raw_slug) if raw_slug else None)

            canonical_slug = resolved.slug if resolved else raw_slug
            canonical_name = resolved.canonical_name if resolved else raw_name
            aliases = list(resolved.aliases) if resolved else [raw_name.lower()]
            if not canonical_slug:
                continue

            prof, sources, basis = estimate_skill_proficiency_from_evidence(
                skill_name=canonical_name,
                skill_aliases=aliases,
                experience=experience,
                projects=projects,
                education=education,
                fallback_confidence=float(raw_skill.get("confidence_score", 0.5)),
            )
            existing = evidence_map.get(canonical_slug)
            if existing is None or prof > existing["estimated_proficiency"]:
                evidence_map[canonical_slug] = {
                    "skill_slug": canonical_slug,
                    "skill_name": canonical_name,
                    "estimated_proficiency": prof,
                    "evidence_sources": sources,
                    "proficiency_basis": basis,
                    "matched_via": "taxonomy_synonym" if resolved and raw_name.lower() != canonical_name.lower() else "exact",
                }
        return {**state, "evidence_map": evidence_map}

    async def classify_and_prioritize_node(state: SkillGapAgentState) -> SkillGapAgentState:
        evidence_map = state.get("evidence_map", {})
        requirements = state.get("career_requirements", [])
        career_title = state.get("career_title", "Target Career")

        # Optional semantic similarity for equivalent/adjacent skills
        user_names = [v["skill_name"] for v in evidence_map.values()]
        user_vecs: list[list[float]] = []
        if embedding_provider is not None and user_names:
            try:
                user_vecs = embedding_provider.embed_texts(user_names)
            except Exception as exc:
                logger.warning("skill_gap_semantic_skipped", error=str(exc))

        already_possessed: list[SkillEvidenceAssessment] = []
        strongly_demonstrated: list[SkillEvidenceAssessment] = []
        partially_demonstrated: list[SkillEvidenceAssessment] = []
        optional_additional: list[SkillEvidenceAssessment] = []
        gap_candidates: list[tuple[float, PrioritizedSkillGapItem]] = []
        critical_gaps: list[str] = []

        req_slugs: set[str] = set()
        total_weight = 0.0
        achieved_weight = 0.0
        covered_count = 0

        for req in requirements:
            slug = str(req["skill_slug"]).lower()
            name = str(req["skill_name"])
            importance = SkillImportance(str(req.get("importance", SkillImportance.REQUIRED.value)))
            weight = float(req.get("weight", 1.0))
            target_prof = float(req.get("target_proficiency", 0.7))
            req_slugs.add(slug)

            total_weight += weight
            match = evidence_map.get(slug)
            matched_via = match["matched_via"] if match else "none"
            sem_familiarity = 0.0

            # Semantic equivalence fallback if exact/synonym didn't match
            if match is None and user_vecs and embedding_provider is not None:
                try:
                    req_vec = embedding_provider.embed_query(name)
                    best_idx, best_sim = max(
                        ((i, cosine_similarity(req_vec, uv)) for i, uv in enumerate(user_vecs)),
                        key=lambda pair: pair[1],
                    )
                    sem_familiarity = best_sim
                    if best_sim >= 0.82:
                        equiv_slug = list(evidence_map.keys())[best_idx]
                        equiv = evidence_map[equiv_slug]
                        match = {
                            **equiv,
                            "estimated_proficiency": round(equiv["estimated_proficiency"] * 0.85, 2),
                            "matched_via": f"semantic_equivalent:{equiv['skill_name']}",
                        }
                        matched_via = match["matched_via"]
                except Exception:
                    pass

            if match is not None:
                est_prof = float(match["estimated_proficiency"])
                coverage_ratio = min(1.0, est_prof / max(target_prof, 1e-6))
                achieved_weight += weight * coverage_ratio
                covered_count += 1

                if est_prof >= target_prof:
                    classification = "strongly_demonstrated"
                else:
                    classification = "partially_demonstrated"

                assessment = SkillEvidenceAssessment(
                    skill_slug=slug,
                    skill_name=name,
                    classification=classification,
                    importance=importance,
                    estimated_proficiency=est_prof,
                    target_proficiency=target_prof,
                    is_verified_assessment=False,
                    proficiency_basis=match["proficiency_basis"],
                    evidence_sources=match["evidence_sources"],
                    matched_via=matched_via,
                )
                already_possessed.append(assessment)
                if classification == "strongly_demonstrated":
                    strongly_demonstrated.append(assessment)
                else:
                    partially_demonstrated.append(assessment)
                    # Underdeveloped skills also enter learning priority
                    prereqs = list(SKILL_PREREQUISITES.get(slug, ()))
                    prereqs_met = all(p in evidence_map for p in prereqs)
                    diff, hours = SKILL_LEARNING_METADATA.get(slug, ("intermediate", 20))
                    freq = market_freq.get(slug, 1)
                    prio_score = compute_learning_priority_score(
                        importance=importance,
                        market_frequency=freq,
                        prerequisites_met=prereqs_met,
                        difficulty=diff,
                        gap_magnitude=max(0.0, target_prof - est_prof),
                        semantic_familiarity=1.0,
                    )
                    gap_candidates.append(
                        (
                            prio_score,
                            PrioritizedSkillGapItem(
                                priority_rank=1,
                                priority_score=prio_score,
                                skill_slug=slug,
                                skill_name=name,
                                importance=importance,
                                status="partially_demonstrated",
                                estimated_proficiency=est_prof,
                                target_proficiency=target_prof,
                                why_it_matters=(
                                    f"{name} is {importance.value} for {career_title}; your resume shows "
                                    f"partial evidence ({est_prof:.0%} vs {target_prof:.0%} target). "
                                    f"Deepening production proof will close this gap."
                                ),
                                prerequisites=prereqs,
                                prerequisites_met=prereqs_met,
                                market_frequency_count=freq,
                                estimated_difficulty=diff,
                                estimated_hours=max(8, round(hours * (target_prof - est_prof))),
                            ),
                        )
                    )
                if importance == SkillImportance.BONUS:
                    optional_additional.append(
                        assessment.model_copy(update={"classification": "optional_additional"})
                    )
            else:
                # Missing skill
                prereqs = list(SKILL_PREREQUISITES.get(slug, ()))
                prereqs_met = all(p in evidence_map for p in prereqs)
                diff, hours = SKILL_LEARNING_METADATA.get(slug, ("intermediate", 25))
                freq = market_freq.get(slug, 1)
                prio_score = compute_learning_priority_score(
                    importance=importance,
                    market_frequency=freq,
                    prerequisites_met=prereqs_met,
                    difficulty=diff,
                    gap_magnitude=target_prof,
                    semantic_familiarity=sem_familiarity,
                )
                if importance == SkillImportance.REQUIRED:
                    critical_gaps.append(name)

                prereq_note = (
                    "Prerequisites are already met in your profile."
                    if prereqs_met or not prereqs
                    else f"Builds on prerequisite(s): {', '.join(prereqs)}."
                )
                gap_candidates.append(
                    (
                        prio_score,
                        PrioritizedSkillGapItem(
                            priority_rank=1,
                            priority_score=prio_score,
                            skill_slug=slug,
                            skill_name=name,
                            importance=importance,
                            status="missing",
                            estimated_proficiency=0.0,
                            target_proficiency=target_prof,
                            why_it_matters=(
                                f"{name} is {importance.value} for {career_title} (required/preferred in {freq} "
                                f"career tracks). {prereq_note}"
                            ),
                            prerequisites=prereqs,
                            prerequisites_met=prereqs_met,
                            market_frequency_count=freq,
                            estimated_difficulty=diff,
                            estimated_hours=hours,
                        ),
                    )
                )

        # User's extra skills not in target requirements count as optional_additional
        for slug, ev in evidence_map.items():
            if slug not in req_slugs:
                optional_additional.append(
                    SkillEvidenceAssessment(
                        skill_slug=slug,
                        skill_name=ev["skill_name"],
                        classification="optional_additional",
                        importance=SkillImportance.BONUS,
                        estimated_proficiency=ev["estimated_proficiency"],
                        target_proficiency=0.5,
                        is_verified_assessment=False,
                        proficiency_basis=ev["proficiency_basis"],
                        evidence_sources=ev["evidence_sources"],
                        matched_via=ev["matched_via"],
                    )
                )

        gap_candidates.sort(key=lambda pair: pair[0], reverse=True)
        prioritized: list[PrioritizedSkillGapItem] = []
        for idx, (_, item) in enumerate(gap_candidates, start=1):
            prioritized.append(item.model_copy(update={"priority_rank": idx}))

        missing_only = [p for p in prioritized if p.status == "missing"]
        coverage_pct = round((covered_count / len(requirements)) * 100.0, 2) if requirements else 0.0
        readiness_pct = round((achieved_weight / total_weight) * 100.0, 2) if total_weight > 0 else 0.0
        total_hours = sum(p.estimated_hours for p in prioritized)

        overall_diff: LearningDifficulty = "beginner"
        if any(p.estimated_difficulty == "advanced" for p in prioritized[:4]) or total_hours > 120:
            overall_diff = "advanced"
        elif any(p.estimated_difficulty == "intermediate" for p in prioritized[:4]) or total_hours > 45:
            overall_diff = "intermediate"

        report = DetailedSkillGapReport(
            career_role_id=state.get("career_role_id"),
            career_title=career_title,
            skill_coverage_percentage=coverage_pct,
            readiness_score=readiness_pct,
            already_possessed_skills=already_possessed,
            strongly_demonstrated_skills=strongly_demonstrated,
            partially_demonstrated_skills=partially_demonstrated,
            missing_skills=missing_only,
            optional_additional_skills=optional_additional,
            critical_skill_gaps=critical_gaps,
            recommended_learning_priority=prioritized,
            estimated_learning_difficulty=overall_diff,
            estimated_total_learning_hours=total_hours,
            proficiency_disclaimer=PROFICIENCY_DISCLAIMER,
        )
        return {**state, "report": report.model_dump(mode="json")}

    async def explainability_synthesis_node(state: SkillGapAgentState) -> SkillGapAgentState:
        if llm_client is None:
            return state
        report = DetailedSkillGapReport.model_validate(state["report"])
        if not report.recommended_learning_priority:
            return state

        prompt = (
            "Refine 'why_it_matters' for each missing/underdeveloped skill for the target career. "
            "Be specific and practical. Return strict JSON: {\"explanations\": {\"<skill_slug>\": \"...\"}}."
        )
        payload = {
            "career_title": report.career_title,
            "existing_skills": [s.skill_name for s in report.already_possessed_skills],
            "gaps": [
                {"slug": g.skill_slug, "name": g.skill_name, "importance": g.importance.value}
                for g in report.recommended_learning_priority[:8]
            ],
        }
        try:
            resp = await llm_client.complete(
                [
                    LLMMessage(role="system", content=prompt),
                    LLMMessage(role="user", content=json.dumps(payload)),
                ],
                temperature=0.2,
                json_mode=True,
            )
            explanations = json.loads(resp.content).get("explanations", {})
            updated_prio = []
            for item in report.recommended_learning_priority:
                if item.skill_slug in explanations and str(explanations[item.skill_slug]).strip():
                    updated_prio.append(
                        item.model_copy(update={"why_it_matters": str(explanations[item.skill_slug]).strip()})
                    )
                else:
                    updated_prio.append(item)
            updated_missing = [p for p in updated_prio if p.status == "missing"]
            report = report.model_copy(
                update={
                    "recommended_learning_priority": updated_prio,
                    "missing_skills": updated_missing,
                }
            )
            return {**state, "report": report.model_dump(mode="json")}
        except Exception as exc:
            logger.warning("skill_gap_llm_synthesis_skipped", error=str(exc))
            return state

    graph = StateGraph(SkillGapAgentState)
    graph.add_node("assess_evidence", assess_evidence_node)
    graph.add_node("classify_and_prioritize", classify_and_prioritize_node)
    graph.add_node("explainability_synthesis", explainability_synthesis_node)

    graph.add_edge(START, "assess_evidence")
    graph.add_edge("assess_evidence", "classify_and_prioritize")
    graph.add_edge("classify_and_prioritize", "explainability_synthesis")
    graph.add_edge("explainability_synthesis", END)

    return graph.compile(checkpointer=checkpointer)
