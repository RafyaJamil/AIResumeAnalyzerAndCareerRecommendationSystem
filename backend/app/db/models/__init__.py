"""Aggregate ORM model exports so Alembic discovers every table reliably."""

from app.db.models.career import CareerPath, CareerPathSkill, CareerRecommendation
from app.db.models.conversation import ConversationMessage, ConversationSession
from app.db.models.job import BackgroundJob
from app.db.models.learning import LearningMilestone, LearningPlan, SkillGapReport
from app.db.models.resume import Resume, ResumeAnalysis, ResumeSection, ResumeVersion
from app.db.models.skill import ResumeSkill, Skill
from app.db.models.user import RefreshToken, User

__all__ = [
    "BackgroundJob",
    "CareerPath",
    "CareerPathSkill",
    "CareerRecommendation",
    "ConversationMessage",
    "ConversationSession",
    "LearningMilestone",
    "LearningPlan",
    "RefreshToken",
    "Resume",
    "ResumeAnalysis",
    "ResumeSection",
    "ResumeSkill",
    "ResumeVersion",
    "Skill",
    "SkillGapReport",
    "User",
]
