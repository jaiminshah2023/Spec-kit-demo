"""T036 [US2] Integration test: transcript -> ideas with provenance; filler -> no ideas."""


def test_ideas_carry_source_attribution(client):
    text = (
        "What if we automate campaign measurement with an AI model?\n"
        "We could build an AI use case for Patient Identification."
    )
    sub = client.post("/api/transcripts", json={"origin_label": "S", "raw_text": text}).json()
    assert sub["status"] == "processed"

    for idea_id in sub["extracted_idea_ids"]:
        idea = client.get(f"/api/ideas/{idea_id}").json()
        assert idea["source_type"] == "internal_transcript"
        assert idea["source_transcript_id"] == sub["id"]


def test_filler_creates_no_ideas(client):
    sub = client.post(
        "/api/transcripts",
        json={"origin_label": "S", "raw_text": "Hello. Thanks all. See you. Bye."},
    ).json()
    assert sub["status"] == "no_ideas_found"
    assert client.get("/api/ideas").json()["total"] == 0
