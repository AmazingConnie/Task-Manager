"""Security regression tests for the Week 10 drill. Written before the fixes."""

import pytest

from app import create_app
from app.extensions import db


@pytest.fixture(autouse=True)
def no_secrets_in_env(monkeypatch):
    monkeypatch.delenv("ADMIN_TOKEN", raising=False)
    monkeypatch.delenv("SECRET_KEY", raising=False)


@pytest.fixture
def admin_client():
    app = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "ADMIN_TOKEN": "test-admin-token",
        }
    )
    with app.app_context():
        yield app.test_client()
        db.session.remove()
        db.drop_all()
        db.engine.dispose()


# ---------- SQL injection: GET /tasks/tagged ----------


def test_tagged_returns_only_matching_tasks(client):
    client.post("/tasks", json={"title": "a", "tags": "work"})
    client.post("/tasks", json={"title": "b", "tags": ["home"]})
    response = client.get("/tasks/tagged", query_string={"tag": "work"})
    assert [t["title"] for t in response.get_json()] == ["a"]


def test_tagged_resists_sql_injection(client):
    client.post("/tasks", json={"title": "a", "tags": "work"})
    client.post("/tasks", json={"title": "b", "tags": "home"})
    response = client.get("/tasks/tagged", query_string={"tag": "x,%' OR 1=1 --"})
    assert response.status_code == 200
    assert response.get_json() == []


def test_tagged_handles_quotes_in_tags(client):
    client.post("/tasks", json={"title": "call", "tags": "o'brien"})
    response = client.get("/tasks/tagged", query_string={"tag": "o'brien"})
    assert response.status_code == 200
    assert [t["title"] for t in response.get_json()] == ["call"]


def test_tagged_treats_wildcards_literally(client):
    client.post("/tasks", json={"title": "a", "tags": "work"})
    response = client.get("/tasks/tagged", query_string={"tag": "%"})
    assert response.get_json() == []


# ---------- Path traversal: GET /attachments/<filename> ----------


def test_attachment_download_works(client):
    response = client.get("/attachments/welcome.txt")
    assert response.status_code == 200
    assert b"Welcome" in response.data
    response.close()


@pytest.mark.parametrize("path", ["..%2Fapp%2Fconfig.py", "../app/config.py", "..%2F.env"])
def test_attachment_path_traversal_is_blocked(client, path):
    response = client.get(f"/attachments/{path}")
    assert response.status_code == 404
    assert b"import os" not in response.data
    assert b"MAILER_API_KEY" not in response.data
    response.close()


# ---------- Admin reset: authentication ----------


def test_reset_rejects_token_in_query_string(admin_client):
    admin_client.post("/tasks", json={"title": "keep me"})
    response = admin_client.post("/admin/reset?token=test-admin-token")
    assert response.status_code == 401
    assert len(admin_client.get("/tasks").get_json()) == 1


def test_reset_rejects_wrong_token(admin_client):
    response = admin_client.post("/admin/reset", headers={"Authorization": "Bearer wrong-token"})
    assert response.status_code == 403


def test_reset_accepts_bearer_token(admin_client):
    admin_client.post("/tasks", json={"title": "delete me"})
    response = admin_client.post(
        "/admin/reset", headers={"Authorization": "Bearer test-admin-token"}
    )
    assert response.status_code == 200
    assert response.get_json() == {"deleted": 1}


def test_old_hardcoded_token_no_longer_works(client):
    client.post("/tasks", json={"title": "keep me"})
    response = client.post(
        "/admin/reset?token=letmein-2026", headers={"Authorization": "Bearer letmein-2026"}
    )
    assert response.status_code == 403
    assert len(client.get("/tasks").get_json()) == 1


# ---------- Secrets come from the environment ----------


def test_secrets_are_read_from_environment(monkeypatch):
    monkeypatch.setenv("ADMIN_TOKEN", "from-env-token")
    monkeypatch.setenv("SECRET_KEY", "from-env-secret")
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
    assert app.config["ADMIN_TOKEN"] == "from-env-token"
    assert app.config["SECRET_KEY"] == "from-env-secret"
    with app.app_context():
        db.engine.dispose()


def test_no_hardcoded_secrets_when_environment_is_empty():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
    assert app.config["ADMIN_TOKEN"] is None
    assert app.config["SECRET_KEY"] is None
    with app.app_context():
        db.engine.dispose()
