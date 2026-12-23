"""Controlled, strictly typed tools for the Career Intelligence Coordinator Agent."""

from __future__ import annotations

import asyncio
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import MilestoneStatus, ResourceType
from app.core.exceptions import NotFoundError
from app.db.unit_of_work import UnitOfWork
from app.modules.agents.security import (
    detect_prompt_injection,
    require_user_approval,
    sanitize_untrusted_resume_text,
)
from app.modules.career_recommendation.knowledge_base import CAREER_KNOWLEDGE_BASE
from app.modules.career_recommendation.service import CareerRecommendationService
from app.modules.learning_plan.resources_catalog import get_curated_resources_for_skill
from app.modules.learning_plan.schemas import KnowledgeLevel, LearningStylePreference
from app.modules.learning_plan.service import LearningPlanService
from app.modules.llm.interfaces import LLMClient
from app.modules.resume_evaluation.service import ResumeEvaluationService
from app.modules.skill_gap.service import SkillGapService
from app.modules.vector_search.interfaces import EmbeddingProvider
from app.modules.vector_search.reranker import Reranker


# ---------------------------------------------------------------------------
# Typed Tool Input & Output Contracts
# ---------------------------------------------------------------------------
class RetrieveResumeInput(BaseModel):
    user_id: UUID
    resume_id: UUID | None = None


class ResumeToolOutput(BaseModel):
    resume_id: UUID
    title: str
    target_role_hint: str | None = None
    processing_status: str
    sanitized_text: str
    injection_flags: list[str] = Field(default_factory=list)


class RetrieveResumeProfileInput(BaseModel):
    user_id: UUID
    resume_id: UUID


class ResumeProfileToolOutput(BaseModel):
    resume_id: UUID
    summary: str | None = None
    education: list[dict[str, Any]] = Field(default_factory=list)
    experience: list[dict[str, Any]] = Field(default_factory=list)
    projects: list[dict[str, Any]] = Field(default_factory=list)
    certifications: list[dict[str, Any]] = Field(default_factory=list)
    skills: list[dict[str, Any]] = Field(default_factory=list)
    total_experience_months: int = 0


class AnalyzeResumeInput(BaseModel):
    user_id: UUID
    resume_id: UUID
    target_role_hint: str | None = None


class AnalyzeResumeToolOutput(BaseModel):
    analysis_id: UUID
    overall_score: float | None = None
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    top_suggestions: list[dict[str, Any]] = Field(default_factory=list)
    score_limitations: list[str] = Field(default_factory=list)


class SearchCareerRolesInput(BaseModel):
    query: str = Field(min_length=1, max_length=200)
    limit: int = Field(default=5, ge=1, le=20)


class CareerRoleMatchSummary(BaseModel):
    career_role_id: UUID | None = None
    slug: str
    title: str
    career_category: str
    description: str


class SearchCareerRolesOutput(BaseModel):
    roles: list[CareerRoleMatchSummary] = Field(default_factory=list)


class RetrieveCareerRequirementsInput(BaseModel):
    career_slug_or_title: str = Field(min_length=1, max_length=200)


class CareerRequirementsOutput(BaseModel):
    career_role_id: UUID | None = None
    slug: str
    title: str
    description: str
    required_skills: list[dict[str, Any]] = Field(default_factory=list)


class CompareUserSkillsInput(BaseModel):
    user_id: UUID
    resume_id: UUID
    career_role_ids: list[UUID] = Field(min_length=2, max_length=6)


class CompareUserSkillsOutput(BaseModel):
    comparisons: list[dict[str, Any]] = Field(default_factory=list)
    shared_missing_skills: list[str] = Field(default_factory=list)
    easiest_transition_career: str | None = None


class AnalyzeSkillGapsInput(BaseModel):
    user_id: UUID
    resume_id: UUID
    career_role_id: UUID


class AnalyzeSkillGapsOutput(BaseModel):
    report_id: UUID
    career_title: str
    readiness_score: float
    skill_coverage_percentage: float
    critical_skill_gaps: list[str] = Field(default_factory=list)
    missing_skills: list[dict[str, Any]] = Field(default_factory=list)
    existing_skills: list[dict[str, Any]] = Field(default_factory=list)
    recommended_learning_priority: list[dict[str, Any]] = Field(default_factory=list)


class GenerateLearningPlanToolInput(BaseModel):
    user_id: UUID
    career_role_id: UUID
    resume_id: UUID | None = None
    skill_gap_analysis_id: UUID | None = None
    hours_per_week: int = Field(default=10, ge=1, le=60)
    knowledge_level: KnowledgeLevel = "intermediate"
    learning_preference: LearningStylePreference = "balanced"
    user_approved: bool = False


class GenerateLearningPlanToolOutput(BaseModel):
    plan_id: UUID
    title: str
    estimated_total_weeks: int | None = None
    hours_per_week: int
    roadmap: dict[str, Any] = Field(default_factory=dict)


class RetrieveLearningResourcesInput(BaseModel):
    skill_slug: str = Field(min_length=1, max_length=120)
    preferred_types: list[ResourceType] = Field(default_factory=list)


class RetrieveLearningResourcesOutput(BaseModel):
    skill_slug: str
    resources: list[dict[str, Any]] = Field(default_factory=list)


class SaveUserProgressToolInput(BaseModel):
    user_id: UUID
    learning_plan_id: UUID
    milestone_id: UUID
    status: MilestoneStatus
    progress_percent: float = Field(default=100.0, ge=0.0, le=100.0)
    notes: str | None = None
    user_approved: bool = False


class SaveUserProgressToolOutput(BaseModel):
    progress_id: UUID
    learning_plan_id: UUID
    milestone_id: UUID | None
    status: MilestoneStatus
    progress_percent: float


# ---------------------------------------------------------------------------
# Controlled Toolbelt with Ownership Verification, Timeouts & Approval Gates
# ---------------------------------------------------------------------------
class CareerToolbelt:
    """Typed, ownership-enforced tool registry invoked exclusively by Coordinator nodes."""

    def __init__(
        self,
        session: AsyncSession,
        *,
        llm_client: LLMClient | None = None,
        embedding_provider: EmbeddingProvider | None = None,
        reranker: Reranker | None = None,
        tool_timeout_seconds: float = 30.0,
    ) -> None:
        self._session = session
        self._llm_client = llm_client
        self._embedding_provider = embedding_provider
        self._reranker = reranker
        self._timeout = tool_timeout_seconds

    async def retrieve_user_resume(self, params: RetrieveResumeInput) -> ResumeToolOutput:
        async def _op() -> ResumeToolOutput:
            async with UnitOfWork(self._session) as uow:
                if params.resume_id is not None:
                    resume = await uow.resumes.get_for_user(params.resume_id, params.user_id)
                else:
                    resumes = await uow.resumes.list_by_user(params.user_id, limit=1, offset=0)
                    resume = resumes[0] if resumes else None
                if resume is None:
                    raise NotFoundError(
                        "No resume found for this user.",
                        error_code="resume_not_found",
                    )
                raw = resume.extracted_text or ""
                flags = detect_prompt_injection(raw)
                return ResumeToolOutput(
                    resume_id=resume.id,
                    title=resume.title,
                    target_role_hint=resume.target_role_hint,
                    processing_status=resume.processing_status,
                    sanitized_text=sanitize_untrusted_resume_text(raw),
                    injection_flags=flags,
                )

        return await asyncio.wait_for(_op(), timeout=self._timeout)

    async def retrieve_resume_profile(
        self,
        params: RetrieveResumeProfileInput,
    ) -> ResumeProfileToolOutput:
        async def _op() -> ResumeProfileToolOutput:
            async with UnitOfWork(self._session) as uow:
                resume = await uow.resumes.get_for_user(params.resume_id, params.user_id)
                if resume is None:
                    raise NotFoundError("Resume not found.", error_code="resume_not_found")
                skills = await uow.resume_skills.list_for_resume(resume.id)
                skills_out = [
                    {
                        "skill_name": rs.skill.skill_name,
                        "slug": rs.skill.slug,
                        "category": rs.skill.category,
                        "confidence_score": rs.confidence_score,
                    }
                    for rs in skills
                ]
                if resume.profile is None:
                    return ResumeProfileToolOutput(resume_id=resume.id, skills=skills_out)
                return ResumeProfileToolOutput(
                    resume_id=resume.id,
                    summary=resume.profile.summary,
                    education=resume.profile.education,
                    experience=resume.profile.experience,
                    projects=resume.profile.projects,
                    certifications=resume.profile.certifications,
                    skills=skills_out,
                    total_experience_months=int(
                        resume.profile.extracted_entities.get("total_experience_months", 0)
                    ),
                )

        return await asyncio.wait_for(_op(), timeout=self._timeout)

    async def analyze_resume(self, params: AnalyzeResumeInput) -> AnalyzeResumeToolOutput:
        service = ResumeEvaluationService(
            self._session,
            llm_client=self._llm_client,
            embedding_provider=self._embedding_provider,
        )
        analysis = await asyncio.wait_for(
            service.run_audit(
                resume_id=params.resume_id,
                user_id=params.user_id,
                target_role_hint=params.target_role_hint,
            ),
            timeout=self._timeout,
        )
        suggestions = [
            {
                "id": str(s.id),
                "section_name": s.section_name,
                "issue_category": s.issue_category,
                "severity": s.severity,
                "explanation": s.explanation,
                "recommended_improvement": s.recommended_improvement,
                "suggested_rewrite": s.suggested_rewrite,
            }
            for s in (analysis.audit_suggestions or [])[:8]
        ]
        return AnalyzeResumeToolOutput(
            analysis_id=analysis.id,
            overall_score=analysis.overall_score,
            strengths=analysis.strengths,
            weaknesses=analysis.weaknesses,
            top_suggestions=suggestions,
            score_limitations=analysis.score_limitations,
        )

    async def search_career_roles(self, params: SearchCareerRolesInput) -> SearchCareerRolesOutput:
        q = params.query.lower()
        async with UnitOfWork(self._session) as uow:
            db_roles = await uow.career_roles.list_catalog(limit=100)
        if db_roles:
            matched = [
                CareerRoleMatchSummary(
                    career_role_id=r.id,
                    slug=r.slug,
                    title=r.title,
                    career_category=r.career_category,
                    description=r.description,
                )
                for r in db_roles
                if q in r.title.lower() or q in r.career_category.lower() or q in r.description.lower()
            ]
            if not matched:
                matched = [
                    CareerRoleMatchSummary(
                        career_role_id=r.id,
                        slug=r.slug,
                        title=r.title,
                        career_category=r.career_category,
                        description=r.description,
                    )
                    for r in db_roles[: params.limit]
                ]
            return SearchCareerRolesOutput(roles=matched[: params.limit])

        kb_matched = [
            CareerRoleMatchSummary(
                slug=spec.slug,
                title=spec.title,
                career_category=spec.career_category,
                description=spec.description,
            )
            for spec in CAREER_KNOWLEDGE_BASE
            if q in spec.title.lower() or q in spec.career_category.lower()
        ][: params.limit]
        return SearchCareerRolesOutput(roles=kb_matched)

    async def retrieve_career_requirements(
        self,
        params: RetrieveCareerRequirementsInput,
    ) -> CareerRequirementsOutput:
        key = params.career_slug_or_title.strip().lower()
        async with UnitOfWork(self._session) as uow:
            db_roles = await uow.career_roles.list_catalog(limit=100)
            for r in db_roles:
                if r.slug == key or r.title.lower() == key or key in r.title.lower():
                    full = await uow.career_roles.get_with_skills(r.id)
                    if full is not None:
                        return CareerRequirementsOutput(
                            career_role_id=full.id,
                            slug=full.slug,
                            title=full.title,
                            description=full.description,
                            required_skills=[
                                {
                                    "skill_slug": lnk.skill.slug,
                                    "skill_name": lnk.skill.skill_name,
                                    "importance": lnk.importance_level,
                                    "weight": lnk.weight,
                                }
                                for lnk in full.role_skills
                            ],
                        )
        for spec in CAREER_KNOWLEDGE_BASE:
            if spec.slug == key or spec.title.lower() == key or key in spec.title.lower():
                return CareerRequirementsOutput(
                    slug=spec.slug,
                    title=spec.title,
                    description=spec.description,
                    required_skills=[
                        {
                            "skill_slug": req.skill_slug,
                            "skill_name": req.skill_name,
                            "importance": req.importance.value,
                            "weight": req.weight,
                        }
                        for req in spec.skills
                    ],
                )
        raise NotFoundError(
            f"Career role '{params.career_slug_or_title}' not found.",
            error_code="career_role_not_found",
        )

    async def compare_user_skills(self, params: CompareUserSkillsInput) -> CompareUserSkillsOutput:
        service = SkillGapService(
            self._session,
            embedding_provider=self._embedding_provider,
            llm_client=self._llm_client,
        )
        res = await asyncio.wait_for(
            service.compare_careers(
                user_id=params.user_id,
                resume_id=params.resume_id,
                career_role_ids=params.career_role_ids,
            ),
            timeout=self._timeout,
        )
        return CompareUserSkillsOutput(
            comparisons=[c.model_dump(mode="json") for c in res.comparisons],
            shared_missing_skills=res.shared_missing_skills,
            easiest_transition_career=res.easiest_transition_career,
        )

    async def analyze_skill_gaps(self, params: AnalyzeSkillGapsInput) -> AnalyzeSkillGapsOutput:
        service = SkillGapService(
            self._session,
            embedding_provider=self._embedding_provider,
            llm_client=self._llm_client,
        )
        report = await asyncio.wait_for(
            service.analyze(
                user_id=params.user_id,
                resume_id=params.resume_id,
                career_role_id=params.career_role_id,
            ),
            timeout=self._timeout,
        )
        summary = report.gap_summary or {}
        return AnalyzeSkillGapsOutput(
            report_id=report.id,
            career_title=str(summary.get("career_title", "")),
            readiness_score=report.readiness_score,
            skill_coverage_percentage=float(summary.get("skill_coverage_percentage", 0.0)),
            critical_skill_gaps=list(summary.get("critical_skill_gaps", [])),
            missing_skills=list(report.missing_skills),
            existing_skills=list(report.existing_skills),
            recommended_learning_priority=list(summary.get("recommended_learning_priority", [])),
        )

    async def generate_learning_plan(
        self,
        params: GenerateLearningPlanToolInput,
    ) -> GenerateLearningPlanToolOutput:
        require_user_approval(
            tool_name="generate_learning_plan",
            user_approved=params.user_approved,
        )
        service = LearningPlanService(self._session, llm_client=self._llm_client)
        plan = await asyncio.wait_for(
            service.generate(
                user_id=params.user_id,
                career_role_id=params.career_role_id,
                resume_id=params.resume_id,
                skill_gap_analysis_id=params.skill_gap_analysis_id,
                hours_per_week=params.hours_per_week,
                knowledge_level=params.knowledge_level,
                learning_preference=params.learning_preference,
            ),
            timeout=self._timeout,
        )
        return GenerateLearningPlanToolOutput(
            plan_id=plan.id,
            title=plan.title,
            estimated_total_weeks=plan.estimated_total_weeks,
            hours_per_week=plan.hours_per_week,
            roadmap=plan.roadmap,
        )

    async def retrieve_learning_resources(
        self,
        params: RetrieveLearningResourcesInput,
    ) -> RetrieveLearningResourcesOutput:
        specs = get_curated_resources_for_skill(
            params.skill_slug,
            preferred_types=params.preferred_types,
        )
        return RetrieveLearningResourcesOutput(
            skill_slug=params.skill_slug,
            resources=[
                {
                    "title": s.title,
                    "provider": s.provider,
                    "url": s.resource_url,
                    "resource_type": s.resource_type.value,
                    "estimated_hours": s.estimated_hours,
                }
                for s in specs
            ],
        )

    async def save_user_progress(
        self,
        params: SaveUserProgressToolInput,
    ) -> SaveUserProgressToolOutput:
        require_user_approval(
            tool_name="save_user_progress",
            user_approved=params.user_approved,
        )
        service = LearningPlanService(self._session, llm_client=self._llm_client)
        entry = await asyncio.wait_for(
            service.update_milestone_progress(
                plan_id=params.learning_plan_id,
                milestone_id=params.milestone_id,
                user_id=params.user_id,
                status=params.status,
                progress_percent=params.progress_percent,
                notes=params.notes,
            ),
            timeout=self._timeout,
        )
        return SaveUserProgressToolOutput(
            progress_id=entry.id,
            learning_plan_id=entry.learning_plan_id,
            milestone_id=entry.milestone_id,
            status=MilestoneStatus(entry.status),
            progress_percent=entry.progress_percent,
        )

    async def recommend_careers(
        self,
        *,
        user_id: UUID,
        resume_id: UUID,
        top_k: int = 5,
    ) -> list[dict[str, Any]]:
        service = CareerRecommendationService(
            self._session,
            embedding_provider=self._embedding_provider,
            reranker=self._reranker,
            llm_client=self._llm_client,
        )
        items = await asyncio.wait_for(
            service.generate_recommendations(
                user_id=user_id,
                resume_id=resume_id,
                top_k=top_k,
            ),
            timeout=self._timeout,
        )
        return [i.model_dump(mode="json") for i in items]
