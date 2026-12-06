"""Exercise the running server over real HTTP. Requires a freshly seeded DB."""

import json
import os
import secrets
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from dotenv import dotenv_values


def main() -> None:
    env = {**dotenv_values(Path(__file__).resolve().parents[1] / ".env"), **os.environ}
    base = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"

    def request(method, path, payload=None, token=None, expected=200):
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        data = json.dumps(payload).encode() if payload is not None else None
        req = Request(base + path, data=data, headers=headers, method=method)
        try:
            response = urlopen(req, timeout=10)
        except HTTPError as exc:
            response = exc
        with response:
            body = json.load(response)
            assert response.status == expected, (method, path, response.status, body)
            return body

    request("GET", "/health")
    admin = request(
        "POST",
        "/api/v1/auth/login",
        {
            "email": env["BOOTSTRAP_ADMIN_EMAIL"],
            "password": env["BOOTSTRAP_ADMIN_PASSWORD"],
        },
    )["access_token"]
    result = request("GET", "/api/v1/stats/overview", token=admin)
    assert result == {
        "programs_total": 3,
        "programs_published": 2,
        "specialists_total": 3,
        "sessions_total": 3,
        "participants_total": 31,
        "top_programs": [{"program_id": "prg_pine_9_11", "sessions": 2, "participants": 24}],
    }
    email, password = f"smoke-{secrets.token_hex(8)}@example.com", secrets.token_urlsafe(24)
    profile = request(
        "POST",
        "/api/v1/auth/register",
        {
            "full_name": "Smoke test",
            "email": email,
            "password": password,
            "role": "teacher",
            "org_name": "Test",
            "is_admin": True,
        },
        expected=201,
    )
    assert profile["is_admin"] is False
    specialist = request("POST", "/api/v1/auth/login", {"email": email, "password": password})
    request("GET", "/api/v1/stats/overview", token=specialist["access_token"], expected=403)
    program = request(
        "POST",
        "/api/v1/programs",
        {
            "title": "Smoke program",
            "description": "Description",
            "age_min": 9,
            "age_max": 11,
            "duration_minutes": 45,
            "scenario": "Scenario",
            "tree_type": "pine",
            "craft_type": "carving",
            "required_tools": ["sandpaper"],
            "safety_instructions": "Use protective glasses.",
        },
        token=admin,
        expected=201,
    )
    material = {
        "program_id": program["id"],
        "name": "Instruction",
        "material_type": "instruction",
        "url": "https://example.com/instruction",
    }
    request("POST", "/api/v1/materials", material, token=admin, expected=409)
    path = f"/api/v1/programs/{program['id']}/publish"
    request("PUT", path, token=admin)
    request("PUT", path, token=admin, expected=409)
    request("POST", "/api/v1/materials", material, token=admin, expected=201)
    print("HTTP smoke passed: exact seeded stats, auth, role guard, program lifecycle, material.")


if __name__ == "__main__":
    main()
