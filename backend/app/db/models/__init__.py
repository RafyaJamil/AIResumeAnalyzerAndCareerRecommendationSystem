"""Aggregate ORM model exports so Alembic discovers every table reliably."""

from app.db.models.agent import AgentExecution
from app.db.models.career import CareerRecommendation, CareerRole, CareerSkill
from app.db.models.conversation import ConversationMessage, ConversationSession
from app.db.models.embedding import VectorEmbedding
from app.db.models.job import BackgroundJob
from app.db.models.learning import (
    LearningMilestone,
    LearningPlan,
    LearningProgress,
    LearningResource,
    SkillGapAnalysis,
)
from app.db.models.resume import (
    Resume,
    ResumeAnalysis,
    ResumeAuditSuggestion,
    ResumeProfile,
    ResumeVersion,
)
from app.db.models.skill import ResumeSkill, Skill
from app.db.models.user import RefreshToken, User

__all__ = [
    "AgentExecution",
    "BackgroundJob",
    "CareerRecommendation",
    "CareerRole",
    "CareerSkill",
    "ConversationMessage",
    "ConversationSession",
    "LearningMilestone",
    "LearningPlan",
    "LearningProgress",
    "LearningResource",
    "RefreshToken",
    "Resume",
    "ResumeAnalysis",
    "ResumeAuditSuggestion",
    "ResumeProfile",
    "ResumeSkill",
    "ResumeVersion",
    "Skill",
    "SkillGapAnalysis",
    "User",
    "VectorEmbedding",
]
