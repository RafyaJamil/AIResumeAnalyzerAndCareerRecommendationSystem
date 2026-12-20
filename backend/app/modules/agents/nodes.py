"""LangGraph node contracts (wired to real AI services in Phases 2–4)."""

from __future__ import annotations

from app.modules.agents.state import CareerAgentState


def _append_error(state: CareerAgentState, message: str) -> CareerAgentState:
    errors = list(state.get("errors", []))
    errors.append(message)
    return {**state, "errors": errors}


async def intent_router_node(state: CareerAgentState) -> CareerAgentState:
    """Pass-through router preparing state defaults."""
    return {
        **state,
        "errors": list(state.get("errors", [])),
        "retry_count": state.get("retry_count", 0),
    }


async def document_and_nlp_node(state: CareerAgentState) -> CareerAgentState:
    return _append_error(state, "document_and_nlp node not wired (Phase 2).")


async def ner_and_skills_node(state: CareerAgentState) -> CareerAgentState:
    return _append_error(state, "ner_and_skills node not wired (Phase 2).")


async def resume_evaluation_node(state: CareerAgentState) -> CareerAgentState:
    return _append_error(state, "resume_evaluation node not wired (Phase 3).")


async def embedding_and_match_node(state: CareerAgentState) -> CareerAgentState:
    return _append_error(state, "embedding_and_match node not wired (Phase 3).")


async def skill_gap_node(state: CareerAgentState) -> CareerAgentState:
    return _append_error(state, "skill_gap node not wired (Phase 4).")


async def learning_plan_node(state: CareerAgentState) -> CareerAgentState:
    return _append_error(state, "learning_plan node not wired (Phase 4).")


async def quality_check_node(state: CareerAgentState) -> CareerAgentState:
    # No silent pass on missing outputs; bounded retry protects token budgets.
    passed = not state.get("errors")
    return {
        **state,
        "quality_passed": passed,
        "retry_count": state.get("retry_count", 0) + (0 if passed else 1),
    }


async def context_retriever_node(state: CareerAgentState) -> CareerAgentState:
    return _append_error(state, "context_retriever node not wired (Phase 4).")


async def career_assistant_node(state: CareerAgentState) -> CareerAgentState:
    return _append_error(state, "career_assistant node not wired (Phase 4).")


async def synthesize_node(state: CareerAgentState) -> CareerAgentState:
    if state.get("errors"):
        return {**state, "final_response": None}
    return state
