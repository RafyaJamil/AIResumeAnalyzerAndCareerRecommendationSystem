"""Unit tests for the LangGraph Skill Gap Analysis Agent and evidence-based proficiency."""

from __future__ import annotations

from uuid import uuid4

from app.modules.career_recommendation.knowledge_base import CAREER_KNOWLEDGE_BASE
from app.modules.skill_gap.agent_graph import build_skill_gap_graph
from app.modules.skill_gap.proficiency import estimate_skill_proficiency_from_evidence
from app.modules.skill_gap.schemas import DetailedSkillGapReport


def test_mentioned_only_skill_is_not_assumed_mastered() -> None:
    prof, sources, basis = estimate_skill_proficiency_from_evidence(
        skill_name="Kubernetes",
        skill_aliases=["kubernetes", "k8s"],
        experience=[{"job_title": "Data Analyst", "highlights": ["Wrote SQL queries and Python ETL."]}],
        projects=[{"name": "Sales Dashboard", "description": "Built SQL reporting", "technologies": ["SQL"]}],
        education=[],
        fallback_confidence=0.9,
    )
    assert basis == "mentioned_only_no_evidence"
    assert prof <= 0.35
    assert "no project/experience proof" in sources[0].lower()


def test_evidenced_skill_receives_higher_proficiency() -> None:
    prof, sources, basis = estimate_skill_proficiency_from_evidence(
        skill_name="Python",
        skill_aliases=["python"],
        experience=[
            {
                "job_title": "Backend Engineer",
                "highlights": ["Architected Python microservices reducing latency by 35%."],
            }
        ],
        projects=[{"name": "API Gateway", "description": "Built in Python", "technologies": ["Python"]}],
        education=[],
        fallback_confidence=0.9,
    )
    assert basis == "resume_evidence_estimate"
    assert prof >= 0.7
    assert any(s.startswith("Experience:") for s in sources)


async def test_langgraph_skill_gap_agent_ml_engineer_scenario() -> None:
    ml_role = next(r for r in CAREER_KNOWLEDGE_BASE if r.slug == "machine-learning-engineer")
    requirements = [
        {
            "skill_slug": req.skill_slug,
            "skill_name": req.skill_name,
            "importance": req.importance.value,
            "weight": req.weight,
            "target_proficiency": req.target_proficiency,
        }
        for req in ml_role.skills
    ]

    graph = build_skill_gap_graph(embedding_provider=None, llm_client=None)
    state = await graph.ainvoke(
        {
            "user_id": uuid4(),
            "resume_id": uuid4(),
            "career_role_id": uuid4(),
            "career_title": ml_role.title,
            "career_description": ml_role.description,
            "career_requirements": requirements,
            "user_skills": [
                {"skill_name": "Python", "slug": "python", "confidence_score": 0.95},
                {"skill_name": "Postgres", "slug": "postgres", "confidence_score": 0.85},
                {"skill_name": "Git", "slug": "git", "confidence_score": 0.8},
                # Listed in skills section only without experience/project proof:
                {"skill_name": "Docker", "slug": "docker", "confidence_score": 0.8},
            ],
            "experience": [
                {
                    "job_title": "Software Engineer",
                    "highlights": [
                        "Designed Python backend services and optimized Postgres SQL queries by 40%."
                    ],
                }
            ],
            "projects": [
                {
                    "name": "Analytics Pipeline",
                    "description": "Built SQL and Python ETL scripts versioned in Git.",
                    "technologies": ["Python", "SQL", "Git"],
                }
            ],
            "education": [{"degree": "B.S.", "field_of_study": "Computer Science"}],
        }
    )

    report = DetailedSkillGapReport.model_validate(state["report"])
    assert report.career_title == "Machine Learning Engineer"
    assert 0.0 < report.skill_coverage_percentage < 100.0
    assert "not verified technical assessments" in report.proficiency_disclaimer.lower()

    strongly = {s.skill_name for s in report.strongly_demonstrated_skills}
    partially = {s.skill_name for s in report.partially_demonstrated_skills}
    missing = {m.skill_name for m in report.missing_skills}
    optional_extra = {o.skill_name for o in report.optional_additional_skills}

    assert "Python" in strongly
    assert "Docker" in partially  # Mentioned-only -> partially demonstrated, NOT strongly
    assert "PyTorch" in missing
    assert "Deep Learning" in missing
    assert "PostgreSQL" in optional_extra  # Synonym normalized from "Postgres"
    assert "PyTorch" in report.critical_skill_gaps

    # PyTorch prerequisites (Python) are met, whereas Deep Learning also needs ML
    pytorch_item = next(p for p in report.recommended_learning_priority if p.skill_slug == "pytorch")
    assert pytorch_item.prerequisites_met is True
    assert pytorch_item.why_it_matters
