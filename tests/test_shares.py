"""Tests for /notes/{note_id}/shares endpoints."""


def test_create_share(client, alice, bob, create_note, user_id, share_note):
    note = create_note(alice)
    bob_id = user_id(bob)
    share = share_note(alice, note["id"], bob_id)
    assert share["shared_with_id"] == bob_id
    assert share["permission"] == "read"
    assert share["note_id"] == note["id"]


def test_create_share_edit(client, alice, bob, create_note, user_id):
    note = create_note(alice)
    bob_id = user_id(bob)
    r = client.post(f"/notes/{note['id']}/shares", json={
        "shared_with_id": bob_id, "permission": "edit",
    }, headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 201
    assert r.json()["permission"] == "edit"


def test_create_share_with_self(client, alice, create_note, user_id):
    note = create_note(alice)
    alice_id = user_id(alice)
    r = client.post(f"/notes/{note['id']}/shares", json={
        "shared_with_id": alice_id, "permission": "read",
    }, headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 400


def test_create_share_duplicate(client, alice, bob, create_note, user_id, share_note):
    note = create_note(alice)
    bob_id = user_id(bob)
    share_note(alice, note["id"], bob_id)
    r = client.post(f"/notes/{note['id']}/shares", json={
        "shared_with_id": bob_id, "permission": "read",
    }, headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 409


def test_create_share_target_not_found(client, alice, create_note):
    note = create_note(alice)
    r = client.post(f"/notes/{note['id']}/shares", json={
        "shared_with_id": 9999, "permission": "read",
    }, headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 404


def test_list_shares(client, alice, bob, create_note, user_id, share_note):
    note = create_note(alice)
    bob_id = user_id(bob)
    share_note(alice, note["id"], bob_id)
    r = client.get(f"/notes/{note['id']}/shares",
                   headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 200
    shares = r.json()
    assert len(shares) == 1
    assert shares[0]["shared_with_id"] == bob_id


def test_list_shares_empty(client, alice, create_note):
    note = create_note(alice)
    r = client.get(f"/notes/{note['id']}/shares",
                   headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 200
    assert r.json() == []


def test_update_share(client, alice, bob, create_note, user_id, share_note):
    note = create_note(alice)
    bob_id = user_id(bob)
    share = share_note(alice, note["id"], bob_id, "read")
    r = client.patch(f"/notes/{note['id']}/shares/{share['id']}", json={
        "permission": "edit",
    }, headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 200
    assert r.json()["permission"] == "edit"


def test_update_share_not_found(client, alice, create_note):
    note = create_note(alice)
    r = client.patch(f"/notes/{note['id']}/shares/9999", json={
        "permission": "edit",
    }, headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 404


def test_delete_share(client, alice, bob, create_note, user_id, share_note):
    note = create_note(alice)
    bob_id = user_id(bob)
    share = share_note(alice, note["id"], bob_id)
    r = client.delete(f"/notes/{note['id']}/shares/{share['id']}",
                      headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 204
    # Verify it's gone
    r = client.get(f"/notes/{note['id']}/shares",
                   headers={"Authorization": f"Bearer {alice}"})
    assert r.json() == []


def test_delete_share_not_found(client, alice, create_note):
    note = create_note(alice)
    r = client.delete(f"/notes/{note['id']}/shares/9999",
                      headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 404
