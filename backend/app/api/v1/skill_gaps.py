"""Skill gap analysis and multi-career comparison endpoints."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.deps import get_current_user, get_skill_gap_service
from app.db.models.user import User
from app.modules.skill_gap.schemas import (
    SkillGapAnalyzeRequest,
    SkillGapCompareRequest,
    SkillGapComparisonResponse,
    SkillGapReportResponse,
)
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
        resume_id=payload.resume_id,
        career_role_id=payload.career_role_id,
    )
    return SkillGapReportResponse.model_validate(report)


@router.post("/compare", response_model=SkillGapComparisonResponse)
async def compare_career_skill_gaps(
    payload: SkillGapCompareRequest,
    current_user: User = Depends(get_current_user),
    service: SkillGapService = Depends(get_skill_gap_service),
) -> SkillGapComparisonResponse:
    return await service.compare_careers(
        user_id=current_user.id,
        resume_id=payload.resume_id,
        career_role_ids=payload.career_role_ids,
    )


@router.get("", response_model=list[SkillGapReportResponse])
async def list_skill_gap_reports(
    current_user: User = Depends(get_current_user),
    service: SkillGapService = Depends(get_skill_gap_service),
) -> list[SkillGapReportResponse]:
    reports = await service.list_reports(user_id=current_user.id)
    return [SkillGapReportResponse.model_validate(r) for r in reports]


@router.get("/{report_id}", response_model=SkillGapReportResponse)
async def get_skill_gap_report(
    report_id: UUID,
    current_user: User = Depends(get_current_user),
    service: SkillGapService = Depends(get_skill_gap_service),
) -> SkillGapReportResponse:
    report = await service.get_report(report_id=report_id, user_id=current_user.id)
    return SkillGapReportResponse.model_validate(report)
