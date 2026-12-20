"""Conditional routing rules for the LangGraph career orchestration workflow."""

from __future__ import annotations

from app.modules.agents.state import CareerAgentState

MAX_QUALITY_RETRIES = 1


def route_by_mode(state: CareerAgentState) -> str:
    """Route incoming execution to the appropriate workflow branch."""
    mode = state.get("mode", "career_qa")
    if mode == "full_analysis":
        return "document_and_nlp"
    if mode == "skill_gap_only":
        return "skill_gap"
    if mode == "roadmap_only":
        return "learning_plan"
    return "context_retriever"


def route_after_quality_check(state: CareerAgentState) -> str:
    """Retry roadmap generation at most once when grounding validation fails."""
    if state.get("quality_passed", True):
        return "synthesize"
    if state.get("retry_count", 0) >= MAX_QUALITY_RETRIES:
        return "synthesize"
    return "learning_plan"
