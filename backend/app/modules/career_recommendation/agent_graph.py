"""LangGraph Career Discovery Agent supporting hybrid recommendations and grounded Q&A."""

from __future__ import annotations

import json
from typing import Any, Literal, TypedDict
from uuid import UUID

from langgraph.graph import END, START, StateGraph

from app.core.logging import get_logger
from app.modules.career_recommendation.engine import HybridCareerRecommendationEngine
from app.modules.career_recommendation.knowledge_base import CAREER_KNOWLEDGE_BASE
from app.modules.career_recommendation.schemas import CareerRecommendationItem
from app.modules.llm.interfaces import LLMClient
from app.modules.llm.schemas import LLMMessage

logger = get_logger(__name__)


class CareerDiscoveryState(TypedDict, total=False):
    mode: Literal["recommend", "qa"]
    user_id: UUID
    resume_id: UUID
    raw_text: str
    user_skills: list[dict[str, Any]]
    education: list[dict[str, Any]]
    experience: list[dict[str, Any]]
    projects: list[dict[str, Any]]
    certifications: list[dict[str, Any]]
    total_experience_months: int
    user_interests: list[str]
    preferred_career_goals: list[str]
    role_id_map: dict[str, UUID]
    top_k: int
    question: str | None
    all_ranked_careers: list[dict[str, Any]]
    recommendations: list[dict[str, Any]]
    qa_answer: str | None
    referenced_careers: list[str]
    evidence_used: list[str]
    llm_used: bool


def _route_mode(state: CareerDiscoveryState) -> str:
    return "career_qa" if state.get("mode") == "qa" else "enrich_recommendations"


def build_career_discovery_graph(
    *,
    engine: HybridCareerRecommendationEngine,
    llm_client: LLMClient | None = None,
    checkpointer: Any | None = None,
) -> Any:
    """Compile the reusable LangGraph StateGraph for career discovery and interactive Q&A."""

    async def retrieve_and_rank_node(state: CareerDiscoveryState) -> CareerDiscoveryState:
        # Compute scores across all KB roles so both recommendations & Q&A have full evidence.
        ranked = engine.recommend(
            raw_text=state.get("raw_text", ""),
            user_skills=state.get("user_skills", []),
            education=state.get("education", []),
            experience=state.get("experience", []),
            projects=state.get("projects", []),
            certifications=state.get("certifications", []),
            total_experience_months=state.get("total_experience_months", 0),
            user_interests=state.get("user_interests", []),
            preferred_career_goals=state.get("preferred_career_goals", []),
            role_id_map=state.get("role_id_map"),
            top_k=len(CAREER_KNOWLEDGE_BASE),
        )
        top_k = state.get("top_k", 5)
        serialized_all = [item.model_dump(mode="json") for item in ranked]
        return {
            **state,
            "all_ranked_careers": serialized_all,
            "recommendations": serialized_all[:top_k],
        }

    async def enrich_recommendations_node(state: CareerDiscoveryState) -> CareerDiscoveryState:
        if llm_client is None:
            return {**state, "llm_used": False}

        recs = [CareerRecommendationItem.model_validate(r) for r in state.get("recommendations", [])]
        if not recs:
            return {**state, "llm_used": False}

        prompt = (
            "You are a Career Discovery Advisor. Refine the 'why_this_career_suits_you' field for each "
            "recommended career using ONLY the provided user skills, projects, and experience evidence. "
            "Return strict JSON: {\"rationales\": {\"<career_slug>\": \"...\"}}."
        )
        payload = {
            "user_skills": [s.get("skill_name") for s in state.get("user_skills", [])][:20],
            "projects": [p.get("name") for p in state.get("projects", [])][:8],
            "experience_months": state.get("total_experience_months", 0),
            "careers": [
                {
                    "slug": r.career_slug,
                    "title": r.career_title,
                    "match_percentage": r.match_percentage,
                    "matching_skills": r.matching_skills,
                    "missing_skills": r.missing_skills,
                }
                for r in recs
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
            rationales = json.loads(resp.content).get("rationales", {})
            for rec in recs:
                if rec.career_slug in rationales and str(rationales[rec.career_slug]).strip():
                    rec.why_this_career_suits_you = str(rationales[rec.career_slug]).strip()
            return {
                **state,
                "recommendations": [r.model_dump(mode="json") for r in recs],
                "llm_used": True,
            }
        except Exception as exc:
            logger.warning("career_llm_enrichment_skipped", error=str(exc))
            return {**state, "llm_used": False}

    async def career_qa_node(state: CareerDiscoveryState) -> CareerDiscoveryState:
        question = (state.get("question") or "").strip()
        q_low = question.lower()
        all_careers = [
            CareerRecommendationItem.model_validate(c)
            for c in state.get("all_ranked_careers", [])
        ]

        # Retrieve careers explicitly mentioned in the question + top 3 overall matches
        mentioned = [
            c
            for c in all_careers
            if c.career_title.lower() in q_low
            or c.career_slug.replace("-", " ") in q_low
            or any(tok in q_low for tok in c.career_title.lower().split() if len(tok) > 3)
        ]
        focused = mentioned or all_careers[:3]
        referenced_titles = [c.career_title for c in focused[:4]]
        user_skill_names = [str(s.get("skill_name", "")) for s in state.get("user_skills", []) if s.get("skill_name")]
        project_names = [str(p.get("name", "")) for p in state.get("projects", []) if p.get("name")]

        evidence_used = [
            f"Extracted skills ({len(user_skill_names)}): {', '.join(user_skill_names[:10])}" if user_skill_names else "No extracted skills yet",
            f"Projects ({len(project_names)}): {', '.join(project_names[:5])}" if project_names else "No projects listed",
            f"Documented experience: {state.get('total_experience_months', 0)} months",
        ]

        if llm_client is not None:
            try:
                system_prompt = (
                    "You are an evidence-based Career Discovery Assistant. Answer the user's question "
                    "strictly grounded in their retrieved resume profile, skills, projects, and the "
                    "computed career match metrics provided. Cite specific matching skills, missing skills, "
                    "match percentages, and concrete next steps."
                )
                context_payload = {
                    "question": question,
                    "user_evidence": evidence_used,
                    "user_interests": state.get("user_interests", []),
                    "preferred_career_goals": state.get("preferred_career_goals", []),
                    "relevant_careers": [c.model_dump(mode="json") for c in focused[:4]],
                }
                resp = await llm_client.complete(
                    [
                        LLMMessage(role="system", content=system_prompt),
                        LLMMessage(role="user", content=json.dumps(context_payload)),
                    ],
                    temperature=0.25,
                )
                return {
                    **state,
                    "qa_answer": resp.content.strip(),
                    "referenced_careers": referenced_titles,
                    "evidence_used": evidence_used,
                    "llm_used": True,
                }
            except Exception as exc:
                logger.warning("career_qa_llm_fallback", error=str(exc))

        # Evidence-grounded deterministic synthesis when LLM is unconfigured
        lines: list[str] = []
        if mentioned:
            target = mentioned[0]
            lines.append(
                f"Based on your resume, your current alignment with **{target.career_title}** "
                f"(O*NET {target.onet_code}) is **{target.match_percentage}%**."
            )
            lines.append(f"- Why it fits: {target.why_this_career_suits_you}")
            if target.matching_skills:
                lines.append(f"- Matching skills from your resume: {', '.join(target.matching_skills)}")
            if target.missing_skills:
                lines.append(f"- Missing skills to close: {', '.join(target.missing_skills)}")
            if target.possible_challenges:
                lines.append(f"- Key challenge: {target.possible_challenges[0]}")
            if target.recommended_next_steps:
                lines.append(f"- Next steps: {' '.join(target.recommended_next_steps[:2])}")
        else:
            lines.append("Based on your extracted resume profile and skills, here are your strongest career matches:")
            for c in all_careers[:3]:
                lines.append(
                    f"- **{c.career_title}** ({c.match_percentage}% match): "
                    f"Matches {', '.join(c.matching_skills[:4]) or 'core background'}; "
                    f"next to learn: {', '.join(c.missing_skills[:3]) or 'deepen production systems'}."
                )

        return {
            **state,
            "qa_answer": "\n".join(lines),
            "referenced_careers": referenced_titles,
            "evidence_used": evidence_used,
            "llm_used": False,
        }

    graph = StateGraph(CareerDiscoveryState)
    graph.add_node("retrieve_and_rank", retrieve_and_rank_node)
    graph.add_node("enrich_recommendations", enrich_recommendations_node)
    graph.add_node("career_qa", career_qa_node)

    graph.add_edge(START, "retrieve_and_rank")
    graph.add_conditional_edges(
        "retrieve_and_rank",
        _route_mode,
        {
            "enrich_recommendations": "enrich_recommendations",
            "career_qa": "career_qa",
        },
    )
    graph.add_edge("enrich_recommendations", END)
    graph.add_edge("career_qa", END)

    return graph.compile(checkpointer=checkpointer)
