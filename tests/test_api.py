import secrets
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from sqlalchemy import select


def register_data(**changes):
    return {
        "full_name": "Иван Иванов",
        "email": "ivan@example.com",
        "password": secrets.token_urlsafe(18),
        "role": "librarian",
        "org_name": "Библиотека",
        **changes,
    }


@pytest.mark.parametrize("role", [[], {}, None, "administrator"])
def test_invalid_role_is_validation_error_not_server_error(client, role):
    response = client.post("/api/v1/auth/register", json=register_data(role=role))
    assert response.status_code == 422


def test_empty_database_statistics(client, admin_headers):
    response = client.get("/api/v1/stats/overview", headers=admin_headers)
    assert response.status_code == 200
    assert response.json() == {
        "programs_total": 0,
        "programs_published": 0,
        "specialists_total": 0,
        "sessions_total": 0,
        "participants_total": 0,
        "top_programs": [],
    }


def test_registration_hashes_password_and_never_grants_admin(client, db_factory):
    from app.models import User
    from app.security import verify_password

    payload = register_data(is_admin=True)
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 201
    assert response.json()["is_admin"] is False
    assert not {"password", "password_hash"} & response.json().keys()
    with db_factory() as session:
        user = session.scalar(select(User).where(User.email == payload["email"]))
        assert user.is_admin is False
        assert user.password_hash.startswith("$argon2id$")
        assert verify_password(payload["password"], user.password_hash)


def test_email_duplicate_is_case_insensitive_409(client):
    assert client.post("/api/v1/auth/register", json=register_data()).status_code == 201
    response = client.post("/api/v1/auth/register", json=register_data(email="IVAN@EXAMPLE.COM"))
    assert response.status_code == 409


@pytest.mark.parametrize("role", ["библиотекарь", "педагог", "сотрудник соцучреждения"])
def test_russian_role_names_are_accepted(client, role):
    assert client.post("/api/v1/auth/register", json=register_data(role=role)).status_code == 201


def test_login_issues_expiring_bearer_token(client, settings):
    data = register_data()
    client.post("/api/v1/auth/register", json=data)
    response = client.post(
        "/api/v1/auth/login", json={"email": data["email"], "password": data["password"]}
    )
    assert response.status_code == 200
    token = response.json()
    assert token["token_type"] == "Bearer"
    assert token["expires_in"] == 3600
    claims = jwt.decode(
        token["access_token"], settings.jwt_secret_key.get_secret_value(), algorithms=["HS256"]
    )
    assert claims["sub"]
    assert claims["exp"] - claims["iat"] == token["expires_in"]


@pytest.mark.parametrize("email", ["ivan@example.com", "missing@example.com"])
def test_wrong_credentials_are_401(client, email):
    client.post("/api/v1/auth/register", json=register_data())
    response = client.post("/api/v1/auth/login", json={"email": email, "password": "wrong"})
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize(
    "method,path,body",
    [
        ("post", "/api/v1/programs", {}),
        ("put", "/api/v1/programs/missing/publish", None),
        ("post", "/api/v1/materials", {}),
        ("get", "/api/v1/stats/overview", None),
    ],
)
def test_all_admin_routes_reject_specialist_with_403(
    client, specialist_headers, method, path, body
):
    assert client.request(method, path, json=body, headers=specialist_headers).status_code == 403


@pytest.mark.parametrize("token", [None, "garbage"])
def test_missing_or_invalid_token_is_401(client, token):
    headers = {} if token is None else {"Authorization": f"Bearer {token}"}
    assert client.get("/api/v1/stats/overview", headers=headers).status_code == 401


def test_expired_token_is_401(client, settings):
    token = jwt.encode(
        {
            "sub": "test_admin",
            "iat": datetime.now(UTC) - timedelta(hours=2),
            "exp": datetime.now(UTC) - timedelta(hours=1),
        },
        settings.jwt_secret_key.get_secret_value(),
        algorithm="HS256",
    )
    assert (
        client.get(
            "/api/v1/stats/overview", headers={"Authorization": f"Bearer {token}"}
        ).status_code
        == 401
    )


def test_jwt_admin_claim_does_not_elevate_specialist(client, settings):
    user = client.post("/api/v1/auth/register", json=register_data()).json()
    now = datetime.now(UTC)
    token = jwt.encode(
        {"sub": user["id"], "iat": now, "exp": now + timedelta(hours=1), "is_admin": True},
        settings.jwt_secret_key.get_secret_value(),
        algorithm="HS256",
    )
    assert (
        client.get(
            "/api/v1/stats/overview", headers={"Authorization": f"Bearer {token}"}
        ).status_code
        == 403
    )


def test_program_lifecycle_and_repeat_publication(client, admin_headers, program_data):
    response = client.post("/api/v1/programs", json=program_data, headers=admin_headers)
    assert response.status_code == 201
    assert response.json()["status"] == "draft"
    path = f"/api/v1/programs/{response.json()['id']}/publish"
    published = client.put(path, headers=admin_headers)
    assert published.status_code == 200
    assert published.json()["status"] == "published"
    assert client.put(path, headers=admin_headers).status_code == 409


def test_publish_lists_missing_fields(client, admin_headers, program_data):
    program_data.update(description="   ", scenario="")
    draft = client.post("/api/v1/programs", json=program_data, headers=admin_headers).json()
    response = client.put(f"/api/v1/programs/{draft['id']}/publish", headers=admin_headers)
    assert response.status_code == 400
    assert response.json()["detail"]["missing_fields"] == ["scenario", "description"]


def test_legacy_empty_safety_is_rejected_at_publication(
    client, admin_headers, program_data, db_factory
):
    from app.models import Program

    draft = client.post("/api/v1/programs", json=program_data, headers=admin_headers).json()
    with db_factory() as session:
        session.get(Program, draft["id"]).safety_instructions = " "
        session.commit()
    response = client.put(f"/api/v1/programs/{draft['id']}/publish", headers=admin_headers)
    assert response.status_code == 400
    assert response.json()["detail"]["missing_fields"] == ["safety_instructions"]


@pytest.mark.parametrize(
    "changes",
    [
        {"age_max": 8},
        {"age_min": -1},
        {"duration_minutes": 0},
        {"safety_instructions": " "},
        {"safety_instructions": None},
        {"required_tools": [""]},
    ],
)
def test_invalid_program_is_422(client, admin_headers, program_data, changes):
    assert (
        client.post(
            "/api/v1/programs", json={**program_data, **changes}, headers=admin_headers
        ).status_code
        == 422
    )


@pytest.mark.parametrize("field", ["age_min", "age_max", "duration_minutes"])
def test_program_integer_overflow_is_422(client, admin_headers, program_data, field):
    program_data[field] = 2_147_483_648
    if field == "age_min":
        program_data["age_max"] = 2_147_483_648
    response = client.post("/api/v1/programs", json=program_data, headers=admin_headers)
    assert response.status_code == 422


@pytest.mark.parametrize("field", ["full_name", "org_name"])
def test_registration_rejects_nul_text(client, field):
    response = client.post("/api/v1/auth/register", json=register_data(**{field: "A\x00B"}))
    assert response.status_code == 422


@pytest.mark.parametrize("field", ["description", "scenario", "safety_instructions", "title"])
def test_program_rejects_nul_text(client, admin_headers, program_data, field):
    program_data[field] = "A\x00B"
    assert (
        client.post("/api/v1/programs", json=program_data, headers=admin_headers).status_code == 422
    )


def test_missing_program_is_404(client, admin_headers):
    assert client.put("/api/v1/programs/missing/publish", headers=admin_headers).status_code == 404
    assert (
        client.post(
            "/api/v1/materials",
            headers=admin_headers,
            json={
                "program_id": "missing",
                "name": "Видео",
                "material_type": "video",
                "url": "https://example.com/video",
            },
        ).status_code
        == 404
    )


def test_material_requires_published_program_and_https(client, admin_headers, program_data):
    program = client.post("/api/v1/programs", json=program_data, headers=admin_headers).json()
    data = {
        "program_id": program["id"],
        "name": "Презентация",
        "material_type": "presentation",
        "url": "https://example.com/slides",
    }
    assert client.post("/api/v1/materials", json=data, headers=admin_headers).status_code == 409
    client.put(f"/api/v1/programs/{program['id']}/publish", headers=admin_headers)
    assert (
        client.post(
            "/api/v1/materials", json={**data, "url": "http://example.com"}, headers=admin_headers
        ).status_code
        == 422
    )
    result = client.post("/api/v1/materials", json=data, headers=admin_headers)
    assert result.status_code == 201
    assert result.json()["program_id"] == program["id"]


@pytest.mark.parametrize("material_type", [[], {}, None, "executable"])
def test_invalid_material_type_is_422(client, admin_headers, material_type):
    response = client.post(
        "/api/v1/materials",
        headers=admin_headers,
        json={
            "program_id": "missing",
            "name": "Test",
            "material_type": material_type,
            "url": "https://example.com/material",
        },
    )
    assert response.status_code == 422


def test_materials_do_not_multiply_statistics(client, db_factory, settings):
    from app.models import Material
    from app.seed import seed
    from app.statistics_repository import read_overview

    with db_factory() as session:
        seed(session, settings)
        session.add_all(
            [
                Material(
                    id=f"extra_{i}",
                    program_id="prg_pine_9_11",
                    name=f"Material {i}",
                    material_type="text",
                    url=f"https://example.com/{i}",
                )
                for i in range(3)
            ]
        )
        session.commit()
        result = read_overview(session)
        assert result["sessions_total"] == 3
        assert result["participants_total"] == 31


def test_seed_is_idempotent_and_overview_matches_pdf(client, db_factory, settings):
    from app.seed import seed

    with db_factory() as session:
        seed(session, settings)
        seed(session, settings)
    token = client.post(
        "/api/v1/auth/login",
        json={
            "email": settings.bootstrap_admin_email,
            "password": settings.bootstrap_admin_password.get_secret_value(),
        },
    ).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    response = client.get("/api/v1/stats/overview", headers=headers)
    assert response.status_code == 200
    assert response.json() == {
        "programs_total": 3,
        "programs_published": 2,
        "specialists_total": 3,
        "sessions_total": 3,
        "participants_total": 31,
        "top_programs": [{"program_id": "prg_pine_9_11", "sessions": 2, "participants": 24}],
    }
    top = client.get("/api/v1/stats/overview?top_limit=10", headers=headers).json()["top_programs"]
    assert top == [
        {"program_id": "prg_pine_9_11", "sessions": 2, "participants": 24},
        {"program_id": "prg_birch_6_8", "sessions": 1, "participants": 7},
    ]
