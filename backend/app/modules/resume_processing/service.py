"""Resume processing service validating uploads and persisting metadata."""

from __future__ import annotations

import hashlib
from pathlib import Path
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.constants import ALLOWED_RESUME_EXTENSIONS, ResumeFileFormat, ResumeProcessingStatus
from app.core.exceptions import NotFoundError, ValidationDomainError
from app.db.models.resume import Resume
from app.modules.resume_processing.repository import ResumeRepository
from app.modules.resume_processing.schemas import ResumeUploadAcceptedResponse
from app.modules.resume_processing.storage import FileStorageBackend


class ResumeProcessingService:
    def __init__(
        self,
        session: AsyncSession,
        storage: FileStorageBackend,
        settings: Settings,
    ) -> None:
        self._session = session
        self._storage = storage
        self._settings = settings
        self._repo = ResumeRepository(session)

    def validate_upload(self, filename: str, content: bytes) -> ResumeFileFormat:
        ext = Path(filename).suffix.lower()
        file_format = ALLOWED_RESUME_EXTENSIONS.get(ext)
        if file_format is None:
            allowed = ", ".join(sorted(ALLOWED_RESUME_EXTENSIONS.keys()))
            raise ValidationDomainError(f"Unsupported file type '{ext}'. Allowed: {allowed}.")
        if not content:
            raise ValidationDomainError("Uploaded file is empty.")
        if len(content) > self._settings.max_upload_size_bytes:
            raise ValidationDomainError(
                f"File exceeds maximum allowed size of {self._settings.max_upload_size_mb} MB."
            )
        return file_format

    async def register_upload(
        self,
        *,
        user_id: UUID,
        title: str,
        target_role_hint: str | None,
        filename: str,
        content: bytes,
    ) -> ResumeUploadAcceptedResponse:
        file_format = self.validate_upload(filename, content)
        sha256_digest = hashlib.sha256(content).hexdigest()
        storage_key = self._storage.save(
            owner_prefix=str(user_id),
            extension=f".{file_format.value}",
            content=content,
        )
        resume, version = await self._repo.create_resume_with_version(
            user_id=user_id,
            title=title,
            target_role_hint=target_role_hint,
            original_filename=Path(filename).name,
            file_format=file_format,
            file_size_bytes=len(content),
            file_sha256=sha256_digest,
            file_path=storage_key,
        )
        await self._session.commit()
        return ResumeUploadAcceptedResponse(
            resume_id=resume.id,
            version_id=version.id,
            status=ResumeProcessingStatus.UPLOADED,
            message="Resume uploaded successfully. Dispatch ingestion worker in Phase 2 to parse.",
        )

    async def list_resumes(self, user_id: UUID, *, limit: int = 20, offset: int = 0) -> list[Resume]:
        return await self._repo.list_by_user(user_id, limit=limit, offset=offset)

    async def get_resume(self, resume_id: UUID, user_id: UUID) -> Resume:
        resume = await self._repo.get_by_id_for_user(resume_id, user_id)
        if resume is None:
            raise NotFoundError("Resume not found.", error_code="resume_not_found")
        return resume

    async def delete_resume(self, resume_id: UUID, user_id: UUID) -> None:
        resume = await self.get_resume(resume_id, user_id)
        storage_keys = {resume.file_path, *(version.file_path for version in resume.versions)}
        await self._repo.delete_resume(resume)
        await self._session.commit()
        for key in storage_keys:
            self._storage.delete(key)
