"""Shared test configuration and fixtures."""
import os

# Environment must be configured BEFORE any app imports
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["JWT_SECRET"] = "test-secret-key-that-is-long-enough-for-hs256"
os.environ["LOG_LEVEL"] = "WARNING"

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

from backend.app.db.base_class import Base
import backend.app.db.base  # noqa: F401 – registers all models on Base.metadata
from backend.app.main import app
from backend.app.api.deps import get_db
import backend.app.middleware.authorization as _auth_mw

# ── In-memory SQLite engine shared across all connections ──────────────
_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)


@event.listens_for(_engine, "connect")
def _enable_foreign_keys(dbapi_conn, _connection_record):
    cursor = dbapi_conn.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


_TestSession = sessionmaker(bind=_engine, autocommit=False, autoflush=False)


# ── Override app DB access to use test database ───────────────────────
def _test_get_db():
    db = _TestSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = _test_get_db
_auth_mw.SessionLocal = _TestSession


# ── Fixtures ──────────────────────────────────────────────────────────
@pytest.fixture(autouse=True)
def _tables():
    """Create all tables before each test, drop after for isolation."""
    Base.metadata.create_all(bind=_engine)
    yield
    Base.metadata.drop_all(bind=_engine)


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def register(client):
    """Callable: registers a user and returns the access token."""
    def _fn(email="alice@test.com", password="password123", display_name="Alice"):
        r = client.post("/auth/register", json={
            "email": email, "password": password, "display_name": display_name,
        })
        assert r.status_code == 201, r.text
        return r.json()["access_token"]
    return _fn


@pytest.fixture
def alice(register):
    """Pre-registered Alice; returns her access token."""
    return register()


@pytest.fixture
def bob(register):
    """Pre-registered Bob; returns his access token."""
    return register(email="bob@test.com", display_name="Bob")


@pytest.fixture
def user_id(client):
    """Callable: returns user ID for a given token (via /me)."""
    def _fn(token):
        r = client.get("/me", headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 200
        return r.json()["id"]
    return _fn


@pytest.fixture
def create_note(client):
    """Callable: creates a note and returns the response JSON."""
    def _fn(token, title="Test Note", content="Some content", pinned=False):
        r = client.post("/notes", json={
            "title": title, "content": content, "pinned": pinned,
        }, headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 201, r.text
        return r.json()
    return _fn


@pytest.fixture
def create_tag(client):
    """Callable: creates a tag and returns the response JSON."""
    def _fn(token, name="work"):
        r = client.post("/tags", json={"name": name},
                        headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 201, r.text
        return r.json()
    return _fn


@pytest.fixture
def share_note(client):
    """Callable: shares a note and returns the response JSON."""
    def _fn(token, note_id, shared_with_id, permission="read"):
        r = client.post(f"/notes/{note_id}/shares", json={
            "shared_with_id": shared_with_id, "permission": permission,
        }, headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 201, r.text
        return r.json()
    return _fn
