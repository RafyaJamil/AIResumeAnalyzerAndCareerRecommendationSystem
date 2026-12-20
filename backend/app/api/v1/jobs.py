"""Background job status polling endpoint."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.constants import JobStatus, JobType
from app.core.exceptions import NotFoundError
from app.db.models.job import BackgroundJob
from app.db.models.user import User
from app.db.session import get_db_session

router = APIRouter(prefix="/jobs", tags=["Background Jobs"])


class BackgroundJobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    job_type: JobType
    status: JobStatus
    resource_id: UUID | None
    result_summary: dict | None
    error_message: str | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime


@router.get("/{job_id}", response_model=BackgroundJobResponse)
async def get_job_status(
    job_id: UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> BackgroundJobResponse:
    stmt = select(BackgroundJob).where(
        BackgroundJob.id == job_id,
        BackgroundJob.user_id == current_user.id,
    )
    job = (await session.execute(stmt)).scalar_one_or_none()
    if job is None:
        raise NotFoundError("Background job not found.", error_code="job_not_found")
    return BackgroundJobResponse.model_validate(job)
