"""Shared FastAPI dependency injection providers."""

from __future__ import annotations

from collections.abc import Callable
from uuid import UUID

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.constants import UserRole
from app.core.exceptions import AuthenticationError, AuthorizationError
from app.core.security import decode_access_token
from app.db.models.user import User
from app.db.services import DatabaseService
from app.db.session import get_db_session
from app.db.unit_of_work import UnitOfWork
from app.modules.agents.service import CareerAssistantService
from app.modules.auth.repository import AuthRepository
from app.modules.auth.service import AuthService
from app.modules.career_recommendation.engine import ArtifactMLCareerRanker
from app.modules.career_recommendation.service import CareerRecommendationService
from app.modules.learning_plan.service import LearningPlanService
from app.modules.llm.client import OpenAICompatibleLLMClient
from app.modules.llm.interfaces import LLMClient
from app.modules.resume_evaluation.service import ResumeEvaluationService
from app.modules.vector_search.embeddings import SentenceTransformerEmbeddingProvider
from app.modules.vector_search.reranker import CrossEncoderReranker
from app.modules.resume_processing.service import ResumeProcessingService
from app.modules.resume_processing.storage import FileStorageBackend, LocalFileStorage
from app.modules.skill_gap.service import SkillGapService

_bearer_scheme = HTTPBearer(auto_error=False)


def get_database_service(
    session: AsyncSession = Depends(get_db_session),
) -> DatabaseService:
    return DatabaseService(session)


def get_unit_of_work(
    session: AsyncSession = Depends(get_db_session),
) -> UnitOfWork:
    return UnitOfWork(session)


def get_storage_backend(settings: Settings = Depends(get_settings)) -> FileStorageBackend:
    return LocalFileStorage(settings.upload_dir)


def get_llm_client(settings: Settings = Depends(get_settings)) -> LLMClient:
    return OpenAICompatibleLLMClient(settings)


def get_assistant_service(
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
    llm_client: LLMClient = Depends(get_llm_client),
) -> CareerAssistantService:
    return CareerAssistantService(
        session,
        llm_client=llm_client if settings.llm_configured else None,
        embedding_provider=SentenceTransformerEmbeddingProvider(settings),
        reranker=CrossEncoderReranker(settings) if settings.enable_cross_encoder_reranking else None,
    )


def get_auth_service(
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> AuthService:
    return AuthService(session, settings)


def get_resume_service(
    session: AsyncSession = Depends(get_db_session),
    storage: FileStorageBackend = Depends(get_storage_backend),
    settings: Settings = Depends(get_settings),
) -> ResumeProcessingService:
    return ResumeProcessingService(session, storage, settings)


def get_evaluation_service(
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
    llm_client: LLMClient = Depends(get_llm_client),
) -> ResumeEvaluationService:
    resolved_llm = llm_client if settings.llm_configured else None
    embedding_provider = SentenceTransformerEmbeddingProvider(settings)
    return ResumeEvaluationService(
        session,
        llm_client=resolved_llm,
        embedding_provider=embedding_provider,
    )


def get_career_service(
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
    llm_client: LLMClient = Depends(get_llm_client),
) -> CareerRecommendationService:
    return CareerRecommendationService(
        session,
        embedding_provider=SentenceTransformerEmbeddingProvider(settings),
        reranker=CrossEncoderReranker(settings) if settings.enable_cross_encoder_reranking else None,
        llm_client=llm_client if settings.llm_configured else None,
        ml_ranker=ArtifactMLCareerRanker(settings.career_ranker_model_path),
    )


def get_skill_gap_service(
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
    llm_client: LLMClient = Depends(get_llm_client),
) -> SkillGapService:
    return SkillGapService(
        session,
        embedding_provider=SentenceTransformerEmbeddingProvider(settings),
        llm_client=llm_client if settings.llm_configured else None,
    )


def get_learning_plan_service(
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
    llm_client: LLMClient = Depends(get_llm_client),
) -> LearningPlanService:
    return LearningPlanService(
        session,
        llm_client=llm_client if settings.llm_configured else None,
    )


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    session: AsyncSession = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> User:
    if credentials is None or not credentials.credentials:
        raise AuthenticationError("Bearer access token is required.", error_code="missing_token")

    payload = decode_access_token(credentials.credentials, settings)
    try:
        user_id = UUID(str(payload["sub"]))
    except ValueError as exc:
        raise AuthenticationError("Malformed token subject.", error_code="invalid_token") from exc

    user = await AuthRepository(session).get_user_by_id(user_id)
    if user is None or not user.is_active:
        raise AuthenticationError("Authenticated user not found or inactive.")
    return user


def require_roles(*allowed_roles: UserRole) -> Callable[..., User]:
    """Build a FastAPI dependency enforcing RBAC role membership."""

    async def _check_role(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in {role.value for role in allowed_roles}:
            raise AuthorizationError("Insufficient permissions for this action.")
        return current_user

    return _check_role
