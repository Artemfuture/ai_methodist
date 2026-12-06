import pytest
from sqlalchemy import select


def test_seed_refuses_to_promote_existing_specialist(db_factory, settings):
    from app.models import User
    from app.seed import seed

    with db_factory() as session:
        session.add(
            User(
                id="owner",
                full_name="Existing specialist",
                email=str(settings.bootstrap_admin_email),
                password_hash="unused",
                role="teacher",
                org_name="Test",
                is_admin=False,
            )
        )
        session.commit()
        with pytest.raises(RuntimeError, match="refusing to promote"):
            seed(session, settings)
        assert session.scalar(select(User).where(User.id == "owner")).is_admin is False


def test_demo_seed_disabled_in_production(db_factory, settings):
    from app.seed import seed

    settings.app_env = "production"
    with db_factory() as session, pytest.raises(RuntimeError, match="disabled"):
        seed(session, settings)


def test_bootstrap_email_can_match_demo_specialist_address(db_factory, settings):
    from app.models import User
    from app.seed import seed
    from app.statistics_repository import read_overview

    settings.bootstrap_admin_email = "specialist1@example.com"
    with db_factory() as session:
        seed(session, settings)
        seed(session, settings)
        admin = session.scalar(select(User).where(User.email == "specialist1@example.com"))
        assert admin.is_admin is True
        assert read_overview(session)["specialists_total"] == 3
