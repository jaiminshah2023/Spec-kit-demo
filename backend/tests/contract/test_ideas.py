"""T020 [US1] Contract tests for ideas endpoints."""


def _create(client, title="Test idea", problem="A clear problem statement"):
    return client.post("/api/ideas", json={"title": title, "problem_statement": problem})


def test_create_and_get_idea(client):
    r = _create(client)
    assert r.status_code == 201
    body = r.json()
    assert body["title"] == "Test idea"
    assert body["stage"] == "harvested"
    assert "effective_score" in body

    idea_id = body["id"]
    g = client.get(f"/api/ideas/{idea_id}")
    assert g.status_code == 200
    assert g.json()["problem_statement"] == "A clear problem statement"


def test_create_validation_error(client):
    r = client.post("/api/ideas", json={"title": "", "problem_statement": ""})
    assert r.status_code == 422  # pydantic min_length


def test_get_missing_returns_404(client):
    assert client.get("/api/ideas/does-not-exist").status_code == 404


def test_list_ideas_shape(client):
    _create(client, title="One")
    _create(client, title="Two")
    r = client.get("/api/ideas")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 2
    assert isinstance(body["items"], list)


def test_patch_idea(client):
    idea_id = _create(client).json()["id"]
    r = client.patch(f"/api/ideas/{idea_id}", json={"title": "Renamed"})
    assert r.status_code == 200
    assert r.json()["title"] == "Renamed"


def test_stage_transition(client):
    idea_id = _create(client).json()["id"]
    ok = client.post(f"/api/ideas/{idea_id}/stage", json={"stage": "curated_approved"})
    assert ok.status_code == 200
    assert ok.json()["stage"] == "curated_approved"
    # Illegal jump
    bad = client.post(f"/api/ideas/{idea_id}/stage", json={"stage": "discussed"})
    assert bad.status_code == 400


def test_audit_trail_present(client):
    idea_id = _create(client).json()["id"]
    r = client.get(f"/api/ideas/{idea_id}/audit")
    assert r.status_code == 200
    actions = [e["action"] for e in r.json()]
    assert "created" in actions
