"""API integration, database metadata, auth/RBAC, rate-limit, and E2E journey tests."""

from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.deps import (
    get_assistant_service,
    get_auth_service,
    get_career_service,
    get_current_user,
    get_evaluation_service,
    get_learning_plan_service,
    get_resume_service,
    get_skill_gap_service,
)
from app.core.config import Settings
from app.core.constants import (
    AuditIssueCategory,
    IssueSeverity,
    MessageRole,
    MilestoneStatus,
    ResumeFileFormat,
    ResumeProcessingStatus,
    SkillCategory,
    SuggestionDecisionStatus,
    UserRole,
)
import app.db.models  # noqa: F401 - register all ORM models on Base.metadata
from app.core.rate_limit import RateLimitMiddleware
from app.db.base import Base
from app.main import create_app


def test_database_metadata_contains_all_normalized_tables() -> None:
    tables = set(Base.metadata.tables.keys())
    expected = {
        "users",
        "refresh_tokens",
        "resumes",
        "resume_versions",
        "resume_profiles",
        "skills",
        "resume_skills",
        "career_roles",
        "career_skills",
        "resume_analysis",
        "resume_audit_suggestions",
        "career_recommendations",
        "skill_gap_analysis",
        "learning_plans",
        "learning_milestones",
        "learning_resources",
        "learning_progress",
        "conversation_sessions",
        "conversation_messages",
        "agent_executions",
        "embeddings",
        "background_jobs",
    }
    assert expected.issubset(tables)


def test_rate_limit_middleware_enforces_429() -> None:
    mini_app = FastAPI()
    settings = Settings(
        app_env="development",
        rate_limit_enabled=True,
        rate_limit_per_minute=2,
        jwt_secret_key="test-only-signing-key-with-more-than-32-chars",  # type: ignore[arg-type]
        database_url="postgresql+asyncpg://u:p@localhost:5432/db",
    )
    mini_app.add_middleware(RateLimitMiddleware, settings=settings)

    @mini_app.get("/ping")
    async def ping() -> dict[str, str]:
        return {"ok": "true"}

    client = TestClient(mini_app)
    assert client.get("/ping").status_code == 200
    assert client.get("/ping").status_code == 200
    blocked = client.get("/ping")
    assert blocked.status_code == 429
    assert "Retry-After" in blocked.headers


def test_auth_rejects_unauthenticated_protected_endpoints(test_settings: Settings) -> None:
    from app.db.session import get_session_factory

    app = create_app(test_settings)
    with TestClient(app) as client:
        # Lifespan startup initializes the session factory; auth still rejects missing tokens with 401.
        assert get_session_factory() is not None
        assert client.get("/api/v1/auth/me").status_code == 401
        assert client.get("/api/v1/resumes").status_code == 401
        assert client.get("/api/v1/learning-plans").status_code == 401


def test_full_end_to_end_user_journey_api_integration(test_settings: Settings) -> None:
    """Verify every endpoint in the 11-step user journey works together end-to-end."""
    app = create_app(test_settings)
    now = datetime.now(UTC)
    user_id = uuid4()
    resume_id = uuid4()
    version_id = uuid4()
    role_id = uuid4()
    analysis_id = uuid4()
    suggestion_id = uuid4()
    gap_id = uuid4()
    plan_id = uuid4()
    milestone_id = uuid4()
    session_id = uuid4()

    fake_user = SimpleNamespace(
        id=user_id,
        email="jane@example.com",
        full_name="Jane Doe",
        role=UserRole.USER.value,
        is_active=True,
        is_verified=False,
        created_at=now,
    )

    class _FakeAuthService:
        async def register(self, payload):
            return {
                "access_token": "acc-token",
                "refresh_token": "ref-token-1234567890",
                "token_type": "bearer",
                "expires_at": now,
                "user": fake_user,
            }

        async def login(self, payload):
            return await self.register(payload)

        async def update_profile(self, user, payload):
            user.full_name = payload.full_name
            return user

        async def change_password(self, user, payload):
            return None

    class _FakeResumeService:
        async def register_upload(self, **kwargs):
            return {
                "resume_id": resume_id,
                "version_id": version_id,
                "job_id": None,
                "status": ResumeProcessingStatus.UPLOADED,
                "message": "Uploaded",
            }

        async def process_resume(self, **kwargs):
            return {
                "resume_id": resume_id,
                "processing_status": ResumeProcessingStatus.READY,
                "summary": "Backend & AI Engineer",
                "education": [],
                "experience": [],
                "projects": [],
                "certifications": [],
                "contact_metadata": {},
                "extracted_entities": {},
                "skills": [
                    {
                        "skill_id": uuid4(),
                        "skill_name": "Python",
                        "slug": "python",
                        "category": SkillCategory.PROGRAMMING_LANGUAGE,
                        "confidence_score": 0.95,
                        "proficiency_estimate": 0.85,
                        "extraction_source": "hybrid",
                        "evidence": "Built Python APIs",
                    }
                ],
                "embeddings_stored": 3,
            }

        async def list_resumes(self, *args, **kwargs):
            return [
                SimpleNamespace(
                    id=resume_id,
                    user_id=user_id,
                    title="AI Resume",
                    target_role_hint="AI Engineer",
                    original_filename="resume.pdf",
                    file_format=ResumeFileFormat.PDF,
                    file_size_bytes=2048,
                    processing_status=ResumeProcessingStatus.READY,
                    current_version_number=1,
                    uploaded_at=now,
                    updated_at=now,
                    versions=[],
                )
            ]

    class _FakeEvalService:
        async def run_audit(self, **kwargs):
            return SimpleNamespace(
                id=analysis_id,
                resume_id=resume_id,
                resume_version_id=version_id,
                overall_score=81.5,
                ats_score=85.0,
                clarity_score=82.0,
                impact_score=76.0,
                formatting_score=88.0,
                strengths=["Clear Python stack"],
                weaknesses=["Add metrics to project bullets"],
                improvement_suggestions=[],
                diagnostics=[],
                score_breakdown={},
                score_limitations=["Not a universal hiring score."],
                model_metadata={},
                audit_suggestions=[
                    SimpleNamespace(
                        id=suggestion_id,
                        analysis_id=analysis_id,
                        section_name="Projects",
                        original_text="Built chatbot.",
                        issue_category=AuditIssueCategory.PROJECT_DESCRIPTION,
                        severity=IssueSeverity.WARNING,
                        explanation="Missing measurable impact.",
                        recommended_improvement="Add user or latency metric.",
                        suggested_rewrite="Built LangGraph chatbot serving 1k users.",
                        confidence_score=0.9,
                        decision_status=SuggestionDecisionStatus.PENDING,
                        user_edited_text=None,
                        user_feedback=None,
                        rewrite_version=1,
                        reviewed_at=None,
                        created_at=now,
                    )
                ],
                created_at=now,
            )

        async def review_suggestion(self, **kwargs):
            return SimpleNamespace(
                id=suggestion_id,
                analysis_id=analysis_id,
                section_name="Projects",
                original_text="Built chatbot.",
                issue_category=AuditIssueCategory.PROJECT_DESCRIPTION,
                severity=IssueSeverity.WARNING,
                explanation="Missing measurable impact.",
                recommended_improvement="Add user or latency metric.",
                suggested_rewrite="Built LangGraph chatbot serving 1k users.",
                confidence_score=0.9,
                decision_status=SuggestionDecisionStatus.ACCEPTED,
                user_edited_text=None,
                user_feedback=None,
                rewrite_version=1,
                reviewed_at=now,
                created_at=now,
            )

    class _FakeCareerService:
        async def generate_recommendations(self, **kwargs):
            return [
                {
                    "career_role_id": role_id,
                    "career_slug": "ai-engineer",
                    "career_title": "AI Engineer",
                    "career_category": "Artificial Intelligence",
                    "onet_code": "15-2051.00",
                    "esco_uri": "http://data.europa.eu/esco/occupation/ai-engineer",
                    "match_percentage": 84.0,
                    "matching_skills": ["Python"],
                    "missing_skills": ["LangGraph"],
                    "relevant_projects": ["Chatbot"],
                    "why_this_career_suits_you": "Strong Python foundation.",
                    "possible_challenges": ["Learn LangGraph"],
                    "recommended_next_steps": ["Build agentic RAG app"],
                    "score_breakdown": {"skill_overlap": 80.0},
                }
            ]

    class _FakeSkillGapService:
        async def analyze(self, **kwargs):
            return SimpleNamespace(
                id=gap_id,
                resume_id=resume_id,
                career_role_id=role_id,
                readiness_score=72.0,
                existing_skills=[{"skill_name": "Python", "classification": "strongly_demonstrated"}],
                weak_skills=[],
                missing_skills=[{"skill_name": "LangGraph", "priority_rank": 1}],
                gap_summary={"career_title": "AI Engineer", "skill_coverage_percentage": 60.0},
            )

    class _FakeLearningPlanService:
        async def generate(self, **kwargs):
            return SimpleNamespace(
                id=plan_id,
                career_role_id=role_id,
                skill_gap_analysis_id=gap_id,
                title="AI Engineer Personalized Roadmap (10 hrs/week)",
                roadmap={"phases": []},
                estimated_total_weeks=4,
                hours_per_week=10,
                created_at=now,
                milestones=[
                    SimpleNamespace(
                        id=milestone_id,
                        sequence_order=1,
                        title="Week 1: LangGraph",
                        description="Build stateful agent",
                        target_skills=["LangGraph"],
                        estimated_hours=10,
                    )
                ],
                progress_summary={
                    "completed_milestones": 0,
                    "pending_milestones": 1,
                    "total_milestones": 1,
                    "progress_percentage": 0.0,
                    "skill_completion_status": {"LangGraph": "not_started"},
                },
            )

        def to_response(self, plan):
            return plan

        async def update_milestone_progress(self, **kwargs):
            return SimpleNamespace(
                id=uuid4(),
                learning_plan_id=plan_id,
                milestone_id=milestone_id,
                resource_id=None,
                status=MilestoneStatus.COMPLETED,
                progress_percent=100.0,
                notes="Done",
            )

    class _FakeAssistantService:
        async def send_message(self, **kwargs):
            return SimpleNamespace(
                id=uuid4(),
                session_id=session_id,
                role=MessageRole.ASSISTANT,
                content="Based on your resume, AI Engineer is an 84% match.",
                metadata_json={"agents_invoked": ["career_discovery"]},
                created_at=now,
            )

    app.dependency_overrides[get_current_user] = lambda: fake_user
    app.dependency_overrides[get_auth_service] = lambda: _FakeAuthService()
    app.dependency_overrides[get_resume_service] = lambda: _FakeResumeService()
    app.dependency_overrides[get_evaluation_service] = lambda: _FakeEvalService()
    app.dependency_overrides[get_career_service] = lambda: _FakeCareerService()
    app.dependency_overrides[get_skill_gap_service] = lambda: _FakeSkillGapService()
    app.dependency_overrides[get_learning_plan_service] = lambda: _FakeLearningPlanService()
    app.dependency_overrides[get_assistant_service] = lambda: _FakeAssistantService()

    client = TestClient(app)

    # 1. Register & Login
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "jane@example.com", "full_name": "Jane Doe", "password": "StrongPassword123"},
    )
    assert reg.status_code == 201
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "jane@example.com", "password": "StrongPassword123"},
    )
    assert login.status_code == 200

    # 2. Profile Update & Password Change
    assert client.patch("/api/v1/auth/me", json={"full_name": "Jane E. Doe"}).status_code == 200
    assert (
        client.post(
            "/api/v1/auth/change-password",
            json={"current_password": "StrongPassword123", "new_password": "NewStrongPassword123"},
        ).status_code
        == 204
    )

    # 3. Resume Upload & Extraction
    upload = client.post(
        "/api/v1/resumes",
        data={"title": "AI Resume"},
        files={"file": ("resume.pdf", b"%PDF-1.4\nSample", "application/pdf")},
    )
    assert upload.status_code == 201
    proc = client.post(f"/api/v1/resumes/{resume_id}/process")
    assert proc.status_code == 200
    assert proc.json()["embeddings_stored"] == 3

    # 4. Resume Analysis & HITL Suggestion Decision
    audit = client.post(f"/api/v1/analysis/resumes/{resume_id}", json={})
    assert audit.status_code == 201
    assert audit.json()["overall_score"] == 81.5
    decision = client.patch(
        f"/api/v1/analysis/suggestions/{suggestion_id}/decision",
        json={"action": "accept"},
    )
    assert decision.status_code == 200
    assert decision.json()["decision_status"] == "accepted"

    # 5. Career Recommendations
    recs = client.post("/api/v1/careers/recommendations", json={"resume_id": str(resume_id)})
    assert recs.status_code == 200
    assert recs.json()[0]["career_title"] == "AI Engineer"

    # 6. Skill Gap Analysis
    gap = client.post(
        "/api/v1/skill-gaps/analyze",
        json={"resume_id": str(resume_id), "career_role_id": str(role_id)},
    )
    assert gap.status_code == 200
    assert gap.json()["readiness_score"] == 72.0

    # 7. Learning Roadmap & Progress Tracking
    plan = client.post(
        "/api/v1/learning-plans",
        json={"career_role_id": str(role_id), "resume_id": str(resume_id), "hours_per_week": 10},
    )
    assert plan.status_code == 200
    prog = client.patch(
        f"/api/v1/learning-plans/{plan_id}/milestones/{milestone_id}",
        json={"status": "completed", "progress_percent": 100.0},
    )
    assert prog.status_code == 200
    assert prog.json()["status"] == "completed"

    # 8. Conversational AI Career Assistant
    chat = client.post(
        f"/api/v1/assistant/sessions/{session_id}/messages",
        json={"content": "Which career should I choose?", "user_approved": False},
    )
    assert chat.status_code == 200
    assert "AI Engineer" in chat.json()["content"]
