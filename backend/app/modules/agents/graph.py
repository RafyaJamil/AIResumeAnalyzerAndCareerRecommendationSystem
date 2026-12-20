"""Factory assembling the LangGraph StateGraph for resume analysis & career coaching."""

from __future__ import annotations

from typing import Any

from langgraph.graph import END, START, StateGraph

from app.modules.agents.nodes import (
    career_assistant_node,
    context_retriever_node,
    document_and_nlp_node,
    embedding_and_match_node,
    intent_router_node,
    learning_plan_node,
    ner_and_skills_node,
    quality_check_node,
    resume_evaluation_node,
    skill_gap_node,
    synthesize_node,
)
from app.modules.agents.routing import route_after_quality_check, route_by_mode
from app.modules.agents.state import CareerAgentState


def build_career_agent_graph(checkpointer: Any | None = None) -> Any:
    """Build and compile the multi-step LangGraph career assistant workflow."""
    graph = StateGraph(CareerAgentState)

    graph.add_node("intent_router", intent_router_node)
    graph.add_node("document_and_nlp", document_and_nlp_node)
    graph.add_node("ner_and_skills", ner_and_skills_node)
    graph.add_node("resume_evaluation", resume_evaluation_node)
    graph.add_node("embedding_and_match", embedding_and_match_node)
    graph.add_node("skill_gap", skill_gap_node)
    graph.add_node("learning_plan", learning_plan_node)
    graph.add_node("quality_check", quality_check_node)
    graph.add_node("context_retriever", context_retriever_node)
    graph.add_node("career_assistant", career_assistant_node)
    graph.add_node("synthesize", synthesize_node)

    graph.add_edge(START, "intent_router")
    graph.add_conditional_edges(
        "intent_router",
        route_by_mode,
        {
            "document_and_nlp": "document_and_nlp",
            "skill_gap": "skill_gap",
            "learning_plan": "learning_plan",
            "context_retriever": "context_retriever",
        },
    )

    graph.add_edge("document_and_nlp", "ner_and_skills")
    graph.add_edge("ner_and_skills", "resume_evaluation")
    graph.add_edge("resume_evaluation", "embedding_and_match")
    graph.add_edge("embedding_and_match", "skill_gap")
    graph.add_edge("skill_gap", "learning_plan")
    graph.add_edge("learning_plan", "quality_check")
    graph.add_conditional_edges(
        "quality_check",
        route_after_quality_check,
        {
            "learning_plan": "learning_plan",
            "synthesize": "synthesize",
        },
    )

    graph.add_edge("context_retriever", "career_assistant")
    graph.add_edge("career_assistant", "synthesize")
    graph.add_edge("synthesize", END)

    return graph.compile(checkpointer=checkpointer)
