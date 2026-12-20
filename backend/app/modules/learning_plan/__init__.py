"""Learning plan generation module."""

from app.modules.learning_plan.interfaces import LearningPlanGenerator
from app.modules.learning_plan.service import LearningPlanService

__all__ = ["LearningPlanGenerator", "LearningPlanService"]
