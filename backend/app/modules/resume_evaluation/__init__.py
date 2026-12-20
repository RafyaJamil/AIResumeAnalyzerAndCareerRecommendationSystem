"""Resume evaluation module."""

from app.modules.resume_evaluation.interfaces import ResumeEvaluator
from app.modules.resume_evaluation.service import ResumeEvaluationService

__all__ = ["ResumeEvaluationService", "ResumeEvaluator"]
