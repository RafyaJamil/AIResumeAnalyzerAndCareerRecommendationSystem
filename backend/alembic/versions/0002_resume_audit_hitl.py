"""Add explainable score breakdown/limitations and resume_audit_suggestions HITL table.

Revision ID: 0002_resume_audit_hitl
Revises: 0001_initial_schema
Create Date: 2026-12-23
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002_resume_audit_hitl"
down_revision: str | None = "0001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "resume_analysis",
        sa.Column("score_breakdown", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
    )
    op.add_column(
        "resume_analysis",
        sa.Column("score_limitations", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
    )

    op.create_table(
        "resume_audit_suggestions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("analysis_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("resume_analysis.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("section_name", sa.String(length=120), nullable=False),
        sa.Column("original_text", sa.Text(), nullable=False),
        sa.Column("issue_category", sa.String(length=64), nullable=False),
        sa.Column("severity", sa.String(length=32), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("recommended_improvement", sa.Text(), nullable=False),
        sa.Column("suggested_rewrite", sa.Text(), nullable=False),
        sa.Column("confidence_score", sa.Float(), nullable=False),
        sa.Column("decision_status", sa.String(length=32), nullable=False, server_default="pending"),
        sa.Column("user_edited_text", sa.Text(), nullable=True),
        sa.Column("user_feedback", sa.Text(), nullable=True),
        sa.Column("rewrite_version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("confidence_score >= 0 AND confidence_score <= 1", name="ck_audit_suggestion_confidence_range"),
        sa.CheckConstraint("rewrite_version >= 1", name="ck_audit_suggestion_version_positive"),
    )
    op.create_index("ix_resume_audit_suggestions_analysis_id", "resume_audit_suggestions", ["analysis_id"])
    op.create_index("ix_resume_audit_suggestions_user_id", "resume_audit_suggestions", ["user_id"])
    op.create_index("ix_resume_audit_suggestions_issue_category", "resume_audit_suggestions", ["issue_category"])
    op.create_index("ix_resume_audit_suggestions_severity", "resume_audit_suggestions", ["severity"])
    op.create_index(
        "ix_audit_suggestions_analysis_status",
        "resume_audit_suggestions",
        ["analysis_id", "decision_status"],
    )


def downgrade() -> None:
    op.drop_table("resume_audit_suggestions")
    op.drop_column("resume_analysis", "score_limitations")
    op.drop_column("resume_analysis", "score_breakdown")
