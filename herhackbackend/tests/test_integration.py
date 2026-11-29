from datetime import datetime
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.database import get_db
from config import Settings
from main import app
from routers.auth import create_access_token


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_versioned_health_endpoint(client):
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_development_origin_can_make_cors_preflight(client):
    response = client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"


def test_unconfigured_origin_is_not_allowed(client):
    response = client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": "https://unconfigured.example",
            "Access-Control-Request-Method": "POST",
        },
    )

    assert "access-control-allow-origin" not in response.headers


def test_me_requires_bearer_header_not_query_token(client):
    response = client.get("/api/v1/auth/me?token=not-a-token")

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_me_accepts_a_valid_bearer_token(client):
    user = SimpleNamespace(
        id="student-123",
        email="student@example.com",
        full_name="Test Student",
        education_level="primary_6",
        created_at=datetime(2026, 1, 1),
    )

    class FakeQuery:
        def filter(self, _condition):
            return self

        def first(self):
            return user

    class FakeDatabase:
        def query(self, _model):
            return FakeQuery()

    app.dependency_overrides[get_db] = lambda: FakeDatabase()
    token = create_access_token({"sub": user.id})

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["id"] == user.id


def test_production_requires_a_non_default_secret():
    with pytest.raises(ValueError, match="Set a unique SECRET_KEY"):
        Settings(ENVIRONMENT="production", SECRET_KEY="lumio-development-only-key")
