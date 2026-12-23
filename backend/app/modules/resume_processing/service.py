"""Resume processing service validating uploads, running NLP pipelines, and persisting profiles."""

from __future__ import annotations

import hashlib
from pathlib import Path
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.constants import (
    ALLOWED_RESUME_EXTENSIONS,
    EmbeddingEntityType,
    ResumeFileFormat,
    ResumeProcessingStatus,
    SkillCategory,
)
from app.core.exceptions import NotFoundError, ValidationDomainError
from app.core.logging import get_logger
from app.db.models.resume import Resume
from app.db.models.skill import Skill
from app.db.unit_of_work import UnitOfWork
from app.modules.resume_processing.factory import build_resume_pipeline
from app.modules.resume_processing.pipeline import ResumeProcessingPipeline
from app.modules.resume_processing.repository import ResumeRepository
from app.modules.resume_processing.schemas import (
    ExtractedSkillResponse,
    ResumeProfileDetailResponse,
    ResumeUploadAcceptedResponse,
)
from app.modules.resume_processing.storage import FileStorageBackend
from app.modules.skill_extraction.taxonomy import SkillTaxonomy

logger = get_logger(__name__)


class ResumeProcessingService:
    def __init__(
        self,
        session: AsyncSession,
        storage: FileStorageBackend,
        settings: Settings,
        pipeline: ResumeProcessingPipeline | None = None,
    ) -> None:
        self._session = session
        self._storage = storage
        self._settings = settings
        self._pipeline = pipeline
        self._repo = ResumeRepository(session)
        self._taxonomy = SkillTaxonomy()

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
            message="Resume uploaded successfully. Trigger processing to extract profile and embeddings.",
        )

    async def process_resume(
        self,
        *,
        resume_id: UUID,
        user_id: UUID,
    ) -> ResumeProfileDetailResponse:
        resume = await self.get_resume(resume_id, user_id)
        latest_version = resume.versions[0] if resume.versions else None
        file_path = self._storage.resolve_path(resume.file_path)
        file_format = ResumeFileFormat(resume.file_format)

        pipeline = self._pipeline or build_resume_pipeline(self._settings)

        resume.processing_status = ResumeProcessingStatus.EXTRACTING.value
        if latest_version is not None:
            latest_version.processing_status = ResumeProcessingStatus.EXTRACTING.value
        await self._session.commit()

        try:
            result = await pipeline.run(file_path=file_path, file_format=file_format)
        except Exception as exc:
            resume.processing_status = ResumeProcessingStatus.FAILED.value
            resume.error_message = str(exc)
            if latest_version is not None:
                latest_version.processing_status = ResumeProcessingStatus.FAILED.value
                latest_version.error_message = str(exc)
            await self._session.commit()
            logger.error("resume_processing_failed", resume_id=str(resume_id), error=str(exc))
            raise

        extracted_doc = result.extracted_document
        nlp = result.processed_text
        embeddings_stored = 0

        async with UnitOfWork(self._session) as uow:
            resume_db = await uow.resumes.get_for_user(resume_id, user_id)
            if resume_db is None:
                raise NotFoundError("Resume not found.", error_code="resume_not_found")

            resume_db.extracted_text = extracted_doc.text
            resume_db.processing_status = ResumeProcessingStatus.READY.value
            resume_db.error_message = None

            if resume_db.versions:
                ver = resume_db.versions[0]
                ver.extracted_text = extracted_doc.text
                ver.cleaned_text = nlp.cleaned_text
                ver.page_count = extracted_doc.page_count
                ver.processing_status = ResumeProcessingStatus.READY.value
                ver.error_message = None

            profile = await uow.resumes.upsert_profile(
                resume_db.id,
                education=[e.model_dump() for e in nlp.education],
                experience=[e.model_dump() for e in nlp.experience],
                projects=[p.model_dump() for p in nlp.projects],
                certifications=[c.model_dump() for c in nlp.certifications],
                summary=nlp.summary,
                extracted_entities={
                    "entities": [ent.model_dump() for ent in result.entities],
                    "date_ranges": [d.model_dump() for d in nlp.date_ranges],
                    "total_experience_months": nlp.total_experience_months,
                    "sections": [s.model_dump() for s in nlp.sections],
                    "tables": [t.model_dump() for t in extracted_doc.tables],
                    "ocr_used": extracted_doc.ocr_used,
                    "ocr_pages": extracted_doc.ocr_pages,
                    "word_count": nlp.word_count,
                    "sentence_count": len(nlp.sentences),
                    "token_count": len(nlp.tokens),
                },
                contact_metadata=nlp.contact.model_dump(),
            )

            skill_responses: list[ExtractedSkillResponse] = []
            for candidate in result.skills:
                skill = await uow.skills.get_by_slug(candidate.slug)
                if skill is None:
                    skill = await uow.skills.get_by_name(candidate.canonical_name)
                if skill is None:
                    tax_entry = self._taxonomy.get_by_slug(candidate.slug)
                    skill = await uow.skills.add(
                        Skill(
                            skill_name=candidate.canonical_name,
                            slug=candidate.slug,
                            category=candidate.category.value,
                            description=tax_entry.description if tax_entry else None,
                            aliases=list(tax_entry.aliases) if tax_entry else [candidate.raw_mention],
                        )
                    )
                await uow.resume_skills.upsert(
                    resume_id=resume_db.id,
                    skill_id=skill.id,
                    proficiency_estimate=candidate.proficiency_estimate,
                    evidence=candidate.evidence_snippet,
                    confidence_score=candidate.confidence_score,
                    extraction_source=candidate.extraction_source,
                )
                skill_responses.append(
                    ExtractedSkillResponse(
                        skill_id=skill.id,
                        skill_name=skill.skill_name,
                        slug=skill.slug,
                        category=SkillCategory(skill.category),
                        confidence_score=candidate.confidence_score,
                        proficiency_estimate=candidate.proficiency_estimate,
                        extraction_source=candidate.extraction_source,
                        evidence=candidate.evidence_snippet,
                    )
                )

            if result.chunk_embeddings and result.embedding_model:
                for chunk, vector in zip(result.chunks, result.chunk_embeddings, strict=False):
                    await uow.embeddings.upsert(
                        entity_type=EmbeddingEntityType.RESUME,
                        entity_id=resume_db.id,
                        chunk_index=chunk.chunk_index,
                        content_text=chunk.content,
                        embedding=vector,
                        model_name=result.embedding_model,
                        metadata_json={
                            "section_type": chunk.section_type,
                            "heading": chunk.heading,
                        },
                    )
                    embeddings_stored += 1

        return ResumeProfileDetailResponse(
            resume_id=resume.id,
            processing_status=ResumeProcessingStatus.READY,
            summary=profile.summary,
            education=profile.education,
            experience=profile.experience,
            projects=profile.projects,
            certifications=profile.certifications,
            contact_metadata=profile.contact_metadata,
            extracted_entities=profile.extracted_entities,
            skills=skill_responses,
            embeddings_stored=embeddings_stored,
        )

    async def get_profile(self, *, resume_id: UUID, user_id: UUID) -> ResumeProfileDetailResponse:
        resume = await self.get_resume(resume_id, user_id)
        if resume.profile is None:
            raise NotFoundError(
                "Resume has not been processed yet.",
                error_code="resume_profile_not_found",
            )
        async with UnitOfWork(self._session) as uow:
            skills = await uow.resume_skills.list_for_resume(resume.id)
        return ResumeProfileDetailResponse(
            resume_id=resume.id,
            processing_status=ResumeProcessingStatus(resume.processing_status),
            summary=resume.profile.summary,
            education=resume.profile.education,
            experience=resume.profile.experience,
            projects=resume.profile.projects,
            certifications=resume.profile.certifications,
            contact_metadata=resume.profile.contact_metadata,
            extracted_entities=resume.profile.extracted_entities,
            skills=[
                ExtractedSkillResponse(
                    skill_id=rs.skill_id,
                    skill_name=rs.skill.skill_name,
                    slug=rs.skill.slug,
                    category=SkillCategory(rs.skill.category),
                    confidence_score=rs.confidence_score,
                    proficiency_estimate=rs.proficiency_estimate,
                    extraction_source=rs.extraction_source,
                    evidence=rs.evidence,
                )
                for rs in skills
            ],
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
