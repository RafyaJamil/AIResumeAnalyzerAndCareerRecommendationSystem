"""Reusable LangGraph workflow for the Resume Audit Agent."""

from __future__ import annotations

from typing import Any

from langgraph.graph import END, START, StateGraph

from app.modules.llm.interfaces import LLMClient
from app.modules.resume_evaluation.audit_nodes import (
    ResumeAuditState,
    deterministic_nlp_audit_node,
    explainable_scoring_node,
    make_llm_contextual_audit_node,
    make_semantic_audit_node,
)
from app.modules.vector_search.interfaces import EmbeddingProvider


def build_resume_audit_graph(
    *,
    llm_client: LLMClient | None = None,
    embedding_provider: EmbeddingProvider | None = None,
    checkpointer: Any | None = None,
) -> Any:
    """Compile a reusable LangGraph StateGraph for multi-stage resume auditing."""
    graph = StateGraph(ResumeAuditState)

    graph.add_node("deterministic_nlp_audit", deterministic_nlp_audit_node)
    graph.add_node("semantic_audit", make_semantic_audit_node(embedding_provider))
    graph.add_node("llm_contextual_audit", make_llm_contextual_audit_node(llm_client))
    graph.add_node("explainable_scoring", explainable_scoring_node)

    graph.add_edge(START, "deterministic_nlp_audit")
    graph.add_edge("deterministic_nlp_audit", "semantic_audit")
    graph.add_edge("semantic_audit", "llm_contextual_audit")
    graph.add_edge("llm_contextual_audit", "explainable_scoring")
    graph.add_edge("explainable_scoring", END)

    return graph.compile(checkpointer=checkpointer)
