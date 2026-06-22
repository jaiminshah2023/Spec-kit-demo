"""T035 [US3] Contract tests for the Expert Directory endpoints."""

from tests.conftest import OWNER, VIEWER

EXPERT = {
    "name": "Dr. Sarah Chen",
    "role": "Principal Data Scientist",
    "organization_type": "internal",
    "location": "Cambridge, MA",
    "availability": "available",
    "featured": True,
    "expertise": ["Machine Learning", "Drug Discovery"],
}


def test_create_requires_owner(client):
    assert client.post("/api/experts", json=EXPERT, headers=VIEWER).status_code == 403
    r = client.post("/api/experts", json=EXPERT, headers=OWNER)
    assert r.status_code == 201
    body = r.json()
    assert body["name"] == "Dr. Sarah Chen"
    assert set(body["expertise"]) == {"Machine Learning", "Drug Discovery"}
    assert body["availability"] == "available"


def test_list_and_filter(client):
    client.post("/api/experts", json=EXPERT, headers=OWNER)
    client.post(
        "/api/experts",
        json={**EXPERT, "name": "David Thompson", "organization_type": "external",
              "availability": "limited", "expertise": ["Cloud Architecture"], "featured": False},
        headers=OWNER,
    )

    all_experts = client.get("/api/experts").json()
    assert all_experts["total"] == 2

    filtered = client.get(
        "/api/experts",
        params={"organization": "internal", "availability": "available",
                "expertise": "Machine Learning"},
    ).json()
    assert [e["name"] for e in filtered["items"]] == ["Dr. Sarah Chen"]

    featured = client.get("/api/experts", params={"featured": "true"}).json()
    assert all(e["featured"] for e in featured["items"])


def test_get_and_404(client):
    created = client.post("/api/experts", json=EXPERT, headers=OWNER).json()
    assert client.get(f"/api/experts/{created['id']}").status_code == 200
    assert client.get("/api/experts/nope").status_code == 404
