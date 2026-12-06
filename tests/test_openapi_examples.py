import pytest


def schema_example(document, schema):
    while "$ref" in schema:
        schema = document["components"]["schemas"][schema["$ref"].rsplit("/", 1)[1]]
    assert schema.get("examples"), "Swagger must have an explicit, usable example"
    return schema["examples"][0]


def test_documented_request_examples_work(client, admin_headers, db_factory, settings):
    from app.seed import seed

    with db_factory() as session:
        seed(session, settings)
    document = client.get("/openapi.json").json()

    def body(path):
        schema = document["paths"][path]["post"]["requestBody"]["content"]["application/json"][
            "schema"
        ]
        return schema_example(document, schema)

    registered = client.post("/api/v1/auth/register", json=body("/api/v1/auth/register"))
    assert registered.status_code == 201
    login = client.post("/api/v1/auth/login", json=body("/api/v1/auth/login"))
    assert login.status_code == 200
    program = client.post("/api/v1/programs", json=body("/api/v1/programs"), headers=admin_headers)
    assert program.status_code == 201
    assert program.json()["status"] == "draft"
    published = client.put(
        f"/api/v1/programs/{program.json()['id']}/publish", headers=admin_headers
    )
    assert published.status_code == 200
    material = client.post(
        "/api/v1/materials", json=body("/api/v1/materials"), headers=admin_headers
    )
    assert material.status_code == 201


@pytest.mark.parametrize(
    "method,path,status",
    [
        ("post", "/api/v1/auth/register", "201"),
        ("post", "/api/v1/auth/login", "200"),
        ("post", "/api/v1/programs", "201"),
        ("put", "/api/v1/programs/{program_id}/publish", "200"),
        ("post", "/api/v1/materials", "201"),
        ("get", "/api/v1/stats/overview", "200"),
        ("get", "/health", "200"),
    ],
)
def test_success_response_examples_are_valid(client, method, path, status):
    from app import schemas

    document = client.get("/openapi.json").json()
    media = document["paths"][path][method]["responses"][status]["content"]["application/json"]
    schema = media["schema"]
    example = media["example"] if "example" in media else schema_example(document, schema)
    model = getattr(schemas, schema["$ref"].rsplit("/", 1)[1])
    model.model_validate(example)
    if method == "put":
        assert example["status"] == "published"
