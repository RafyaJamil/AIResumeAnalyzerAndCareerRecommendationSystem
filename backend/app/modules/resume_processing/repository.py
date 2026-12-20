"""Database repository for resumes and versions."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.constants import ResumeFileFormat, ResumeProcessingStatus
from app.db.models.resume import Resume, ResumeVersion


class ResumeRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_by_user(self, user_id: UUID, *, limit: int = 20, offset: int = 0) -> list[Resume]:
        stmt = (
            select(Resume)
            .where(Resume.user_id == user_id)
            .options(selectinload(Resume.versions))
            .order_by(Resume.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_id_for_user(self, resume_id: UUID, user_id: UUID) -> Resume | None:
        stmt = (
            select(Resume)
            .where(Resume.id == resume_id, Resume.user_id == user_id)
            .options(selectinload(Resume.versions))
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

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
        storage_key: str,
    ) -> tuple[Resume, ResumeVersion]:
        resume = Resume(
            user_id=user_id,
            title=title.strip(),
            target_role_hint=target_role_hint,
            current_version_number=1,
        )
        self._session.add(resume)
        await self._session.flush()

        version = ResumeVersion(
            resume_id=resume.id,
            version_number=1,
            original_filename=original_filename,
            file_format=file_format.value,
            file_size_bytes=file_size_bytes,
            file_sha256=file_sha256,
            storage_key=storage_key,
            status=ResumeProcessingStatus.UPLOADED.value,
        )
        self._session.add(version)
        await self._session.flush()
        return resume, version

    async def delete_resume(self, resume: Resume) -> None:
        await self._session.delete(resume)
        await self._session.flush()
