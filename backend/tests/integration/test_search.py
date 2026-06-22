"""T057 [US4] Integration test: combined filters; related-tag surfacing; empty state."""

from tests.conftest import OWNER


def _tag_id(client, name):
    tags = client.get("/api/tags", params={"kind": "functional_domain"}).json()
    return next(t["id"] for t in tags if t["name"] == name)


def _idea(client, title, problem, domain=None):
    body = {"title": title, "problem_statement": problem}
    if domain:
        body["domain_tag_ids"] = [_tag_id(client, domain)]
    return client.post("/api/ideas", json=body).json()


def test_combined_filters(client):
    _idea(client, "Omni A", "quantum engagement", domain="Omnichannel Intelligence")
    _idea(client, "Patient B", "patient finding", domain="Patient Identification")

    # text + domain filter
    r = client.get(
        "/api/ideas",
        params={"q": "quantum", "domain": "Omnichannel Intelligence"},
    ).json()
    assert [i["title"] for i in r["items"]] == ["Omni A"]


def test_related_tag_surfacing(client):
    _idea(client, "Campaign C", "p", domain="Campaign Measurement Intelligence")
    r = client.get(
        "/api/ideas", params={"domain": "Omnichannel Intelligence"}
    ).json()
    surfaced = {i["title"]: i["related"] for i in r["items"]}
    assert surfaced.get("Campaign C") is True


def test_score_range_filter(client):
    idea = _idea(client, "Scored", "p")
    client.post(
        f"/api/ideas/{idea['id']}/score-override",
        json={"override_score": 75, "reason": "x"},
        headers=OWNER,
    )
    hit = client.get("/api/ideas", params={"min_score": 70}).json()
    assert any(i["title"] == "Scored" for i in hit["items"])
    miss = client.get("/api/ideas", params={"min_score": 90}).json()
    assert all(i["title"] != "Scored" for i in miss["items"])


def test_empty_state(client):
    _idea(client, "Only", "p")
    r = client.get("/api/ideas", params={"q": "nonexistentterm"}).json()
    assert r["total"] == 0
    assert r["items"] == []
