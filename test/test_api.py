import pytest


def create_review(client, **overrides):
    body = {"filename": "example.py", "code": "print('hello')\n", "include_ai": False}
    response = client.post("/api/reviews", json=body | overrides)
    assert response.status_code == 201, response.text
    return response.json()


def test_review_roundtrip_and_paginated_history(client):
    first = create_review(client)
    create_review(client, code="print('new version')\n")
    fetched = client.get(f"/api/reviews/{first['id']}")
    assert fetched.json() == first
    history = client.get("/api/reviews?limit=1").json()
    assert history["total"] == 2
    assert len(history["reviews"]) == 1
    assert client.get("/api/reviews?filename=other.py").json()["total"] == 0
    assert client.get("/api/reviews?offset=1").json()["reviews"][0]["id"] == first["id"]


@pytest.mark.parametrize(
    "filename",
    [
        "../escape.py",
        "/tmp/file.py",
        "C:\\file.py",
        "folder/../../secret.py",
        "script.sh",
        "file.py\x00",
        "a//file.py",
    ],
)
def test_rejects_unsafe_or_unsupported_filenames(client, filename):
    response = client.post(
        "/api/reviews", json={"filename": filename, "code": "print(1)"}
    )
    assert response.status_code == 422
    assert client.get("/api/reviews").json()["total"] == 0


@pytest.mark.parametrize(
    "code",
    ["", "   ", "x" * 60001, "abc\x00def"],
    ids=["empty", "blank", "oversized", "null-byte"],
)
def test_invalid_source_is_rejected(client, code):
    assert client.post("/api/reviews", json={"code": code}).status_code == 422


def test_unicode_byte_limit(client):
    assert (
        client.post("/api/reviews", json={"code": "\u00e9" * 55000}).status_code == 413
    )


def test_upload_utf8_file(client):
    response = client.post(
        "/api/reviews/upload",
        files={"file": ("hello.py", b"print('hello')", "text/plain")},
        data={"include_ai": "false"},
    )
    assert response.status_code == 201
    assert response.json()["origin"] == "upload"
    assert response.json()["code"] == "print('hello')"


@pytest.mark.parametrize(
    "content,status",
    [(b"x" * 100001, 413), (b"\xff\xfe\x00", 422)],
    ids=["oversized-upload", "binary-upload"],
)
def test_invalid_upload(client, content, status):
    assert (
        client.post(
            "/api/reviews/upload", files={"file": ("a.py", content)}
        ).status_code
        == status
    )


def test_missing_review_and_chat(client):
    for endpoint in ("/api/reviews/missing", "/api/reviews/missing/chat"):
        assert client.get(endpoint).status_code == 404


def test_disabled_ai_keeps_static_report(client):
    result = create_review(client, include_ai=True)
    assert result["score"] == 100
    assert result["checks"][-1]["status"] == "unavailable"
    assert result["improved_code"] is None


def test_failed_assistant_does_not_save_turn(client):
    result = create_review(client)
    endpoint = f"/api/reviews/{result['id']}/chat"
    assert client.post(endpoint, json={"question": "Explain this"}).status_code == 503
    assert client.get(endpoint).json() == []
    assert client.post(endpoint, json={"question": "  "}).status_code == 422


def test_health_does_not_expose_secrets(client):
    data = client.get("/api/health").json()
    assert data["database"] == "SQLite"
    assert "ai_api_key" not in data
    assert "github_token" not in data


def test_pagination_validation(client):
    assert client.get("/api/reviews?limit=1000").status_code == 422
    assert client.get("/api/reviews?offset=-1").status_code == 422


def test_github_rejects_arbitrary_hosts(client):
    response = client.post(
        "/api/github/tree", json={"repository": "https://example.com/private"}
    )
    assert response.status_code == 400
