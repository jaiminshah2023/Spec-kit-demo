"""T022 [US2] Unit tests for agenda board projection, voting, and export."""

from app.models.idea import Idea, IdeaStage
from app.services import agenda


def _idea(session, title, stage=IdeaStage.harvested, score=0.0, origin=None):
    idea = Idea(title=title, problem_statement="p", stage=stage, computed_score=score,
                origin_company=origin)
    session.add(idea)
    session.commit()
    return idea


def test_board_groups_by_stage(session):
    _idea(session, "A", IdeaStage.harvested)
    _idea(session, "B", IdeaStage.scheduled)
    cols = {c["stage"]: c for c in agenda.build_board(session)}
    assert cols["harvested"]["count"] == 1
    assert cols["scheduled"]["count"] == 1
    assert cols["harvested"]["cards"][0]["title"] == "A"


def test_vote_idempotent(session):
    idea = _idea(session, "Votable")
    c1, voted1 = agenda.add_vote(session, idea.id, "user-1")
    c2, voted2 = agenda.add_vote(session, idea.id, "user-1")  # same actor again
    assert (c1, voted1) == (1, True)
    assert (c2, voted2) == (1, False)
    c3, voted3 = agenda.add_vote(session, idea.id, "user-2")
    assert (c3, voted3) == (2, True)


def test_board_orders_by_votes_then_score(session):
    low = _idea(session, "low", score=10)
    high = _idea(session, "high", score=90)
    # give 'low' more votes than 'high'
    agenda.add_vote(session, low.id, "u1")
    agenda.add_vote(session, low.id, "u2")
    agenda.add_vote(session, high.id, "u1")
    col = next(c for c in agenda.build_board(session) if c["stage"] == "harvested")
    assert [card["title"] for card in col["cards"]] == ["low", "high"]


def test_export_summary_lists_scheduled(session):
    _idea(session, "Sched A", IdeaStage.scheduled, score=50, origin="Pfizer")
    _idea(session, "Harvested B", IdeaStage.harvested)
    md = agenda.export_summary(session)
    assert "Sched A" in md
    assert "Harvested B" not in md
    assert "Pfizer" in md
