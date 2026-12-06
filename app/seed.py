"""Idempotent demo fixture; never resets or promotes existing users."""

import secrets

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.database import make_session_factory
from app.models import Material, Program, TeachingSession, User
from app.security import hash_password


def seed(session: Session, settings: Settings) -> None:
    if settings.app_env == "production":
        raise RuntimeError("Demo seed is disabled in production")
    admin_email = str(settings.bootstrap_admin_email).lower()
    admin = session.scalar(select(User).where(User.email == admin_email))
    if admin is not None and not admin.is_admin:
        raise RuntimeError("Bootstrap email belongs to a specialist; refusing to promote it")
    if admin is None:
        session.add(
            User(
                id="demo_admin",
                full_name="Демонстрационный администратор",
                email=admin_email,
                password_hash=hash_password(settings.bootstrap_admin_password.get_secret_value()),
                role="teacher",
                org_name="Демо-платформа",
                is_admin=True,
            )
        )
    demo_hash = hash_password(secrets.token_urlsafe(32))
    used_emails = set(session.scalars(select(User.email))) | {admin_email}
    for i, role in enumerate(("librarian", "teacher", "social_worker"), start=1):
        if session.get(User, f"demo_specialist_{i}") is None:
            email = f"specialist{i}@example.com"
            suffix = 0
            while email in used_emails:
                suffix += 1
                email = f"specialist{i}.demo{suffix}@example.com"
            used_emails.add(email)
            session.add(
                User(
                    id=f"demo_specialist_{i}",
                    full_name=f"Демо-специалист {i}",
                    email=email,
                    password_hash=demo_hash,
                    role=role,
                    org_name=f"Демо-площадка {i}",
                    is_admin=False,
                )
            )
    session.flush()
    for program_id, title, low, high, status in (
        ("prg_pine_9_11", "Сосновая мастерская", 9, 11, "published"),
        ("prg_birch_6_8", "Берёзовые узоры", 6, 8, "published"),
        ("prg_draft_12_14", "Деревянные игрушки", 12, 14, "draft"),
    ):
        if session.get(Program, program_id) is None:
            session.add(
                Program(
                    id=program_id,
                    title=title,
                    description="Учебный мастер-класс по дереву.",
                    age_min=low,
                    age_max=high,
                    duration_minutes=45,
                    scenario="Вводная часть, демонстрация, практика, обсуждение.",
                    tree_type="сосна" if "pine" in program_id else "берёза",
                    craft_type="ручная обработка дерева",
                    required_tools=["наждачная бумага"],
                    safety_instructions=(
                        "Защитные очки. Инструменты только под присмотром ведущего."
                    ),
                    status=status,
                )
            )
    session.flush()
    for i, program_id, specialist_id, participants in (
        (1, "prg_pine_9_11", "demo_specialist_1", 12),
        (2, "prg_pine_9_11", "demo_specialist_2", 12),
        (3, "prg_birch_6_8", "demo_specialist_3", 7),
    ):
        if session.get(TeachingSession, f"demo_session_{i}") is None:
            session.add(
                TeachingSession(
                    id=f"demo_session_{i}",
                    program_id=program_id,
                    specialist_id=specialist_id,
                    participants_count=participants,
                )
            )
    if session.get(Material, "demo_instruction") is None:
        session.add(
            Material(
                id="demo_instruction",
                program_id="prg_pine_9_11",
                name="Демонстрационная инструкция",
                material_type="instruction",
                url="https://example.com/demo-instruction",
            )
        )
    session.commit()


def main() -> None:
    settings = Settings()
    factory = make_session_factory(settings.database_url)
    try:
        with factory() as session:
            seed(session, settings)
        print("Demo seed complete (3 programs, 3 specialists, 3 sessions, 31 participants).")
    finally:
        factory.kw["bind"].dispose()


if __name__ == "__main__":
    main()
