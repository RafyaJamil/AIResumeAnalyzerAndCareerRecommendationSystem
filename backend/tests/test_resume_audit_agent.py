"""Unit tests for the LangGraph Resume Audit Agent, 13 analyzers, scoring, and HITL rewrites."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from uuid import uuid4

from app.core.constants import AuditIssueCategory
from app.modules.llm.schemas import LLMCompletionResponse, LLMMessage
from app.modules.nlp_processing.pipeline import ResumeTextPreprocessor
from app.modules.resume_evaluation.analyzers import run_all_deterministic_audit_modules
from app.modules.resume_evaluation.audit_graph import build_resume_audit_graph
from app.modules.resume_evaluation.audit_nodes import regenerate_rewrite_with_llm_or_rule
from app.modules.resume_evaluation.schemas import AuditIssue, ExplainableResumeScore
from app.modules.resume_evaluation.scoring import compute_explainable_score

FLAWED_RESUME_TEXT = """
John Smith
Marital Status: Married | Age: 29 | 123 Main Street
References available upon request.

Professional Summary
I am a hardworking team player seeking a challenging role where I can grow my career.

Work Experience
Backend Developer | Beta Corp | 2021 - 2024
- Responsible for building the the backend APIs and various microservices.
- Worked on database queries and helped with deployment tasks.
- Worked on internal dashboards for clients.
- Worked on data ingestion scripts.

Projects
E-Commerce Platform | React, Node.js, PostgreSQL
- Used React, Node.js, and PostgreSQL for this web application.

Education
B.S. in Computer Science | State University
High School Diploma | Central High School | 2013 - 2017

Skills
Python, FastAPI, Docker, Kubernetes, Redis, AWS
"""


class _StubLLMClient:
    async def complete(
        self,
        messages: list[LLMMessage],
        *,
        temperature: float | None = None,
        max_tokens: int | None = None,
        json_mode: bool = False,
    ) -> LLMCompletionResponse:
        if "alternative" in messages[0].content.lower():
            return LLMCompletionResponse(
                content=json.dumps(
                    {
                        "suggested_rewrite": (
                            "Architected an e-commerce platform in React, Node.js, and PostgreSQL "
                            "supporting 5,000+ daily orders and reducing checkout latency by 32%."
                        )
                    }
                ),
                model="stub-llm",
            )
        return LLMCompletionResponse(
            content=json.dumps(
                {
                    "issues": [
                        {
                            "section_name": "Projects",
                            "original_text": "Used React, Node.js, and PostgreSQL for this web application.",
                            "issue_category": "project_description",
                            "severity": "warning",
                            "explanation": (
                                "Your project description explains the technology used but does not "
                                "communicate your individual contribution or measurable outcome."
                            ),
                            "recommended_improvement": "State what you built and quantify latency, scale, or user impact.",
                            "suggested_rewrite": (
                                "Engineered a full-stack e-commerce platform with React, Node.js, and PostgreSQL, "
                                "handling 2,000+ daily sessions with sub-150ms API response times."
                            ),
                            "confidence_score": 0.93,
                        }
                    ],
                    "strengths": ["Includes clear university degree and core backend technologies."],
                    "weaknesses": ["Experience and project bullets lack measurable outcomes."],
                }
            ),
            model="stub-llm",
        )


def test_deterministic_analyzers_cover_key_audit_categories() -> None:
    nlp = ResumeTextPreprocessor(reference_date=datetime(2026, 12, 1, tzinfo=UTC)).process(
        FLAWED_RESUME_TEXT
    )
    skills = [
        {"skill_name": "Python", "category": "programming_language"},
        {"skill_name": "FastAPI", "category": "framework"},
        {"skill_name": "Docker", "category": "cloud_and_devops"},
        {"skill_name": "Kubernetes", "category": "cloud_and_devops"},
        {"skill_name": "Redis", "category": "database"},
        {"skill_name": "AWS", "category": "cloud_and_devops"},
    ]
    issues = run_all_deterministic_audit_modules(
        raw_text=FLAWED_RESUME_TEXT,
        nlp=nlp,
        extracted_skills=skills,
        target_role_hint="Backend Engineer",
    )
    categories = {i.issue_category for i in issues}

    assert AuditIssueCategory.GRAMMAR_AND_SPELLING in categories
    assert AuditIssueCategory.PROFESSIONAL_SUMMARY in categories
    assert AuditIssueCategory.PROJECT_DESCRIPTION in categories
    assert AuditIssueCategory.SKILLS_RELEVANCE in categories
    assert AuditIssueCategory.EDUCATION in categories
    assert AuditIssueCategory.REDUNDANCY in categories
    assert AuditIssueCategory.IRRELEVANT_INFO in categories
    assert AuditIssueCategory.MISSING_INFO in categories
    assert AuditIssueCategory.WEAK_VERBS_AND_VAGUENESS in categories
    assert AuditIssueCategory.ACHIEVEMENT_AND_IMPACT in categories

    for issue in issues:
        assert len(issue.explanation) >= 25
        assert issue.recommended_improvement
        assert issue.suggested_rewrite
        assert 0.0 <= issue.confidence_score <= 1.0


def test_explainable_scoring_returns_dimensions_and_limitations() -> None:
    nlp = ResumeTextPreprocessor().process(FLAWED_RESUME_TEXT)
    issues = run_all_deterministic_audit_modules(
        raw_text=FLAWED_RESUME_TEXT,
        nlp=nlp,
        extracted_skills=[],
    )
    score = compute_explainable_score(nlp=nlp, issues=issues, extracted_skills_count=6)
    assert 0.0 <= score.overall_score <= 100.0
    assert score.scoring_formula
    assert len(score.limitations) >= 2
    assert any("not a universal hiring score" in lim.lower() for lim in score.limitations)


async def test_langgraph_resume_audit_workflow_end_to_end() -> None:
    nlp = ResumeTextPreprocessor().process(FLAWED_RESUME_TEXT)
    graph = build_resume_audit_graph(llm_client=_StubLLMClient(), embedding_provider=None)
    final_state = await graph.ainvoke(
        {
            "resume_id": uuid4(),
            "user_id": uuid4(),
            "raw_text": FLAWED_RESUME_TEXT,
            "nlp_profile": nlp.model_dump(mode="json"),
            "extracted_skills": [{"skill_name": "Python", "category": "programming_language"}],
            "target_role_hint": "Backend Engineer",
            "require_llm": True,
            "errors": [],
        }
    )

    assert final_state["quality_passed"] is True
    assert final_state["llm_used"] is True
    assert final_state["llm_model"] == "stub-llm"
    merged = [AuditIssue.model_validate(x) for x in final_state["merged_issues"]]
    assert len(merged) >= 5
    score = ExplainableResumeScore.model_validate(final_state["explainable_score"])
    assert 0.0 <= score.overall_score <= 100.0


async def test_hitl_regenerate_another_version() -> None:
    new_rewrite, source = await regenerate_rewrite_with_llm_or_rule(
        llm_client=_StubLLMClient(),
        section_name="Projects",
        original_text="Used React, Node.js, and PostgreSQL for this web application.",
        explanation="Does not communicate contribution or outcome.",
        previous_rewrite="Built a web app with React.",
        user_feedback="Emphasize latency and daily order scale",
        version_number=2,
    )
    assert source == "llm:stub-llm"
    assert "32%" in new_rewrite


def test_education_audit_detects_consecutive_high_school_without_blank_line() -> None:
    resume_text = (
        "Jane Doe\njane@example.com\n\n"
        "Education\n"
        "M.S. in Computer Science | Georgia Institute of Technology | 2020 - 2022\n"
        "High School Diploma | Oakridge High School | 2012 - 2016\n"
    )
    nlp = ResumeTextPreprocessor().process(resume_text)
    assert len(nlp.education) == 2
    issues = run_all_deterministic_audit_modules(
        raw_text=resume_text,
        nlp=nlp,
        extracted_skills=[],
    )
    edu_issues = [i for i in issues if i.issue_category == AuditIssueCategory.EDUCATION]
    assert len(edu_issues) == 1
    assert "high school" in edu_issues[0].explanation.lower()
