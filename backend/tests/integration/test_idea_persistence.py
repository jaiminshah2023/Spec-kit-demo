"""T021 [US1] Integration test: created ideas persist across a new DB session (SC-001)."""

from sqlalchemy import select

from app.db import SessionLocal
from app.models.idea import Idea


def test_idea_persists_across_sessions(client):
    r = client.post(
        "/api/ideas", json={"title": "Durable idea", "problem_statement": "must survive"}
    )
    idea_id = r.json()["id"]

    # Open a brand-new session (simulating an app restart against the same DB file).
    with SessionLocal() as fresh:
        loaded = fresh.get(Idea, idea_id)
        assert loaded is not None
        assert loaded.title == "Durable idea"
        assert loaded.problem_statement == "must survive"

    # And it's still listed via the API.
    listed = client.get("/api/ideas").json()
    assert any(i["id"] == idea_id for i in listed["items"])
