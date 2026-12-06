import os
import secrets

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


@pytest.fixture
def settings():
    from app.config import Settings

    return Settings(
        _env_file=None,
        database_url="sqlite+pysqlite:///:memory:",
        jwt_secret_key=secrets.token_urlsafe(48),
        app_env="test",
        bootstrap_admin_email="admin@example.com",
        bootstrap_admin_password=secrets.token_urlsafe(24),
    )


@pytest.fixture
def db_engine():
    from app.models import Base

    url = os.getenv("TEST_DATABASE_URL")
    if url:
        # A transaction per test keeps the migrated, dedicated test DB unchanged.
        engine = create_engine(url)
        yield engine
    else:
        engine = create_engine(
            "sqlite+pysqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(engine)
        yield engine
    engine.dispose()


@pytest.fixture
def db_factory(db_engine):
    with db_engine.connect() as connection:
        transaction = connection.begin()
        factory = sessionmaker(bind=connection, join_transaction_mode="create_savepoint")
        yield factory
        transaction.rollback()


@pytest.fixture
def client(settings, db_factory):
    from app.database import get_db
    from app.main import create_app

    app = create_app(settings)

    def override_db():
        with db_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def admin_headers(client, db_factory, settings):
    from app.models import User
    from app.security import hash_password

    with db_factory() as session:
        session.add(
            User(
                id="test_admin",
                full_name="Administrator",
                email=settings.bootstrap_admin_email,
                password_hash=hash_password(settings.bootstrap_admin_password.get_secret_value()),
                role="teacher",
                org_name="Demo",
                is_admin=True,
            )
        )
        session.commit()
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": settings.bootstrap_admin_email,
            "password": settings.bootstrap_admin_password.get_secret_value(),
        },
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def specialist_headers(client):
    password = secrets.token_urlsafe(18)
    data = {
        "full_name": "Test Specialist",
        "email": "teacher@example.com",
        "password": password,
        "role": "teacher",
        "org_name": "School",
    }
    assert client.post("/api/v1/auth/register", json=data).status_code == 201
    token = client.post(
        "/api/v1/auth/login",
        json={
            "email": data["email"],
            "password": password,
        },
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def program_data():
    return {
        "title": "Сосновая мастерская",
        "description": "Учимся работать с деревом",
        "age_min": 9,
        "age_max": 11,
        "duration_minutes": 45,
        "scenario": "Знакомство, практика, подведение итогов",
        "tree_type": "сосна",
        "craft_type": "резьба",
        "required_tools": ["наждачная бумага"],
        "safety_instructions": "Использовать защитные очки и работать под присмотром.",
    }
