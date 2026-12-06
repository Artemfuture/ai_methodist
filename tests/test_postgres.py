"""Concurrent requests need independent connections, not the transaction fixture."""

import os
import secrets
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete


@pytest.mark.postgres
@pytest.mark.skipif(not os.getenv("TEST_DATABASE_URL"), reason="requires dedicated PostgreSQL DB")
def test_concurrent_publication_returns_one_success_and_one_conflict(settings, program_data):
    from app.database import make_session_factory
    from app.main import create_app
    from app.models import Program, User
    from app.security import create_access_token, hash_password

    settings.database_url = os.environ["TEST_DATABASE_URL"]
    factory = make_session_factory(settings.database_url)
    suffix = uuid4().hex
    user_id, program_id = f"admin_{suffix}", f"program_{suffix}"
    try:
        with factory() as session:
            session.add(
                User(
                    id=user_id,
                    full_name="Concurrency test",
                    email=f"{suffix}@example.com",
                    password_hash=hash_password(secrets.token_urlsafe(24)),
                    role="teacher",
                    org_name="Test",
                    is_admin=True,
                )
            )
            session.add(Program(id=program_id, **program_data, status="draft"))
            session.commit()
        token = create_access_token(user_id, settings)
        app = create_app(settings)
        barrier = Barrier(2)

        def publish():
            with TestClient(app) as client:
                barrier.wait(timeout=10)
                return client.put(
                    f"/api/v1/programs/{program_id}/publish",
                    headers={"Authorization": f"Bearer {token}"},
                ).status_code

        with ThreadPoolExecutor(max_workers=2) as executor:
            responses = list(executor.map(lambda _: publish(), range(2)))
        assert sorted(responses) == [200, 409]
    finally:
        with factory() as session:
            session.execute(delete(Program).where(Program.id == program_id))
            session.execute(delete(User).where(User.id == user_id))
            session.commit()
        factory.kw["bind"].dispose()
