"""Tests for /auth endpoints (register, login)."""


def test_register(client):
    r = client.post("/auth/register", json={
        "email": "new@test.com",
        "password": "password123",
        "display_name": "New User",
    })
    assert r.status_code == 201
    data = r.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_register_duplicate_email(client, alice):
    r = client.post("/auth/register", json={
        "email": "alice@test.com",
        "password": "password123",
        "display_name": "Alice Again",
    })
    assert r.status_code == 409


def test_register_invalid_email(client):
    r = client.post("/auth/register", json={
        "email": "not-an-email",
        "password": "password123",
        "display_name": "Bad",
    })
    assert r.status_code == 422


def test_register_short_password(client):
    r = client.post("/auth/register", json={
        "email": "x@test.com",
        "password": "short",
        "display_name": "X",
    })
    assert r.status_code == 422


def test_register_missing_fields(client):
    r = client.post("/auth/register", json={
        "email": "x@test.com",
        "password": "password123",
    })
    assert r.status_code == 422


def test_login(client, alice):
    r = client.post("/auth/login", json={
        "email": "alice@test.com",
        "password": "password123",
    })
    assert r.status_code == 200
    data = r.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_login_wrong_password(client, alice):
    r = client.post("/auth/login", json={
        "email": "alice@test.com",
        "password": "wrongpassword",
    })
    assert r.status_code == 401


def test_login_nonexistent_user(client):
    r = client.post("/auth/login", json={
        "email": "ghost@test.com",
        "password": "password123",
    })
    assert r.status_code == 401
