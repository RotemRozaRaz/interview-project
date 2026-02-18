"""Tests for /notes CRUD endpoints."""


def test_create_note(client, alice):
    r = client.post("/notes", json={
        "title": "My Note", "content": "Hello world",
    }, headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 201
    data = r.json()
    assert data["title"] == "My Note"
    assert data["content"] == "Hello world"
    assert data["pinned"] is False
    assert "id" in data
    assert "owner_id" in data


def test_create_note_pinned(client, alice):
    r = client.post("/notes", json={
        "title": "Pinned", "content": "Important", "pinned": True,
    }, headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 201
    assert r.json()["pinned"] is True


def test_create_note_validation(client, alice):
    h = {"Authorization": f"Bearer {alice}"}
    # Missing title
    assert client.post("/notes", json={"content": "x"}, headers=h).status_code == 422
    # Empty title
    assert client.post("/notes", json={"title": "", "content": "x"}, headers=h).status_code == 422
    # Missing content
    assert client.post("/notes", json={"title": "x"}, headers=h).status_code == 422


def test_list_notes_empty(client, alice):
    r = client.get("/notes", headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 200
    assert r.json() == []


def test_list_notes(client, alice, create_note):
    create_note(alice, title="First")
    create_note(alice, title="Second")
    r = client.get("/notes", headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 200
    titles = [n["title"] for n in r.json()]
    assert "First" in titles
    assert "Second" in titles


def test_list_notes_excludes_other_users(client, alice, bob, create_note):
    create_note(alice, title="Alice Note")
    create_note(bob, title="Bob Note")
    r = client.get("/notes", headers={"Authorization": f"Bearer {alice}"})
    titles = [n["title"] for n in r.json()]
    assert "Alice Note" in titles
    assert "Bob Note" not in titles


def test_get_note(client, alice, create_note):
    note = create_note(alice, title="Fetch Me")
    r = client.get(f"/notes/{note['id']}", headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 200
    assert r.json()["title"] == "Fetch Me"


def test_get_note_not_found(client, alice):
    r = client.get("/notes/9999", headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 404


def test_update_note(client, alice, create_note):
    note = create_note(alice)
    r = client.put(f"/notes/{note['id']}", json={
        "title": "Updated", "content": "New content", "pinned": True,
    }, headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 200
    data = r.json()
    assert data["title"] == "Updated"
    assert data["content"] == "New content"
    assert data["pinned"] is True


def test_update_note_partial(client, alice, create_note):
    note = create_note(alice, title="Original", content="Original content")
    r = client.put(f"/notes/{note['id']}", json={"title": "Changed"},
                   headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 200
    data = r.json()
    assert data["title"] == "Changed"
    assert data["content"] == "Original content"  # unchanged


def test_delete_note(client, alice, create_note):
    note = create_note(alice)
    r = client.delete(f"/notes/{note['id']}", headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 204
    # Verify it's gone
    r = client.get(f"/notes/{note['id']}", headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 404
