"""Tests for note search (by title/content) and tag filtering on GET /notes."""


# ── Text search ───────────────────────────────────────────────────────

def test_search_by_title(client, alice, create_note):
    create_note(alice, title="Meeting notes", content="discuss budget")
    create_note(alice, title="Shopping list", content="buy milk")

    r = client.get("/notes", params={"q": "meeting"},
                   headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 200
    results = r.json()
    assert len(results) == 1
    assert results[0]["title"] == "Meeting notes"


def test_search_by_content(client, alice, create_note):
    create_note(alice, title="Note A", content="important budget review")
    create_note(alice, title="Note B", content="random stuff")

    r = client.get("/notes", params={"q": "budget"},
                   headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 200
    results = r.json()
    assert len(results) == 1
    assert results[0]["title"] == "Note A"


def test_search_case_insensitive(client, alice, create_note):
    create_note(alice, title="IMPORTANT Meeting", content="x")

    r = client.get("/notes", params={"q": "important"},
                   headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 200
    assert len(r.json()) == 1


def test_search_no_results(client, alice, create_note):
    create_note(alice, title="Hello", content="World")

    r = client.get("/notes", params={"q": "nonexistent"},
                   headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 200
    assert r.json() == []


def test_search_only_own_notes(client, alice, bob, create_note):
    create_note(alice, title="Alice secret", content="x")
    create_note(bob, title="Bob secret", content="x")

    r = client.get("/notes", params={"q": "secret"},
                   headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 200
    results = r.json()
    assert len(results) == 1
    assert results[0]["title"] == "Alice secret"


# ── Tag filtering ─────────────────────────────────────────────────────

def test_filter_by_single_tag(client, alice, create_note, create_tag):
    tag = create_tag(alice, name="work")
    n1 = create_note(alice, title="Work note")
    n2 = create_note(alice, title="Personal note")
    client.put(f"/notes/{n1['id']}/tags", json={"tag_ids": [tag["id"]]},
               headers={"Authorization": f"Bearer {alice}"})

    r = client.get("/notes", params={"tag_ids": [tag["id"]]},
                   headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 200
    results = r.json()
    assert len(results) == 1
    assert results[0]["title"] == "Work note"


def test_filter_by_multiple_tags_and_logic(client, alice, create_note, create_tag):
    t1 = create_tag(alice, name="work")
    t2 = create_tag(alice, name="urgent")
    n1 = create_note(alice, title="Both tags")
    n2 = create_note(alice, title="One tag only")

    client.put(f"/notes/{n1['id']}/tags", json={"tag_ids": [t1["id"], t2["id"]]},
               headers={"Authorization": f"Bearer {alice}"})
    client.put(f"/notes/{n2['id']}/tags", json={"tag_ids": [t1["id"]]},
               headers={"Authorization": f"Bearer {alice}"})

    # AND: both tags required → only n1
    r = client.get("/notes", params={"tag_ids": [t1["id"], t2["id"]]},
                   headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 200
    results = r.json()
    assert len(results) == 1
    assert results[0]["title"] == "Both tags"


def test_filter_by_tag_no_match(client, alice, create_note, create_tag):
    tag = create_tag(alice, name="work")
    create_note(alice, title="Untagged note")

    r = client.get("/notes", params={"tag_ids": [tag["id"]]},
                   headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 200
    assert r.json() == []


# ── Combined search + tag filter ──────────────────────────────────────

def test_search_and_tag_filter_combined(client, alice, create_note, create_tag):
    tag = create_tag(alice, name="work")
    n1 = create_note(alice, title="Work meeting", content="x")
    n2 = create_note(alice, title="Work lunch", content="x")
    n3 = create_note(alice, title="Personal meeting", content="x")

    # Tag n1 and n2
    for n in (n1, n2):
        client.put(f"/notes/{n['id']}/tags", json={"tag_ids": [tag["id"]]},
                   headers={"Authorization": f"Bearer {alice}"})

    # "meeting" + work tag → only n1
    r = client.get("/notes", params={"q": "meeting", "tag_ids": [tag["id"]]},
                   headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 200
    results = r.json()
    assert len(results) == 1
    assert results[0]["title"] == "Work meeting"


def test_no_filters_returns_all(client, alice, create_note):
    create_note(alice, title="Note 1")
    create_note(alice, title="Note 2")

    r = client.get("/notes", headers={"Authorization": f"Bearer {alice}"})
    assert r.status_code == 200
    assert len(r.json()) == 2
