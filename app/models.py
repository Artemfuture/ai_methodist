from uuid import uuid4

from sqlalchemy import JSON, Boolean, CheckConstraint, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def new_id() -> str:
    return str(uuid4())


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('librarian', 'teacher', 'social_worker')", name="ck_users_role"),
        CheckConstraint("email = lower(email)", name="ck_users_email_lower"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_id)
    full_name: Mapped[str] = mapped_column(String(200))
    email: Mapped[str] = mapped_column(String(320), unique=True)
    password_hash: Mapped[str] = mapped_column(Text)
    role: Mapped[str] = mapped_column(String(32))
    org_name: Mapped[str] = mapped_column(String(300))
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")


class Program(Base):
    __tablename__ = "programs"
    __table_args__ = (
        CheckConstraint("age_min >= 0 AND age_max >= age_min", name="ck_programs_age"),
        CheckConstraint("duration_minutes > 0", name="ck_programs_duration"),
        CheckConstraint("status IN ('draft', 'published')", name="ck_programs_status"),
        CheckConstraint(
            "status <> 'published' OR (length(trim(scenario)) > 0 "
            "AND length(trim(description)) > 0 AND length(trim(safety_instructions)) > 0)",
            name="ck_programs_published_complete",
        ),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_id)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    age_min: Mapped[int] = mapped_column(Integer)
    age_max: Mapped[int] = mapped_column(Integer)
    duration_minutes: Mapped[int] = mapped_column(Integer)
    scenario: Mapped[str] = mapped_column(Text)
    tree_type: Mapped[str] = mapped_column(String(100))
    craft_type: Mapped[str] = mapped_column(String(100))
    required_tools: Mapped[list[str]] = mapped_column(JSON)
    safety_instructions: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(16), default="draft", server_default="draft")


class Material(Base):
    __tablename__ = "materials"
    __table_args__ = (
        CheckConstraint("url LIKE 'https://%'", name="ck_materials_https"),
        CheckConstraint(
            "material_type IN "
            "('text','presentation','video','quiz','instruction','photo','supplies')",
            name="ck_materials_type",
        ),
        Index("ix_materials_program_id", "program_id"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_id)
    program_id: Mapped[str] = mapped_column(ForeignKey("programs.id"))
    name: Mapped[str] = mapped_column(String(200))
    material_type: Mapped[str] = mapped_column(String(32))
    url: Mapped[str] = mapped_column(Text)


class TeachingSession(Base):
    """Read model owned by the specialist service; only demo seed writes here."""

    __tablename__ = "teaching_sessions"
    __table_args__ = (
        CheckConstraint("participants_count >= 0", name="ck_sessions_participants"),
        Index("ix_teaching_sessions_program_id", "program_id"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_id)
    program_id: Mapped[str] = mapped_column(ForeignKey("programs.id"))
    specialist_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    participants_count: Mapped[int] = mapped_column(Integer)
