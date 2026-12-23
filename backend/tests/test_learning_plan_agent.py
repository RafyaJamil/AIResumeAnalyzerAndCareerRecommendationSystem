"""Unit tests for the LangGraph Personalized Learning Plan Agent and curated catalog."""

from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4

from app.core.constants import MilestoneStatus
from app.modules.learning_plan.agent_graph import build_learning_plan_graph
from app.modules.learning_plan.resources_catalog import CURATED_RESOURCE_URLS
from app.modules.learning_plan.schemas import LearningPhasePlan
from app.modules.learning_plan.service import LearningPlanService


async def test_learning_plan_skips_mastered_python_and_orders_prereqs() -> None:
    graph = build_learning_plan_graph(llm_client=None)
    state = await graph.ainvoke(
        {
            "user_id": uuid4(),
            "career_role_id": uuid4(),
            "career_title": "AI Engineer",
            "existing_strongly_demonstrated": ["python", "sql"],
            "existing_partial_skills": [],
            "prioritized_gaps": [
                {"skill_slug": "python", "skill_name": "Python", "estimated_hours": 30},
                {"skill_slug": "langgraph", "skill_name": "LangGraph", "estimated_hours": 28},
                {"skill_slug": "nlp", "skill_name": "NLP", "estimated_hours": 36},
                {"skill_slug": "llm-engineering", "skill_name": "LLM Engineering", "estimated_hours": 35},
            ],
            "hours_per_week": 10,
            "knowledge_level": "intermediate",
            "learning_preference": "hands_on",
            "preferred_resource_types": [],
        }
    )

    phases = [LearningPhasePlan.model_validate(p) for p in state["phases"]]
    assert len(phases) >= 1
    all_scheduled_skills = [
        skill
        for phase in phases
        for ms in phase.milestones
        for skill in ms.skills_to_acquire
    ]
    # Mastered Python must NOT be scheduled
    assert "Python" not in all_scheduled_skills
    # Prerequisite order: NLP -> LLM Engineering -> LangGraph
    assert all_scheduled_skills.index("NLP") < all_scheduled_skills.index("LLM Engineering")
    assert all_scheduled_skills.index("LLM Engineering") < all_scheduled_skills.index("LangGraph")

    # Every phase has rationale, portfolio project, and curated-only resource URLs
    for phase in phases:
        assert phase.why_phase_included
        assert phase.portfolio_project
        assert phase.expected_outcomes
        for ms in phase.milestones:
            assert ms.practical_assignments
            assert ms.assessment_checkpoint
            for res in ms.recommended_resources:
                assert res.url in CURATED_RESOURCE_URLS


async def test_learning_plan_scales_weeks_by_weekly_hours() -> None:
    graph = build_learning_plan_graph(llm_client=None)
    base_input = {
        "user_id": uuid4(),
        "career_role_id": uuid4(),
        "career_title": "ML Engineer",
        "existing_strongly_demonstrated": ["python"],
        "existing_partial_skills": [],
        "prioritized_gaps": [
            {"skill_slug": "ml", "skill_name": "ML", "estimated_hours": 40},
            {"skill_slug": "pytorch", "skill_name": "PyTorch", "estimated_hours": 40},
        ],
        "knowledge_level": "intermediate",
        "learning_preference": "balanced",
        "preferred_resource_types": [],
    }
    slow = await graph.ainvoke({**base_input, "hours_per_week": 5})
    fast = await graph.ainvoke({**base_input, "hours_per_week": 15})
    assert slow["total_weeks"] > fast["total_weeks"]


def test_learning_plan_progress_summary_calculation() -> None:
    m1, m2, m3 = uuid4(), uuid4(), uuid4()
    fake_plan = SimpleNamespace(
        milestones=[
            SimpleNamespace(id=m1, target_skills=["NLP"]),
            SimpleNamespace(id=m2, target_skills=["LLM Engineering"]),
            SimpleNamespace(id=m3, target_skills=["LangGraph"]),
        ],
        progress_entries=[
            SimpleNamespace(milestone_id=m1, status=MilestoneStatus.COMPLETED.value),
            SimpleNamespace(milestone_id=m2, status=MilestoneStatus.IN_PROGRESS.value),
            SimpleNamespace(milestone_id=m3, status=MilestoneStatus.NOT_STARTED.value),
        ],
    )
    svc = LearningPlanService(session=None)  # type: ignore[arg-type]
    summary = svc.build_progress_summary(fake_plan)  # type: ignore[arg-type]
    assert summary.completed_milestones == 1
    assert summary.pending_milestones == 2
    assert summary.total_milestones == 3
    assert summary.progress_percentage == 33.33
    assert summary.skill_completion_status["NLP"] == "completed"
    assert summary.skill_completion_status["LangGraph"] == "not_started"
