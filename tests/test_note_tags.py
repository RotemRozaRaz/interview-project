"""Tests for /notes/{note_id}/tags endpoints."""


def test_get_note_tags_empty(client, alice, create_note):
    note = create_note(alice)
    r = client.get(f"/notes/{note['id']}/tags",
                   headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 200
    assert r.json()["tags"] == []


def test_update_note_tags(client, alice, create_note, create_tag):
    note = create_note(alice)
    t1 = create_tag(alice, name="work")
    t2 = create_tag(alice, name="urgent")
    r = client.put(f"/notes/{note['id']}/tags", json={
        "tag_ids": [t1["id"], t2["id"]],
    }, headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 200
    names = sorted(t["name"] for t in r.json()["tags"])
    assert names == ["urgent", "work"]


def test_update_note_tags_deduplicate(client, alice, create_note, create_tag):
    note = create_note(alice)
    tag = create_tag(alice, name="dup")
    r = client.put(f"/notes/{note['id']}/tags", json={
        "tag_ids": [tag["id"], tag["id"], tag["id"]],
    }, headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 200
    assert len(r.json()["tags"]) == 1


def test_update_note_tags_replaces(client, alice, create_note, create_tag):
    note = create_note(alice)
    t1 = create_tag(alice, name="old")
    t2 = create_tag(alice, name="new")
    # Set initial tag
    client.put(f"/notes/{note['id']}/tags", json={"tag_ids": [t1["id"]]},
               headers={"Authorization": f"Bearer {alice}"})
    # Replace with different tag
    r = client.put(f"/notes/{note['id']}/tags", json={"tag_ids": [t2["id"]]},
                   headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 200
    names = [t["name"] for t in r.json()["tags"]]
    assert names == ["new"]


def test_update_note_tags_clear(client, alice, create_note, create_tag):
    note = create_note(alice)
    tag = create_tag(alice, name="temp")
    client.put(f"/notes/{note['id']}/tags", json={"tag_ids": [tag["id"]]},
               headers={"Authorization": f"Bearer {alice}"})
    r = client.put(f"/notes/{note['id']}/tags", json={"tag_ids": []},
                   headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 200
    assert r.json()["tags"] == []


def test_update_note_tags_invalid_id(client, alice, create_note):
    note = create_note(alice)
    r = client.put(f"/notes/{note['id']}/tags", json={"tag_ids": [9999]},
                   headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 400


def test_update_note_tags_other_user_tag(client, alice, bob, create_note, create_tag):
    note = create_note(alice)
    bob_tag = create_tag(bob, name="bobs-tag")
    r = client.put(f"/notes/{note['id']}/tags", json={"tag_ids": [bob_tag["id"]]},
                   headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 400
