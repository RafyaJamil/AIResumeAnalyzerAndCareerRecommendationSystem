"""Aggregated v1 API router."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import (
    analysis,
    assistant,
    auth,
    careers,
    health,
    jobs,
    learning_plans,
    resumes,
    skill_gaps,
)

api_v1_router = APIRouter()
api_v1_router.include_router(health.router)
api_v1_router.include_router(auth.router)
api_v1_router.include_router(resumes.router)
api_v1_router.include_router(analysis.router)
api_v1_router.include_router(careers.router)
api_v1_router.include_router(skill_gaps.router)
api_v1_router.include_router(learning_plans.router)
api_v1_router.include_router(assistant.router)
api_v1_router.include_router(jobs.router)
