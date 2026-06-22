"""Contract tests for the conversational backlog Q&A assistant (Pillar 3.3)."""

from tests.conftest import OWNER


def test_assistant_grounds_answer_in_ideas_and_cites_sources(client):
    client.post(
        "/api/ideas",
        json={
            "title": "Omnichannel patient orchestration",
            "problem_statement": "use ai to coordinate omnichannel engagement",
            "origin_company": "Pfizer",
        },
        headers=OWNER,
    )
    r = client.post("/api/assistant/chat", json={"question": "What omnichannel ideas do we have?"})
    assert r.status_code == 200
    body = r.json()
    assert "Omnichannel patient orchestration" in body["answer"]
    assert any(s["type"] == "idea" for s in body["sources"])


def test_assistant_suggests_experts(client):
    client.post(
        "/api/experts",
        json={
            "name": "Dr. Sarah Chen",
            "role": "Principal Data Scientist",
            "organization_type": "internal",
            "availability": "available",
            "expertise": ["Machine Learning"],
        },
        headers=OWNER,
    )
    r = client.post("/api/assistant/chat", json={"question": "Find an expert in machine learning"})
    body = r.json()
    assert "Dr. Sarah Chen" in body["answer"]
    assert any(s["type"] == "expert" for s in body["sources"])


def test_assistant_no_match_returns_guidance(client):
    r = client.post("/api/assistant/chat", json={"question": "zzzznonexistenttopic"})
    assert r.status_code == 200
    assert r.json()["sources"] == []
    assert "couldn't find" in r.json()["answer"].lower()
