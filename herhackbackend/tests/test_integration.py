from datetime import datetime
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.models.learning import Question
from app.models.student import User
from app.models.topic import Concept, Topic
from config import Settings
from main import app
from routers.auth import create_access_token


@pytest.fixture
def database():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    test_session_factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    yield test_session_factory
    engine.dispose()


@pytest.fixture
def client(database):
    def override_get_db():
        db = database()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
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
        id="12345678-1234-5678-1234-567812345678",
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


def create_student(database, email="student@example.com"):
    db = database()
    student = User(
        email=email,
        full_name="Test Student",
        password_hash="not-used",
        education_level="primary_6",
    )
    db.add(student)
    db.commit()
    db.refresh(student)
    token = create_access_token({"sub": str(student.id)})
    student_id = student.id
    db.close()
    return student_id, {"Authorization": f"Bearer {token}"}


def test_student_profile_is_authenticated_and_updatable(client, database):
    student_id, headers = create_student(database)

    response = client.patch(
        "/api/v1/students/me",
        headers=headers,
        json={"full_name": "Updated Student", "education_level": "secondary_2"},
    )

    assert response.status_code == 200
    assert response.json()["id"] == str(student_id)
    assert response.json()["full_name"] == "Updated Student"
    assert response.json()["education_level"] == "secondary_2"


def test_learning_path_assessment_records_progress(client, database):
    _, headers = create_student(database)

    db = database()
    topic = Topic(title="Fractions", description="Learn fractions", level="primary_6")
    db.add(topic)
    db.flush()
    concept = Concept(topic_id=topic.id, title="Equivalent fractions")
    db.add(concept)
    db.flush()
    question = Question(
        topic_id=topic.id,
        concept_id=concept.id,
        prompt="What is 1/2 as a decimal?",
        question_type="short_answer",
        correct_answer="0.5",
        options=None,
        explanation="Divide 1 by 2.",
    )
    db.add(question)
    db.commit()
    topic_id = str(topic.id)
    question_id = str(question.id)
    db.close()

    paths_response = client.get("/api/v1/learning/paths", headers=headers)
    assert paths_response.status_code == 200
    assert paths_response.json()[0]["title"] == "Fractions"

    session_response = client.post(
        "/api/v1/learning/sessions",
        headers=headers,
        json={"topic_id": topic_id},
    )
    assert session_response.status_code == 201
    session_id = session_response.json()["id"]

    next_question = client.get(
        f"/api/v1/learning/sessions/{session_id}/questions/next",
        headers=headers,
    )
    assert next_question.status_code == 200
    assert next_question.json()["id"] == question_id
    assert "correct_answer" not in next_question.json()

    attempt_response = client.post(
        f"/api/v1/learning/sessions/{session_id}/attempts",
        headers=headers,
        json={
            "question_id": question_id,
            "response": "0.5",
            "response_time_ms": 1200,
        },
    )
    assert attempt_response.status_code == 201
    assert attempt_response.json()["is_correct"] is True
    assert attempt_response.json()["session_complete"] is True

    progress = client.get("/api/v1/learning/paths", headers=headers).json()[0]
    assert progress["answered_count"] == 1
    assert progress["correct_count"] == 1


def test_learning_session_cannot_be_accessed_by_another_student(client, database):
    _, owner_headers = create_student(database, "owner@example.com")
    _, other_headers = create_student(database, "other@example.com")

    db = database()
    topic = Topic(title="Algebra", level="primary_6")
    db.add(topic)
    db.flush()
    concept = Concept(topic_id=topic.id, title="Variables")
    db.add(concept)
    db.flush()
    question = Question(
        topic_id=topic.id,
        concept_id=concept.id,
        prompt="Solve x + 1 = 2",
        question_type="short_answer",
        correct_answer="1",
    )
    db.add(question)
    db.commit()
    topic_id = str(topic.id)
    db.close()

    session_response = client.post(
        "/api/v1/learning/sessions",
        headers=owner_headers,
        json={"topic_id": topic_id},
    )
    session_id = session_response.json()["id"]

    response = client.get(
        f"/api/v1/learning/sessions/{session_id}/questions/next",
        headers=other_headers,
    )

    assert response.status_code == 404
