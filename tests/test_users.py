"""Tests for /me endpoint."""


def test_get_me(client, alice):
    r = client.get("/me", headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 200
    data = r.json()
    assert data["email"] == "alice@test.com"
    assert data["display_name"] == "Alice"
    assert "id" in data


def test_get_me_unauthenticated(client):
    r = client.get("/me")
    assert r.status_code == 401
