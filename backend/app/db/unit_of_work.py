"""Unit of Work coordinating atomic multi-repository database transactions."""

from __future__ import annotations

from types import TracebackType

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.repositories import (
    AgentExecutionRepository,
    BackgroundJobRepository,
    CareerRecommendationRepository,
    CareerRoleRepository,
    ConversationRepository,
    EmbeddingRepository,
    LearningPlanRepository,
    LearningProgressRepository,
    LearningResourceRepository,
    RefreshTokenRepository,
    ResumeRepository,
    ResumeSkillRepository,
    SkillGapRepository,
    SkillRepository,
    UserRepository,
)


class UnitOfWork:
    """Binds every repository to one AsyncSession with automatic commit/rollback."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)
        self.refresh_tokens = RefreshTokenRepository(session)
        self.resumes = ResumeRepository(session)
        self.skills = SkillRepository(session)
        self.resume_skills = ResumeSkillRepository(session)
        self.career_roles = CareerRoleRepository(session)
        self.career_recommendations = CareerRecommendationRepository(session)
        self.skill_gaps = SkillGapRepository(session)
        self.learning_plans = LearningPlanRepository(session)
        self.learning_resources = LearningResourceRepository(session)
        self.learning_progress = LearningProgressRepository(session)
        self.conversations = ConversationRepository(session)
        self.agent_executions = AgentExecutionRepository(session)
        self.embeddings = EmbeddingRepository(session)
        self.background_jobs = BackgroundJobRepository(session)

    async def __aenter__(self) -> UnitOfWork:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if exc_type is not None:
            await self.rollback()
        else:
            await self.commit()

    async def commit(self) -> None:
        await self.session.commit()

    async def rollback(self) -> None:
        await self.session.rollback()
