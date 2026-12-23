"""Resume upload, processing, profile retrieval, and management endpoints."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status

from app.api.deps import get_current_user, get_resume_service
from app.db.models.user import User
from app.modules.resume_processing.schemas import (
    ResumeProfileDetailResponse,
    ResumeResponse,
    ResumeUploadAcceptedResponse,
)
from app.modules.resume_processing.service import ResumeProcessingService

router = APIRouter(prefix="/resumes", tags=["Resumes"])


@router.post("", response_model=ResumeUploadAcceptedResponse, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    title: str = Form(..., min_length=1, max_length=255),
    target_role_hint: str | None = Form(default=None, max_length=255),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    resume_service: ResumeProcessingService = Depends(get_resume_service),
) -> ResumeUploadAcceptedResponse:
    content = await file.read()
    return await resume_service.register_upload(
        user_id=current_user.id,
        title=title,
        target_role_hint=target_role_hint,
        filename=file.filename or "resume.pdf",
        content=content,
    )


@router.post("/{resume_id}/process", response_model=ResumeProfileDetailResponse)
async def process_resume(
    resume_id: UUID,
    current_user: User = Depends(get_current_user),
    resume_service: ResumeProcessingService = Depends(get_resume_service),
) -> ResumeProfileDetailResponse:
    return await resume_service.process_resume(resume_id=resume_id, user_id=current_user.id)


@router.get("/{resume_id}/profile", response_model=ResumeProfileDetailResponse)
async def get_resume_profile(
    resume_id: UUID,
    current_user: User = Depends(get_current_user),
    resume_service: ResumeProcessingService = Depends(get_resume_service),
) -> ResumeProfileDetailResponse:
    return await resume_service.get_profile(resume_id=resume_id, user_id=current_user.id)


@router.get("", response_model=list[ResumeResponse])
async def list_resumes(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    resume_service: ResumeProcessingService = Depends(get_resume_service),
) -> list[ResumeResponse]:
    resumes = await resume_service.list_resumes(current_user.id, limit=limit, offset=offset)
    return [ResumeResponse.model_validate(item) for item in resumes]


@router.get("/{resume_id}", response_model=ResumeResponse)
async def get_resume(
    resume_id: UUID,
    current_user: User = Depends(get_current_user),
    resume_service: ResumeProcessingService = Depends(get_resume_service),
) -> ResumeResponse:
    resume = await resume_service.get_resume(resume_id, current_user.id)
    return ResumeResponse.model_validate(resume)


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_resume(
    resume_id: UUID,
    current_user: User = Depends(get_current_user),
    resume_service: ResumeProcessingService = Depends(get_resume_service),
) -> None:
    await resume_service.delete_resume(resume_id, current_user.id)
