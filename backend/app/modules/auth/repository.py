"""Data access repository for users and refresh tokens (delegates to db repositories)."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.user import RefreshToken, User
from app.db.repositories.users import RefreshTokenRepository, UserRepository


class AuthRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._users = UserRepository(session)
        self._tokens = RefreshTokenRepository(session)

    async def get_user_by_email(self, email: str) -> User | None:
        return await self._users.get_by_email(email)

    async def get_user_by_id(self, user_id: UUID) -> User | None:
        return await self._users.get_by_id(user_id)

    async def create_user(self, *, email: str, full_name: str, hashed_password: str) -> User:
        return await self._users.create(
            email=email,
            full_name=full_name,
            hashed_password=hashed_password,
        )

    async def create_refresh_token(
        self,
        *,
        user_id: UUID,
        token_hash: str,
        expires_at: datetime,
    ) -> RefreshToken:
        return await self._tokens.create(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
        )

    async def get_active_refresh_token(self, token_hash: str) -> RefreshToken | None:
        return await self._tokens.get_active(token_hash)

    async def revoke_refresh_token(self, token: RefreshToken) -> None:
        await self._tokens.revoke(token)
