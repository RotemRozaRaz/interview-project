"""Tests for the NoteAuthorizationMiddleware permission enforcement."""


# ── Owner access ──────────────────────────────────────────────────────

def test_owner_can_read_update_delete(client, alice, create_note):
    note = create_note(alice)
    nid = note["id"]
    h = {"Authorization": f"Bearer {alice}"}

    assert client.get(f"/notes/{nid}", headers=h).status_code == 200
    assert client.put(f"/notes/{nid}", json={"title": "X", "content": "Y"},
                      headers=h).status_code == 200
    assert client.delete(f"/notes/{nid}", headers=h).status_code == 204


# ── READ share access ─────────────────────────────────────────────────

def test_read_share_can_get(client, alice, bob, create_note, user_id, share_note):
    note = create_note(alice)
    share_note(alice, note["id"], user_id(bob), "read")

    r = client.get(f"/notes/{note['id']}", headers={"Authorization": f"Bearer {bob}"})
    assert r.status_code == 200


def test_read_share_cannot_update(client, alice, bob, create_note, user_id, share_note):
    note = create_note(alice)
    share_note(alice, note["id"], user_id(bob), "read")

    r = client.put(f"/notes/{note['id']}", json={"title": "Hacked"},
                   headers={"Authorization": f"Bearer {bob}"})
    assert r.status_code == 403


def test_read_share_cannot_delete(client, alice, bob, create_note, user_id, share_note):
    note = create_note(alice)
    share_note(alice, note["id"], user_id(bob), "read")

    r = client.delete(f"/notes/{note['id']}", headers={"Authorization": f"Bearer {bob}"})
    assert r.status_code == 403


# ── EDIT share access ─────────────────────────────────────────────────

def test_edit_share_can_get_and_update(client, alice, bob, create_note, user_id, share_note):
    note = create_note(alice)
    share_note(alice, note["id"], user_id(bob), "edit")
    h = {"Authorization": f"Bearer {bob}"}

    assert client.get(f"/notes/{note['id']}", headers=h).status_code == 200
    assert client.put(f"/notes/{note['id']}", json={"title": "Edited"},
                      headers=h).status_code == 200


def test_edit_share_cannot_delete(client, alice, bob, create_note, user_id, share_note):
    note = create_note(alice)
    share_note(alice, note["id"], user_id(bob), "edit")

    r = client.delete(f"/notes/{note['id']}", headers={"Authorization": f"Bearer {bob}"})
    assert r.status_code == 403


# ── No relation ───────────────────────────────────────────────────────

def test_no_relation_cannot_access(client, alice, bob, create_note):
    """No relation → 404 (not 403) to avoid leaking note existence."""
    note = create_note(alice)
    h = {"Authorization": f"Bearer {bob}"}

    assert client.get(f"/notes/{note['id']}", headers=h).status_code == 404
    assert client.put(f"/notes/{note['id']}", json={"title": "X"},
                      headers=h).status_code == 404
    assert client.delete(f"/notes/{note['id']}", headers=h).status_code == 404


# ── Share management (owner-only) ────────────────────────────────────

def test_only_owner_can_manage_shares(client, alice, bob, create_note, user_id, share_note):
    note = create_note(alice)
    bob_id = user_id(bob)
    share_note(alice, note["id"], bob_id, "edit")
    h = {"Authorization": f"Bearer {bob}"}

    # Bob (edit share) cannot list shares
    assert client.get(f"/notes/{note['id']}/shares", headers=h).status_code == 403
    # Bob cannot create a share
    assert client.post(f"/notes/{note['id']}/shares", json={
        "shared_with_id": 9999, "permission": "read",
    }, headers=h).status_code == 403


# ── Edge cases ────────────────────────────────────────────────────────

def test_nonexistent_note_returns_404(client, alice):
    r = client.get("/notes/9999", headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 404


def test_unauthenticated_gets_error(client, alice, create_note):
    """Without auth header, middleware passes through; HTTPBearer returns 401."""
    note = create_note(alice)
    r = client.get(f"/notes/{note['id']}")
    assert r.status_code == 401


# ── Tag authorization via middleware ──────────────────────────────────

def test_read_share_can_get_tags(client, alice, bob, create_note, create_tag, user_id, share_note):
    note = create_note(alice)
    tag = create_tag(alice, name="visible")
    client.put(f"/notes/{note['id']}/tags", json={"tag_ids": [tag["id"]]},
               headers={"Authorization": f"Bearer {alice}"})
    share_note(alice, note["id"], user_id(bob), "read")

    r = client.get(f"/notes/{note['id']}/tags",
                   headers={"Authorization": f"Bearer {bob}"})
    assert r.status_code == 200
    assert len(r.json()["tags"]) == 1


def test_read_share_cannot_update_tags(client, alice, bob, create_note, create_tag, user_id, share_note):
    note = create_note(alice)
    tag = create_tag(alice, name="x")
    share_note(alice, note["id"], user_id(bob), "read")

    r = client.put(f"/notes/{note['id']}/tags", json={"tag_ids": [tag["id"]]},
                   headers={"Authorization": f"Bearer {bob}"})
    assert r.status_code == 403


def test_edit_share_can_update_tags(client, alice, bob, create_note, create_tag, user_id, share_note):
    note = create_note(alice)
    tag = create_tag(alice, name="taggable")
    share_note(alice, note["id"], user_id(bob), "edit")

    r = client.put(f"/notes/{note['id']}/tags", json={"tag_ids": [tag["id"]]},
                   headers={"Authorization": f"Bearer {bob}"})
    assert r.status_code == 200
