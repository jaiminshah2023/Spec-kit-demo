"""T056 [US4] Unit tests for search/filter incl. related-tag expansion."""

from sqlalchemy import select

from app.models.idea import Idea
from app.models.tag import IdeaTag, Tag, TagKind
from app.services.search import index_idea, search_ideas


def _tag(session, name):
    return session.scalars(
        select(Tag).where(Tag.name == name, Tag.kind == TagKind.functional_domain)
    ).first()


def _make_idea(session, title, problem, tag_name=None):
    idea = Idea(title=title, problem_statement=problem)
    session.add(idea)
    session.flush()
    names = []
    if tag_name:
        tag = _tag(session, tag_name)
        session.add(IdeaTag(idea_id=idea.id, tag_id=tag.id))
        names.append(tag.name)
    index_idea(session, idea, names)
    session.commit()
    return idea


def test_freetext_match(session):
    _make_idea(session, "Quantum outreach", "use quantum computing for engagement")
    _make_idea(session, "Boring memo", "scheduling logistics")
    results = search_ideas(session, q="quantum")
    titles = [i.title for i, _ in results]
    assert "Quantum outreach" in titles
    assert "Boring memo" not in titles


def test_tag_filter_exact(session):
    _make_idea(session, "Omni idea", "p", tag_name="Omnichannel Intelligence")
    _make_idea(session, "Patient idea", "p", tag_name="Patient Identification")
    results = search_ideas(session, domains=["Omnichannel Intelligence"])
    titles = {i.title for i, _ in results}
    assert titles == {"Omni idea"}


def test_related_tag_surfacing(session):
    # Omnichannel Intelligence is related to Campaign Measurement Intelligence (seeded).
    _make_idea(session, "Campaign idea", "p", tag_name="Campaign Measurement Intelligence")
    results = search_ideas(session, domains=["Omnichannel Intelligence"], include_related_tags=True)
    surfaced = {i.title: rel for i, rel in results}
    assert "Campaign idea" in surfaced
    assert surfaced["Campaign idea"] is True  # flagged as related


def test_related_tags_can_be_disabled(session):
    _make_idea(session, "Campaign idea", "p", tag_name="Campaign Measurement Intelligence")
    results = search_ideas(session, domains=["Omnichannel Intelligence"], include_related_tags=False)
    assert results == []


def test_empty_state(session):
    _make_idea(session, "Only idea", "p", tag_name="Patient Identification")
    results = search_ideas(session, q="nonexistentterm")
    assert results == []
