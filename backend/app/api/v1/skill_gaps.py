"""Skill gap analysis endpoints."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.deps import get_current_user, get_skill_gap_service
from app.db.models.user import User
from app.modules.skill_gap.schemas import SkillGapAnalyzeRequest, SkillGapReportResponse
from app.modules.skill_gap.service import SkillGapService

router = APIRouter(prefix="/skill-gaps", tags=["Skill Gaps"])


@router.post("/analyze", response_model=SkillGapReportResponse)
async def analyze_skill_gap(
    payload: SkillGapAnalyzeRequest,
    current_user: User = Depends(get_current_user),
    service: SkillGapService = Depends(get_skill_gap_service),
) -> SkillGapReportResponse:
    report = await service.analyze(
        user_id=current_user.id,
        resume_version_id=payload.resume_version_id,
        career_path_id=payload.career_path_id,
    )
    return SkillGapReportResponse.model_validate(report)


@router.get("/{report_id}", response_model=SkillGapReportResponse)
async def get_skill_gap_report(
    report_id: UUID,
    current_user: User = Depends(get_current_user),
    service: SkillGapService = Depends(get_skill_gap_service),
) -> SkillGapReportResponse:
    report = await service.get_report(report_id=report_id, user_id=current_user.id)
    return SkillGapReportResponse.model_validate(report)
