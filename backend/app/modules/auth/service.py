"""Authentication service handling registration, login, and token rotation."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import AuthenticationError, ConflictError
from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_opaque_token,
    hash_password,
    verify_password,
)
from app.db.models.user import User
from app.modules.auth.repository import AuthRepository
from app.modules.auth.schemas import (
    TokenPairResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)


class AuthService:
    """Application service for user identity and JWT/refresh-token lifecycle."""

    def __init__(self, session: AsyncSession, settings: Settings) -> None:
        self._session = session
        self._settings = settings
        self._repo = AuthRepository(session)

    async def register(self, payload: UserRegisterRequest) -> TokenPairResponse:
        existing = await self._repo.get_user_by_email(payload.email)
        if existing is not None:
            raise ConflictError(
                "An account with this email address already exists.",
                error_code="email_already_registered",
            )

        user = await self._repo.create_user(
            email=payload.email,
            full_name=payload.full_name,
            hashed_password=hash_password(payload.password),
        )
        token_pair = await self._issue_token_pair(user)
        await self._session.commit()
        return token_pair

    async def login(self, payload: UserLoginRequest) -> TokenPairResponse:
        user = await self._repo.get_user_by_email(payload.email)
        if user is None or not verify_password(payload.password, user.hashed_password):
            raise AuthenticationError(
                "Invalid email or password.",
                error_code="invalid_credentials",
            )
        if not user.is_active:
            raise AuthenticationError(
                "This account has been deactivated.",
                error_code="account_inactive",
            )

        token_pair = await self._issue_token_pair(user)
        await self._session.commit()
        return token_pair

    async def refresh(self, raw_refresh_token: str) -> TokenPairResponse:
        token_hash = hash_opaque_token(raw_refresh_token)
        stored = await self._repo.get_active_refresh_token(token_hash)
        if stored is None:
            raise AuthenticationError(
                "Refresh token is invalid or expired.",
                error_code="invalid_refresh_token",
            )

        user = await self._repo.get_user_by_id(stored.user_id)
        if user is None or not user.is_active:
            raise AuthenticationError("User account is unavailable.", error_code="account_inactive")

        # Rotate refresh token to limit replay exposure.
        await self._repo.revoke_refresh_token(stored)
        token_pair = await self._issue_token_pair(user)
        await self._session.commit()
        return token_pair

    async def logout(self, raw_refresh_token: str) -> None:
        token_hash = hash_opaque_token(raw_refresh_token)
        stored = await self._repo.get_active_refresh_token(token_hash)
        if stored is not None:
            await self._repo.revoke_refresh_token(stored)
            await self._session.commit()

    async def _issue_token_pair(self, user: User) -> TokenPairResponse:
        access_token, expires_at = create_access_token(
            subject=user.id,
            role=user.role,
            settings=self._settings,
        )
        raw_refresh = generate_refresh_token()
        refresh_expires = datetime.now(UTC) + timedelta(
            days=self._settings.refresh_token_expire_days
        )
        await self._repo.create_refresh_token(
            user_id=user.id,
            token_hash=hash_opaque_token(raw_refresh),
            expires_at=refresh_expires,
        )
        return TokenPairResponse(
            access_token=access_token,
            refresh_token=raw_refresh,
            expires_at=expires_at,
            user=UserResponse.model_validate(user),
        )
