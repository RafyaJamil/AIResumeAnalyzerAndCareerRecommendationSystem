"""Module adapter delegating resume persistence to the normalized DB repository."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import ResumeFileFormat
from app.db.models.resume import Resume, ResumeVersion
from app.db.repositories.resumes import ResumeRepository as DBResumeRepository


class ResumeRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._repo = DBResumeRepository(session)

    async def list_by_user(self, user_id: UUID, *, limit: int = 20, offset: int = 0) -> list[Resume]:
        return await self._repo.list_by_user(user_id, limit=limit, offset=offset)

    async def get_by_id_for_user(self, resume_id: UUID, user_id: UUID) -> Resume | None:
        return await self._repo.get_for_user(resume_id, user_id)

    async def create_resume_with_version(
        self,
        *,
        user_id: UUID,
        title: str,
        target_role_hint: str | None,
        original_filename: str,
        file_format: ResumeFileFormat,
        file_size_bytes: int,
        file_sha256: str,
        file_path: str,
    ) -> tuple[Resume, ResumeVersion]:
        return await self._repo.create_with_initial_version(
            user_id=user_id,
            title=title,
            target_role_hint=target_role_hint,
            original_filename=original_filename,
            file_format=file_format,
            file_size_bytes=file_size_bytes,
            file_sha256=file_sha256,
            file_path=file_path,
        )

    async def delete_resume(self, resume: Resume) -> None:
        await self._repo.delete(resume)
