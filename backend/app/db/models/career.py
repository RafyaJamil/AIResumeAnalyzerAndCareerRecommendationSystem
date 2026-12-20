"""Career path catalog, required skills, and recommendation results."""

from __future__ import annotations

from uuid import UUID

from pgvector.sqlalchemy import Vector
from sqlalchemy import Float, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import SkillImportance
from app.db.base import DEFAULT_EMBEDDING_DIM, Base, TimestampMixin, UUIDPrimaryKeyMixin


class CareerPath(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "career_paths"
    __table_args__ = (
        Index(
            "ix_career_paths_embedding_hnsw",
            "embedding",
            postgresql_using="hnsw",
            postgresql_with={"m": 16, "ef_construction": 64},
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
    )

    slug: Mapped[str] = mapped_column(String(160), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    domain: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    seniority_level: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    typical_responsibilities: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    embedding: Mapped[list[float] | None] = mapped_column(
        Vector(DEFAULT_EMBEDDING_DIM),
        nullable=True,
    )
    embedding_model: Mapped[str | None] = mapped_column(String(160), nullable=True)

    required_skills: Mapped[list[CareerPathSkill]] = relationship(
        back_populates="career_path",
        cascade="all, delete-orphan",
    )


class CareerPathSkill(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "career_path_skills"
    __table_args__ = (
        UniqueConstraint("career_path_id", "skill_id", name="uq_career_path_skill"),
    )

    career_path_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("career_paths.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    skill_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("skills.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    importance: Mapped[str] = mapped_column(
        String(32),
        default=SkillImportance.REQUIRED.value,
        nullable=False,
    )
    weight: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    target_proficiency: Mapped[float] = mapped_column(Float, default=0.7, nullable=False)

    career_path: Mapped[CareerPath] = relationship(back_populates="required_skills")
    skill: Mapped[Skill] = relationship()  # type: ignore[name-defined]


class CareerRecommendation(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "career_recommendations"
    __table_args__ = (
        UniqueConstraint(
            "resume_version_id",
            "career_path_id",
            name="uq_recommendation_version_career",
        ),
    )

    user_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    resume_version_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("resume_versions.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    career_path_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("career_paths.id", ondelete="CASCADE"),
        nullable=False,
    )
    overall_match_score: Mapped[float] = mapped_column(Float, nullable=False)
    semantic_similarity_score: Mapped[float] = mapped_column(Float, nullable=False)
    skill_overlap_score: Mapped[float] = mapped_column(Float, nullable=False)
    rationale: Mapped[str | None] = mapped_column(Text, nullable=True)
    score_breakdown: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)

    career_path: Mapped[CareerPath] = relationship()
