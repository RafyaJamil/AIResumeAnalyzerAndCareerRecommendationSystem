"""Shared domain enumerations and application constants."""

from __future__ import annotations

from enum import StrEnum


class UserRole(StrEnum):
    USER = "user"
    ADMIN = "admin"


class ResumeFileFormat(StrEnum):
    PDF = "pdf"
    DOCX = "docx"
    TXT = "txt"


class ResumeProcessingStatus(StrEnum):
    UPLOADED = "uploaded"
    QUEUED = "queued"
    EXTRACTING = "extracting"
    ANALYZING = "analyzing"
    READY = "ready"
    FAILED = "failed"


class ResumeSectionType(StrEnum):
    SUMMARY = "summary"
    EXPERIENCE = "experience"
    EDUCATION = "education"
    SKILLS = "skills"
    PROJECTS = "projects"
    CERTIFICATIONS = "certifications"
    PUBLICATIONS = "publications"
    OTHER = "other"


class SkillCategory(StrEnum):
    PROGRAMMING_LANGUAGE = "programming_language"
    FRAMEWORK = "framework"
    DATA_AND_AI = "data_and_ai"
    CLOUD_AND_DEVOPS = "cloud_and_devops"
    DATABASE = "database"
    SOFT_SKILL = "soft_skill"
    DOMAIN = "domain"
    TOOL = "tool"
    OTHER = "other"


class SkillImportance(StrEnum):
    REQUIRED = "required"
    PREFERRED = "preferred"
    BONUS = "bonus"


class ResourceType(StrEnum):
    COURSE = "course"
    BOOK = "book"
    DOCUMENTATION = "documentation"
    VIDEO = "video"
    PROJECT = "project"
    CERTIFICATION = "certification"
    ARTICLE = "article"


class IssueSeverity(StrEnum):
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"


class AuditIssueCategory(StrEnum):
    GRAMMAR_AND_SPELLING = "grammar_and_spelling"
    FORMATTING = "formatting"
    SECTION_COMPLETENESS = "section_completeness"
    PROFESSIONAL_SUMMARY = "professional_summary"
    EXPERIENCE_DESCRIPTION = "experience_description"
    PROJECT_DESCRIPTION = "project_description"
    SKILLS_RELEVANCE = "skills_relevance"
    EDUCATION = "education"
    REDUNDANCY = "redundancy"
    IRRELEVANT_INFO = "irrelevant_info"
    MISSING_INFO = "missing_info"
    WEAK_VERBS_AND_VAGUENESS = "weak_verbs_and_vagueness"
    ACHIEVEMENT_AND_IMPACT = "achievement_and_impact"


class SuggestionDecisionStatus(StrEnum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    EDITED = "edited"
    REGENERATE_REQUESTED = "regenerate_requested"


class MilestoneStatus(StrEnum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    SKIPPED = "skipped"


class MessageRole(StrEnum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
    TOOL = "tool"


class AgentExecutionStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class EmbeddingEntityType(StrEnum):
    RESUME = "resume"
    RESUME_VERSION = "resume_version"
    RESUME_PROFILE = "resume_profile"
    SKILL = "skill"
    CAREER_ROLE = "career_role"
    LEARNING_RESOURCE = "learning_resource"
    CONVERSATION_MESSAGE = "conversation_message"


class JobType(StrEnum):
    RESUME_INGESTION = "resume_ingestion"
    RESUME_ANALYSIS = "resume_analysis"
    EMBEDDING_INDEXING = "embedding_indexing"
    CAREER_RECOMMENDATION = "career_recommendation"
    LEARNING_PLAN_GENERATION = "learning_plan_generation"


class JobStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


ALLOWED_RESUME_CONTENT_TYPES: dict[str, ResumeFileFormat] = {
    "application/pdf": ResumeFileFormat.PDF,
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ResumeFileFormat.DOCX,
    "text/plain": ResumeFileFormat.TXT,
}

ALLOWED_RESUME_EXTENSIONS: dict[str, ResumeFileFormat] = {
    ".pdf": ResumeFileFormat.PDF,
    ".docx": ResumeFileFormat.DOCX,
    ".txt": ResumeFileFormat.TXT,
}
