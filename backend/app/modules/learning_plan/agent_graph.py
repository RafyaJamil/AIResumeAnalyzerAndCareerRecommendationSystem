"""LangGraph Personalized Learning Plan Agent generating prerequisite-ordered roadmaps."""

from __future__ import annotations

import json
import math
from typing import Any, TypedDict
from uuid import UUID

from langgraph.graph import END, START, StateGraph

from app.core.constants import ResourceType
from app.core.logging import get_logger
from app.modules.learning_plan.resources_catalog import (
    CURATED_RESOURCE_URLS,
    get_curated_resources_for_skill,
)
from app.modules.learning_plan.schemas import (
    CuratedResourceRef,
    KnowledgeLevel,
    LearningPhasePlan,
    LearningStylePreference,
    WeeklyMilestonePlan,
)
from app.modules.llm.interfaces import LLMClient
from app.modules.llm.schemas import LLMMessage
from app.modules.skill_gap.proficiency import SKILL_LEARNING_METADATA, SKILL_PREREQUISITES

logger = get_logger(__name__)


class LearningPlanAgentState(TypedDict, total=False):
    user_id: UUID
    career_role_id: UUID
    career_title: str
    existing_strongly_demonstrated: list[str]
    existing_partial_skills: list[str]
    prioritized_gaps: list[dict[str, Any]]
    hours_per_week: int
    knowledge_level: KnowledgeLevel
    learning_preference: LearningStylePreference
    preferred_resource_types: list[ResourceType]
    ordered_skills: list[dict[str, Any]]
    phases: list[dict[str, Any]]
    total_weeks: int
    roadmap_summary: str
    llm_used: bool


def _topological_sort_gaps(
    gaps: list[dict[str, Any]],
    mastered_slugs: set[str],
) -> list[dict[str, Any]]:
    """Order skill gaps respecting prerequisites while skipping already-mastered skills."""
    filtered = [g for g in gaps if str(g["skill_slug"]).lower() not in mastered_slugs]
    by_slug = {str(g["skill_slug"]).lower(): g for g in filtered}
    ordered: list[dict[str, Any]] = []
    visited: set[str] = set()

    def _visit(slug: str) -> None:
        if slug in visited or slug in mastered_slugs:
            return
        visited.add(slug)
        for prereq in SKILL_PREREQUISITES.get(slug, ()):
            if prereq in by_slug:
                _visit(prereq)
        if slug in by_slug:
            ordered.append(by_slug[slug])

    for g in filtered:
        _visit(str(g["skill_slug"]).lower())
    return ordered


def _build_practical_assignment(skill_name: str, career_title: str, pref: LearningStylePreference) -> str:
    if pref == "hands_on":
        return f"Build a runnable mini-module using {skill_name} tailored to a {career_title} workflow with unit tests."
    if pref == "reading":
        return f"Read the official {skill_name} guide, summarize key design patterns, and implement one end-to-end example."
    return f"Complete a guided exercise in {skill_name} and document architecture trade-offs in a GitHub README."


def _build_checkpoint(skill_name: str) -> str:
    return (
        f"Checkpoint: Explain core concepts of {skill_name}, solve a practical debugging task without copy-pasting, "
        f"and commit working code with tests."
    )


def build_learning_plan_graph(
    *,
    llm_client: LLMClient | None = None,
    checkpointer: Any | None = None,
) -> Any:
    """Compile the reusable LangGraph StateGraph for personalized roadmap generation."""

    async def order_prerequisites_node(state: LearningPlanAgentState) -> LearningPlanAgentState:
        mastered = {s.lower() for s in state.get("existing_strongly_demonstrated", [])}
        gaps = state.get("prioritized_gaps", [])
        ordered = _topological_sort_gaps(gaps, mastered)
        return {**state, "ordered_skills": ordered}

    async def schedule_phases_and_milestones_node(
        state: LearningPlanAgentState,
    ) -> LearningPlanAgentState:
        ordered = state.get("ordered_skills", [])
        career_title = state.get("career_title", "Target Career")
        hours_per_week = max(1, int(state.get("hours_per_week", 10)))
        pref = state.get("learning_preference", "balanced")
        pref_types = state.get("preferred_resource_types", [])
        existing_strong = state.get("existing_strongly_demonstrated", [])

        if not ordered:
            phase = LearningPhasePlan(
                phase_number=1,
                title=f"{career_title} Portfolio & Interview Readiness",
                why_phase_included=(
                    "Your profile already covers the core technical skills for this role; "
                    "this phase focuses on production portfolio depth and system design."
                ),
                skills_covered=["System Design", "Portfolio Polish"],
                portfolio_project=f"End-to-end {career_title} capstone with benchmarks and architecture docs.",
                expected_outcomes=[f"Demonstrate production-level {career_title} ownership in interviews."],
                milestones=[
                    WeeklyMilestonePlan(
                        week_number=1,
                        title=f"Capstone Architecture & Benchmarking for {career_title}",
                        skills_to_acquire=["System Design"],
                        prerequisites=[],
                        recommended_resources=[],
                        practical_assignments=[
                            f"Publish a documented {career_title} capstone repository with automated tests."
                        ],
                        assessment_checkpoint="Pass a timed mock architecture & code walkthrough.",
                        expected_outcomes=["Interview-ready portfolio artifact."],
                        estimated_hours=hours_per_week,
                    )
                ],
            )
            return {
                **state,
                "phases": [phase.model_dump(mode="json")],
                "total_weeks": 1,
                "roadmap_summary": f"1-week capstone polish roadmap for {career_title} at {hours_per_week} hrs/week.",
            }

        # Group ordered skills into up to 3 phases (Foundations -> Core Specialization -> Production/Capstone)
        n = len(ordered)
        chunk_size = max(1, math.ceil(n / 3))
        phase_groups = [ordered[i : i + chunk_size] for i in range(0, n, chunk_size)]
        phase_titles = [
            "Phase 1: Core Foundations & Prerequisites",
            "Phase 2: Applied Specialization & Modeling",
            "Phase 3: Production Systems & Portfolio Integration",
        ]

        phases: list[LearningPhasePlan] = []
        current_week = 1

        for p_idx, group in enumerate(phase_groups, start=1):
            milestones: list[WeeklyMilestonePlan] = []
            phase_skills: list[str] = []
            phase_outcomes: list[str] = []

            for skill_item in group:
                slug = str(skill_item["skill_slug"]).lower()
                name = str(skill_item["skill_name"])
                phase_skills.append(name)

                _, default_hours = SKILL_LEARNING_METADATA.get(slug, ("intermediate", 20))
                est_hours = int(skill_item.get("estimated_hours", default_hours))
                weeks_for_skill = max(1, math.ceil(est_hours / hours_per_week))

                curated = get_curated_resources_for_skill(slug, preferred_types=pref_types)
                resource_refs = [
                    CuratedResourceRef(
                        title=r.title,
                        provider=r.provider,
                        url=r.resource_url,
                        resource_type=r.resource_type.value,
                        estimated_hours=r.estimated_hours,
                    )
                    for r in curated[:3]
                ]
                prereqs = [
                    p
                    for p in SKILL_PREREQUISITES.get(slug, ())
                    if p not in {s.lower() for s in existing_strong}
                ]

                for sub_week in range(weeks_for_skill):
                    week_hours = (
                        hours_per_week
                        if sub_week < weeks_for_skill - 1
                        else max(2, est_hours - hours_per_week * (weeks_for_skill - 1))
                    )
                    part_label = f" (Part {sub_week + 1}/{weeks_for_skill})" if weeks_for_skill > 1 else ""
                    milestones.append(
                        WeeklyMilestonePlan(
                            week_number=current_week,
                            title=f"{name}{part_label}",
                            skills_to_acquire=[name],
                            prerequisites=prereqs if sub_week == 0 else [name],
                            recommended_resources=resource_refs if sub_week == 0 else [],
                            practical_assignments=[_build_practical_assignment(name, career_title, pref)],
                            assessment_checkpoint=_build_checkpoint(name),
                            expected_outcomes=[f"Apply {name} in a {career_title} project context."],
                            estimated_hours=min(hours_per_week, week_hours),
                        )
                    )
                    current_week += 1

                phase_outcomes.append(f"Demonstrate practical proficiency in {name}.")

            skipped_note = (
                f" Skips already-demonstrated skills ({', '.join(existing_strong[:4])})."
                if existing_strong
                else ""
            )
            why_included = (
                f"Addresses {len(group)} prioritized gap(s) ({', '.join(phase_skills)}) required for "
                f"{career_title} in prerequisite order.{skipped_note}"
            )
            p_title = phase_titles[p_idx - 1] if p_idx <= len(phase_titles) else f"Phase {p_idx}: Mastery"
            phases.append(
                LearningPhasePlan(
                    phase_number=p_idx,
                    title=p_title,
                    why_phase_included=why_included,
                    skills_covered=phase_skills,
                    portfolio_project=(
                        f"{career_title} Phase {p_idx} Project: Integrate {', '.join(phase_skills[:3])} "
                        f"into a reproducible repository with documentation and evaluation metrics."
                    ),
                    expected_outcomes=phase_outcomes,
                    milestones=milestones,
                )
            )

        total_weeks = current_week - 1
        summary = (
            f"Personalized {total_weeks}-week roadmap for {career_title} ({hours_per_week} hrs/week, "
            f"{state.get('knowledge_level', 'intermediate')} level) covering {len(ordered)} prioritized skills."
        )
        return {
            **state,
            "phases": [p.model_dump(mode="json") for p in phases],
            "total_weeks": total_weeks,
            "roadmap_summary": summary,
        }

    async def llm_personalization_node(state: LearningPlanAgentState) -> LearningPlanAgentState:
        if llm_client is None:
            return {**state, "llm_used": False}

        phases = [LearningPhasePlan.model_validate(p) for p in state.get("phases", [])]
        if not phases:
            return {**state, "llm_used": False}

        prompt = (
            "Personalize 'why_phase_included' and 'portfolio_project' for each learning phase based on the "
            "user's existing skills and target career. Do NOT invent any URLs or certifications. "
            "Return strict JSON: {\"phases\": [{\"phase_number\": 1, \"why_phase_included\": \"...\", \"portfolio_project\": \"...\"}]}."
        )
        payload = {
            "career_title": state.get("career_title"),
            "existing_skills": state.get("existing_strongly_demonstrated", []),
            "hours_per_week": state.get("hours_per_week"),
            "phases": [
                {
                    "phase_number": p.phase_number,
                    "title": p.title,
                    "skills_covered": p.skills_covered,
                }
                for p in phases
            ],
        }
        try:
            resp = await llm_client.complete(
                [
                    LLMMessage(role="system", content=prompt),
                    LLMMessage(role="user", content=json.dumps(payload)),
                ],
                temperature=0.25,
                json_mode=True,
            )
            updates = {
                int(item["phase_number"]): item
                for item in json.loads(resp.content).get("phases", [])
                if "phase_number" in item
            }
            for phase in phases:
                if phase.phase_number in updates:
                    u = updates[phase.phase_number]
                    if str(u.get("why_phase_included", "")).strip():
                        phase.why_phase_included = str(u["why_phase_included"]).strip()
                    if str(u.get("portfolio_project", "")).strip():
                        phase.portfolio_project = str(u["portfolio_project"]).strip()
            return {
                **state,
                "phases": [p.model_dump(mode="json") for p in phases],
                "llm_used": True,
            }
        except Exception as exc:
            logger.warning("learning_plan_llm_personalization_skipped", error=str(exc))
            return {**state, "llm_used": False}

    async def quality_guardrail_node(state: LearningPlanAgentState) -> LearningPlanAgentState:
        # Ensure all resource URLs strictly belong to CURATED_RESOURCE_URLS
        phases = [LearningPhasePlan.model_validate(p) for p in state.get("phases", [])]
        for phase in phases:
            for milestone in phase.milestones:
                milestone.recommended_resources = [
                    r for r in milestone.recommended_resources if r.url in CURATED_RESOURCE_URLS
                ]
        return {**state, "phases": [p.model_dump(mode="json") for p in phases]}

    graph = StateGraph(LearningPlanAgentState)
    graph.add_node("order_prerequisites", order_prerequisites_node)
    graph.add_node("schedule_phases_and_milestones", schedule_phases_and_milestones_node)
    graph.add_node("llm_personalization", llm_personalization_node)
    graph.add_node("quality_guardrail", quality_guardrail_node)

    graph.add_edge(START, "order_prerequisites")
    graph.add_edge("order_prerequisites", "schedule_phases_and_milestones")
    graph.add_edge("schedule_phases_and_milestones", "llm_personalization")
    graph.add_edge("llm_personalization", "quality_guardrail")
    graph.add_edge("quality_guardrail", END)

    return graph.compile(checkpointer=checkpointer)
