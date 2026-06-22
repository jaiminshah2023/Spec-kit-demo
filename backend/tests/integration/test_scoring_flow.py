"""T046 [US3] Integration test: live recompute on edit/config; override preserves computed."""

from tests.conftest import OWNER


def _set_config(client):
    payload = {
        "w1": 1, "w2": 1, "w3": 1,
        "keywords_wk": ["engagement"],
        "keywords_wd": ["model"],
        "keywords_c": ["market"],
    }
    return client.post("/api/scoring-config", json=payload, headers=OWNER)


def test_score_computed_on_create_and_recomputed_on_edit(client):
    _set_config(client)
    # Matches all three vectors -> 100
    idea = client.post(
        "/api/ideas",
        json={"title": "model", "problem_statement": "engagement model market"},
    ).json()
    assert idea["computed_score"] == 100.0

    # Edit so neither title nor problem match any keyword -> recomputes to baseline 0
    edited = client.patch(
        f"/api/ideas/{idea['id']}",
        json={"title": "renamed", "problem_statement": "totally unrelated text"},
    ).json()
    assert edited["computed_score"] == 0.0


def test_config_change_recomputes_existing_ideas(client):
    idea = client.post(
        "/api/ideas", json={"title": "alpha", "problem_statement": "alpha content"}
    ).json()
    # New config whose keywords match the idea
    client.post(
        "/api/scoring-config",
        json={
            "w1": 1, "w2": 1, "w3": 1,
            "keywords_wk": ["alpha"], "keywords_wd": ["alpha"], "keywords_c": ["alpha"],
        },
        headers=OWNER,
    )
    refreshed = client.get(f"/api/ideas/{idea['id']}").json()
    assert refreshed["computed_score"] == 100.0


def test_override_preserves_computed_and_is_reproducible(client):
    _set_config(client)
    idea = client.post(
        "/api/ideas",
        json={"title": "model", "problem_statement": "engagement model market"},
    ).json()
    computed = idea["computed_score"]

    ov = client.post(
        f"/api/ideas/{idea['id']}/score-override",
        json={"override_score": 10, "reason": "deprioritized"},
        headers=OWNER,
    ).json()
    assert ov["computed_score"] == computed  # original preserved
    assert ov["override_score"] == 10
    assert ov["effective_score"] == 10

    # Override is recorded in the audit trail with reason.
    audit = client.get(f"/api/ideas/{idea['id']}/audit").json()
    assert any(e["action"] == "score_overridden" for e in audit)
