"""Repositories for resumes, version history, structured profiles, and analysis."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.constants import ResumeFileFormat, ResumeProcessingStatus
from app.db.models.resume import (
    Resume,
    ResumeAnalysis,
    ResumeAuditSuggestion,
    ResumeProfile,
    ResumeVersion,
)
from app.db.repositories.base import BaseRepository


class ResumeRepository(BaseRepository[Resume]):
    model = Resume

    async def list_by_user(self, user_id: UUID, *, limit: int = 20, offset: int = 0) -> list[Resume]:
        stmt = (
            select(Resume)
            .where(Resume.user_id == user_id)
            .options(selectinload(Resume.versions), selectinload(Resume.profile))
            .order_by(Resume.uploaded_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list((await self._session.execute(stmt)).scalars().all())

    async def get_for_user(self, resume_id: UUID, user_id: UUID) -> Resume | None:
        stmt = (
            select(Resume)
            .where(Resume.id == resume_id, Resume.user_id == user_id)
            .options(selectinload(Resume.versions), selectinload(Resume.profile))
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def create_with_initial_version(
        self,
        *,
        user_id: UUID,
        title: str,
        target_role_hint: str | None,
        original_filename: str,
        file_path: str,
        file_format: ResumeFileFormat,
        file_size_bytes: int,
        file_sha256: str,
    ) -> tuple[Resume, ResumeVersion]:
        resume = Resume(
            user_id=user_id,
            title=title.strip(),
            target_role_hint=target_role_hint,
            original_filename=original_filename,
            file_path=file_path,
            file_format=file_format.value,
            file_size_bytes=file_size_bytes,
            file_sha256=file_sha256,
            processing_status=ResumeProcessingStatus.UPLOADED.value,
            current_version_number=1,
        )
        self._session.add(resume)
        await self._session.flush()

        version = ResumeVersion(
            resume_id=resume.id,
            version_number=1,
            original_filename=original_filename,
            file_path=file_path,
            file_format=file_format.value,
            file_size_bytes=file_size_bytes,
            file_sha256=file_sha256,
            processing_status=ResumeProcessingStatus.UPLOADED.value,
        )
        self._session.add(version)
        await self._session.flush()
        return resume, version

    async def add_version(
        self,
        resume: Resume,
        *,
        original_filename: str,
        file_path: str,
        file_format: ResumeFileFormat,
        file_size_bytes: int,
        file_sha256: str,
        change_summary: str | None = None,
    ) -> ResumeVersion:
        next_version = resume.current_version_number + 1
        version = ResumeVersion(
            resume_id=resume.id,
            version_number=next_version,
            original_filename=original_filename,
            file_path=file_path,
            file_format=file_format.value,
            file_size_bytes=file_size_bytes,
            file_sha256=file_sha256,
            processing_status=ResumeProcessingStatus.UPLOADED.value,
            change_summary=change_summary,
        )
        resume.current_version_number = next_version
        resume.original_filename = original_filename
        resume.file_path = file_path
        resume.file_format = file_format.value
        resume.file_size_bytes = file_size_bytes
        resume.file_sha256 = file_sha256
        resume.processing_status = ResumeProcessingStatus.UPLOADED.value
        self._session.add(version)
        await self._session.flush()
        return version

    async def upsert_profile(
        self,
        resume_id: UUID,
        *,
        education: list[dict],
        experience: list[dict],
        projects: list[dict],
        certifications: list[dict],
        summary: str | None,
        extracted_entities: dict | None = None,
        contact_metadata: dict | None = None,
    ) -> ResumeProfile:
        stmt = select(ResumeProfile).where(ResumeProfile.resume_id == resume_id)
        profile = (await self._session.execute(stmt)).scalar_one_or_none()
        if profile is None:
            profile = ResumeProfile(resume_id=resume_id)
            self._session.add(profile)
        profile.education = education
        profile.experience = experience
        profile.projects = projects
        profile.certifications = certifications
        profile.summary = summary
        if extracted_entities is not None:
            profile.extracted_entities = extracted_entities
        if contact_metadata is not None:
            profile.contact_metadata = contact_metadata
        await self._session.flush()
        return profile

    async def get_latest_analysis(self, resume_id: UUID) -> ResumeAnalysis | None:
        stmt = (
            select(ResumeAnalysis)
            .where(ResumeAnalysis.resume_id == resume_id)
            .options(selectinload(ResumeAnalysis.audit_suggestions))
            .order_by(ResumeAnalysis.created_at.desc())
            .limit(1)
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def add_analysis(self, analysis: ResumeAnalysis) -> ResumeAnalysis:
        self._session.add(analysis)
        await self._session.flush()
        return analysis

    async def get_suggestion_for_user(
        self,
        suggestion_id: UUID,
        user_id: UUID,
    ) -> ResumeAuditSuggestion | None:
        stmt = select(ResumeAuditSuggestion).where(
            ResumeAuditSuggestion.id == suggestion_id,
            ResumeAuditSuggestion.user_id == user_id,
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()
