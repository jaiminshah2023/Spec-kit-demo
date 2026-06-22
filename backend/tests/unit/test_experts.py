"""T034 [US3] Unit tests for expert filtering."""

from app.services import experts


def _add(session, name, org, avail, skills, featured=False):
    return experts.create_expert(
        session,
        {
            "name": name,
            "role": "Role",
            "organization_type": org,
            "availability": avail,
            "featured": featured,
            "expertise": skills,
        },
        actor_id="seed",
    )


def test_filter_by_org_availability_and_expertise(session):
    _add(session, "Internal Available ML", "internal", "available", ["Machine Learning"])
    _add(session, "External Available ML", "external", "available", ["Machine Learning"])
    _add(session, "Internal Limited CV", "internal", "limited", ["Computer Vision"])

    res = experts.list_experts(
        session, organization="internal", availability="available",
        expertise=["Machine Learning"],
    )
    assert [e["name"] for e in res] == ["Internal Available ML"]


def test_name_search(session):
    _add(session, "Dr. Sarah Chen", "internal", "available", ["ML"])
    _add(session, "David Thompson", "external", "available", ["Cloud"])
    res = experts.list_experts(session, q="sarah")
    assert [e["name"] for e in res] == ["Dr. Sarah Chen"]


def test_featured_first_ordering(session):
    _add(session, "Zeta", "internal", "available", [], featured=False)
    _add(session, "Alpha Featured", "internal", "available", [], featured=True)
    res = experts.list_experts(session)
    assert res[0]["name"] == "Alpha Featured"
