"""initial_schema

Revision ID: 0001
Revises:
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "programs",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("age_min", sa.Integer(), nullable=False),
        sa.Column("age_max", sa.Integer(), nullable=False),
        sa.Column("duration_minutes", sa.Integer(), nullable=False),
        sa.Column("scenario", sa.Text(), nullable=False),
        sa.Column("tree_type", sa.String(length=100), nullable=False),
        sa.Column("craft_type", sa.String(length=100), nullable=False),
        sa.Column("required_tools", sa.JSON(), nullable=False),
        sa.Column("safety_instructions", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="draft", nullable=False),
        sa.CheckConstraint(
            "status <> 'published' OR (length(trim(scenario)) > 0 "
            "AND length(trim(description)) > 0 AND length(trim(safety_instructions)) > 0)",
            name="ck_programs_published_complete",
        ),
        sa.CheckConstraint("status IN ('draft', 'published')", name="ck_programs_status"),
        sa.CheckConstraint("age_min >= 0 AND age_max >= age_min", name="ck_programs_age"),
        sa.CheckConstraint("duration_minutes > 0", name="ck_programs_duration"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "users",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("full_name", sa.String(length=200), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column("org_name", sa.String(length=300), nullable=False),
        sa.Column("is_admin", sa.Boolean(), server_default="false", nullable=False),
        sa.CheckConstraint(
            "role IN ('librarian', 'teacher', 'social_worker')", name="ck_users_role"
        ),
        sa.CheckConstraint("email = lower(email)", name="ck_users_email_lower"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )
    op.create_table(
        "materials",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("program_id", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("material_type", sa.String(length=32), nullable=False),
        sa.Column("url", sa.Text(), nullable=False),
        sa.CheckConstraint(
            "material_type IN "
            "('text','presentation','video','quiz','instruction','photo','supplies')",
            name="ck_materials_type",
        ),
        sa.CheckConstraint("url LIKE 'https://%'", name="ck_materials_https"),
        sa.ForeignKeyConstraint(
            ["program_id"],
            ["programs.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_materials_program_id", "materials", ["program_id"], unique=False)
    op.create_table(
        "teaching_sessions",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("program_id", sa.String(length=64), nullable=False),
        sa.Column("specialist_id", sa.String(length=64), nullable=False),
        sa.Column("participants_count", sa.Integer(), nullable=False),
        sa.CheckConstraint("participants_count >= 0", name="ck_sessions_participants"),
        sa.ForeignKeyConstraint(
            ["program_id"],
            ["programs.id"],
        ),
        sa.ForeignKeyConstraint(
            ["specialist_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_teaching_sessions_program_id", "teaching_sessions", ["program_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index("ix_teaching_sessions_program_id", table_name="teaching_sessions")
    op.drop_table("teaching_sessions")
    op.drop_index("ix_materials_program_id", table_name="materials")
    op.drop_table("materials")
    op.drop_table("users")
    op.drop_table("programs")
