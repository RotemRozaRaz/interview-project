"""Tests for /tags endpoints."""


def test_create_tag(client, alice):
    r = client.post("/tags", json={"name": "work"},
                    headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 201
    data = r.json()
    assert data["name"] == "work"
    assert "id" in data


def test_create_tag_duplicate(client, alice, create_tag):
    create_tag(alice, name="work")
    r = client.post("/tags", json={"name": "work"},
                    headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 409


def test_create_tag_empty_name(client, alice):
    r = client.post("/tags", json={"name": ""},
                    headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 422


def test_list_tags_empty(client, alice):
    r = client.get("/tags", headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 200
    assert r.json() == []


def test_list_tags_sorted(client, alice, create_tag):
    create_tag(alice, name="beta")
    create_tag(alice, name="alpha")
    r = client.get("/tags", headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 200
    names = [t["name"] for t in r.json()]
    assert names == ["alpha", "beta"]


def test_tags_user_scoped(client, alice, bob, create_tag):
    create_tag(alice, name="shared-name")
    create_tag(bob, name="shared-name")  # same name, different user → OK

    r = client.get("/tags", headers={"Authorization": f"Bearer {alice}"})
    assert len(r.json()) == 1
    assert r.json()[0]["name"] == "shared-name"

    r = client.get("/tags", headers={"Authorization": f"Bearer {bob}"})
    assert len(r.json()) == 1
    assert r.json()[0]["name"] == "shared-name"
