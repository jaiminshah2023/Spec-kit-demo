"""T045 [US3] Contract tests for scoring-config + score-override."""

from tests.conftest import OWNER, VIEWER


def test_get_active_config(client):
    r = client.get("/api/scoring-config")
    assert r.status_code == 200
    assert r.json()["is_active"] is True


def test_create_config_requires_owner(client):
    payload = {
        "w1": 1, "w2": 1, "w3": 1,
        "keywords_wk": ["ai"], "keywords_wd": ["data"], "keywords_c": ["market"],
    }
    forbidden = client.post("/api/scoring-config", json=payload, headers=VIEWER)
    assert forbidden.status_code == 403
    ok = client.post("/api/scoring-config", json=payload, headers=OWNER)
    assert ok.status_code == 201
    assert ok.json()["is_active"] is True


def _new_idea(client):
    return client.post(
        "/api/ideas", json={"title": "AI model", "problem_statement": "automate data with ai"}
    ).json()["id"]


def test_override_owner_only_and_range(client):
    idea_id = _new_idea(client)

    # viewer forbidden
    forbidden = client.post(
        f"/api/ideas/{idea_id}/score-override",
        json={"override_score": 80, "reason": "strategic"},
        headers=VIEWER,
    )
    assert forbidden.status_code == 403

    # out of range -> 400
    bad = client.post(
        f"/api/ideas/{idea_id}/score-override",
        json={"override_score": 150, "reason": "x"},
        headers=OWNER,
    )
    assert bad.status_code == 400

    # valid override
    ok = client.post(
        f"/api/ideas/{idea_id}/score-override",
        json={"override_score": 88, "reason": "leadership priority"},
        headers=OWNER,
    )
    assert ok.status_code == 200
    body = ok.json()
    assert body["override_score"] == 88
    assert body["is_overridden"] is True
    assert body["effective_score"] == 88
    assert body["override_reason"] == "leadership priority"
