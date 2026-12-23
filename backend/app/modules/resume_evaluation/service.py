"""Resume Audit Agent service orchestrating LangGraph evaluation and HITL reviews."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import AgentExecutionStatus, SuggestionDecisionStatus
from app.core.exceptions import NotFoundError, ValidationDomainError
from app.db.models.agent import AgentExecution
from app.db.models.resume import ResumeAnalysis, ResumeAuditSuggestion
from app.db.unit_of_work import UnitOfWork
from app.modules.llm.interfaces import LLMClient
from app.modules.nlp_processing.pipeline import ResumeTextPreprocessor
from app.modules.resume_evaluation.audit_graph import build_resume_audit_graph
from app.modules.resume_evaluation.audit_nodes import regenerate_rewrite_with_llm_or_rule
from app.modules.resume_evaluation.schemas import (
    AuditIssue,
    ExplainableResumeScore,
    SuggestionDecisionRequest,
)
from app.modules.vector_search.interfaces import EmbeddingProvider


class ResumeEvaluationService:
    """Executes the LangGraph Resume Audit Agent and persists HITL review decisions."""

    def __init__(
        self,
        session: AsyncSession,
        llm_client: LLMClient | None = None,
        embedding_provider: EmbeddingProvider | None = None,
    ) -> None:
        self._session = session
        self._llm_client = llm_client
        self._embedding_provider = embedding_provider

    async def get_latest_evaluation(
        self,
        resume_id: UUID,
        *,
        user_id: UUID | None = None,
    ) -> ResumeAnalysis | None:
        async with UnitOfWork(self._session) as uow:
            if user_id is not None:
                resume = await uow.resumes.get_for_user(resume_id, user_id)
                if resume is None:
                    raise NotFoundError("Resume not found.", error_code="resume_not_found")
            return await uow.resumes.get_latest_analysis(resume_id)

    async def run_audit(
        self,
        *,
        resume_id: UUID,
        user_id: UUID,
        target_role_hint: str | None = None,
        require_llm: bool = False,
    ) -> ResumeAnalysis:
        async with UnitOfWork(self._session) as uow:
            resume = await uow.resumes.get_for_user(resume_id, user_id)
            if resume is None:
                raise NotFoundError("Resume not found.", error_code="resume_not_found")
            if not resume.extracted_text:
                raise ValidationDomainError(
                    "Resume has not been parsed yet. Process the resume before running an audit.",
                    error_code="resume_not_parsed",
                )

            raw_text = resume.extracted_text
            role_hint = target_role_hint or resume.target_role_hint
            latest_version_id = resume.versions[0].id if resume.versions else None
            resume_skills = await uow.resume_skills.list_for_resume(resume.id)
            skills_payload = [
                {
                    "skill_name": rs.skill.skill_name,
                    "slug": rs.skill.slug,
                    "category": rs.skill.category,
                    "confidence_score": rs.confidence_score,
                }
                for rs in resume_skills
            ]

            nlp_profile = ResumeTextPreprocessor().process(raw_text)
            execution = AgentExecution(
                user_id=user_id,
                resume_id=resume.id,
                workflow_name="resume_audit_agent",
                mode="full_audit",
                status=AgentExecutionStatus.RUNNING.value,
                input_payload={"resume_id": str(resume.id), "target_role_hint": role_hint},
                started_at=datetime.now(UTC),
            )
            await uow.agent_executions.add(execution)

        graph = build_resume_audit_graph(
            llm_client=self._llm_client,
            embedding_provider=self._embedding_provider,
        )
        try:
            final_state = await graph.ainvoke(
                {
                    "resume_id": resume_id,
                    "user_id": user_id,
                    "raw_text": raw_text,
                    "nlp_profile": nlp_profile.model_dump(mode="json"),
                    "extracted_skills": skills_payload,
                    "target_role_hint": role_hint,
                    "require_llm": require_llm,
                    "errors": [],
                }
            )
        except Exception as exc:
            async with UnitOfWork(self._session) as uow:
                exec_row = await uow.agent_executions.get_by_id(execution.id)
                if exec_row is not None:
                    await uow.agent_executions.mark_finished(
                        exec_row,
                        status=AgentExecutionStatus.FAILED,
                        error_message=str(exc),
                    )
            raise

        issues = [AuditIssue.model_validate(item) for item in final_state.get("merged_issues", [])]
        score = ExplainableResumeScore.model_validate(final_state["explainable_score"])

        async with UnitOfWork(self._session) as uow:
            analysis = ResumeAnalysis(
                resume_id=resume_id,
                resume_version_id=latest_version_id,
                overall_score=score.overall_score,
                ats_score=score.completeness.score,
                clarity_score=score.clarity.score,
                impact_score=score.achievement_descriptions.score,
                formatting_score=score.professional_presentation.score,
                strengths=final_state.get("strengths", []),
                weaknesses=final_state.get("weaknesses", []),
                improvement_suggestions=[i.model_dump(mode="json") for i in issues],
                diagnostics=[i.model_dump(mode="json") for i in issues],
                score_breakdown=score.model_dump(mode="json"),
                score_limitations=score.limitations,
                model_metadata={
                    "workflow": "langgraph:resume_audit_agent",
                    "llm_used": bool(final_state.get("llm_used")),
                    "llm_model": final_state.get("llm_model"),
                    "issues_count": len(issues),
                    "agent_execution_id": str(execution.id),
                },
            )
            await uow.resumes.add_analysis(analysis)

            for issue in issues:
                suggestion = ResumeAuditSuggestion(
                    analysis_id=analysis.id,
                    user_id=user_id,
                    section_name=issue.section_name,
                    original_text=issue.original_text,
                    issue_category=issue.issue_category.value,
                    severity=issue.severity.value,
                    explanation=issue.explanation,
                    recommended_improvement=issue.recommended_improvement,
                    suggested_rewrite=issue.suggested_rewrite,
                    confidence_score=issue.confidence_score,
                    decision_status=SuggestionDecisionStatus.PENDING.value,
                    rewrite_version=1,
                )
                self._session.add(suggestion)

            exec_row = await uow.agent_executions.get_by_id(execution.id)
            if exec_row is not None:
                await uow.agent_executions.mark_finished(
                    exec_row,
                    status=AgentExecutionStatus.SUCCEEDED,
                    output_payload={
                        "analysis_id": str(analysis.id),
                        "overall_score": score.overall_score,
                        "issues_count": len(issues),
                    },
                )

        # Reload with audit_suggestions relationship populated
        loaded = await self.get_latest_evaluation(resume_id, user_id=user_id)
        assert loaded is not None
        return loaded

    async def review_suggestion(
        self,
        *,
        suggestion_id: UUID,
        user_id: UUID,
        payload: SuggestionDecisionRequest,
    ) -> ResumeAuditSuggestion:
        """Apply human-in-the-loop decision without ever altering the original resume."""
        async with UnitOfWork(self._session) as uow:
            suggestion = await uow.resumes.get_suggestion_for_user(suggestion_id, user_id)
            if suggestion is None:
                raise NotFoundError(
                    "Audit suggestion not found.",
                    error_code="audit_suggestion_not_found",
                )

            now = datetime.now(UTC)
            if payload.action == "accept":
                suggestion.decision_status = SuggestionDecisionStatus.ACCEPTED.value
                suggestion.user_feedback = payload.feedback
                suggestion.reviewed_at = now
            elif payload.action == "reject":
                suggestion.decision_status = SuggestionDecisionStatus.REJECTED.value
                suggestion.user_feedback = payload.feedback
                suggestion.reviewed_at = now
            elif payload.action == "edit":
                if not payload.edited_text or not payload.edited_text.strip():
                    raise ValidationDomainError(
                        "edited_text is required when action is 'edit'.",
                        error_code="missing_edited_text",
                    )
                suggestion.decision_status = SuggestionDecisionStatus.EDITED.value
                suggestion.user_edited_text = payload.edited_text.strip()
                suggestion.user_feedback = payload.feedback
                suggestion.reviewed_at = now
            elif payload.action == "request_another_version":
                new_version = suggestion.rewrite_version + 1
                new_rewrite, _ = await regenerate_rewrite_with_llm_or_rule(
                    llm_client=self._llm_client,
                    section_name=suggestion.section_name,
                    original_text=suggestion.original_text,
                    explanation=suggestion.explanation,
                    previous_rewrite=suggestion.suggested_rewrite,
                    user_feedback=payload.feedback,
                    version_number=new_version,
                )
                suggestion.suggested_rewrite = new_rewrite
                suggestion.rewrite_version = new_version
                suggestion.decision_status = SuggestionDecisionStatus.REGENERATE_REQUESTED.value
                suggestion.user_feedback = payload.feedback
                suggestion.reviewed_at = now

            await self._session.flush()
            return suggestion
