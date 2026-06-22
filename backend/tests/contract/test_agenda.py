"""T023 [US2] Contract tests for the agenda board, voting, and export endpoints."""

from tests.conftest import OWNER, VIEWER


def _new_idea(client, title="Board idea", origin="Pfizer"):
    return client.post(
        "/api/ideas",
        json={"title": title, "problem_statement": "p", "origin_company": origin},
    ).json()


def test_board_shape(client):
    _new_idea(client)
    r = client.get("/api/agenda/board")
    assert r.status_code == 200
    cols = r.json()["columns"]
    stages = [c["stage"] for c in cols]
    assert stages == ["harvested", "curated_approved", "scheduled", "discussed"]
    harvested = next(c for c in cols if c["stage"] == "harvested")
    assert harvested["count"] >= 1
    card = harvested["cards"][0]
    assert card["origin_company"] == "Pfizer"
    assert "vote_count" in card and "effective_score" in card


def test_vote_increments_and_is_idempotent(client):
    idea = _new_idea(client)
    first = client.post(f"/api/ideas/{idea['id']}/vote", headers=OWNER).json()
    assert first["vote_count"] == 1 and first["voted"] is True
    again = client.post(f"/api/ideas/{idea['id']}/vote", headers=OWNER).json()
    assert again["vote_count"] == 1 and again["voted"] is False  # same actor


def test_vote_missing_idea_404(client):
    assert client.post("/api/ideas/nope/vote", headers=OWNER).status_code == 404


def test_export_requires_owner_and_returns_markdown(client):
    idea = _new_idea(client, title="Scheduled topic")
    # move to scheduled
    client.post(f"/api/ideas/{idea['id']}/stage", json={"stage": "curated_approved"})
    client.post(f"/api/ideas/{idea['id']}/stage", json={"stage": "scheduled"})

    assert client.get("/api/agenda/export", headers=VIEWER).status_code == 403
    r = client.get("/api/agenda/export", headers=OWNER)
    assert r.status_code == 200
    assert "Scheduled topic" in r.text
