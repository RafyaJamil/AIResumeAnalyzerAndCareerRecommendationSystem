"""Canonical skill taxonomy and extracted resume skill associations."""

from __future__ import annotations

from uuid import UUID

from pgvector.sqlalchemy import Vector
from sqlalchemy import Float, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import SkillCategory
from app.db.base import DEFAULT_EMBEDDING_DIM, Base, TimestampMixin, UUIDPrimaryKeyMixin


class Skill(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "skills"
    __table_args__ = (
        Index(
            "ix_skills_embedding_hnsw",
            "embedding",
            postgresql_using="hnsw",
            postgresql_with={"m": 16, "ef_construction": 64},
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
    )

    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    category: Mapped[str] = mapped_column(
        String(64),
        default=SkillCategory.OTHER.value,
        index=True,
        nullable=False,
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    aliases: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    embedding: Mapped[list[float] | None] = mapped_column(
        Vector(DEFAULT_EMBEDDING_DIM),
        nullable=True,
    )


class ResumeSkill(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "resume_skills"
    __table_args__ = (
        UniqueConstraint("resume_version_id", "skill_id", name="uq_resume_version_skill"),
    )

    resume_version_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("resume_versions.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    skill_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("skills.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)
    proficiency_level: Mapped[float | None] = mapped_column(Float, nullable=True)
    extraction_source: Mapped[str] = mapped_column(String(64), nullable=False)
    evidence_snippet: Mapped[str | None] = mapped_column(Text, nullable=True)

    resume_version: Mapped[ResumeVersion] = relationship(back_populates="skills")  # type: ignore[name-defined]
    skill: Mapped[Skill] = relationship()
