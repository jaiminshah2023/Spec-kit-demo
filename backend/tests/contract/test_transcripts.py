"""T034 [US2] Contract tests for transcripts endpoints."""

TRANSCRIPT = (
    "Hello everyone.\n"
    "What if we automate campaign measurement with an AI model?\n"
    "We could leverage Omnichannel Intelligence for field force engagement.\n"
    "Thanks, bye."
)


def test_submit_and_extract(client):
    r = client.post(
        "/api/transcripts", json={"origin_label": "Workshop", "raw_text": TRANSCRIPT}
    )
    assert r.status_code == 202
    body = r.json()
    assert body["status"] == "processed"
    assert len(body["extracted_idea_ids"]) >= 1


def test_dedup_returns_200(client):
    payload = {"origin_label": "Workshop", "raw_text": TRANSCRIPT}
    first = client.post("/api/transcripts", json=payload)
    assert first.status_code == 202
    dup = client.post("/api/transcripts", json=payload)
    assert dup.status_code == 200
    assert dup.json()["id"] == first.json()["id"]


def test_filler_only_no_ideas(client):
    r = client.post(
        "/api/transcripts",
        json={"origin_label": "Standup", "raw_text": "Hi. Good morning. Thanks. Bye."},
    )
    assert r.status_code == 202
    assert r.json()["status"] == "no_ideas_found"
    assert r.json()["extracted_idea_ids"] == []


def test_get_missing_returns_404(client):
    assert client.get("/api/transcripts/nope").status_code == 404
