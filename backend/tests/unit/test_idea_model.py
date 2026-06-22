"""T022 [US1] Unit tests for the Idea stage state machine + derived fields."""

from app.models.idea import Idea, IdeaStage, can_transition


def test_forward_transitions_allowed():
    assert can_transition(IdeaStage.harvested, IdeaStage.curated_approved)
    assert can_transition(IdeaStage.curated_approved, IdeaStage.scheduled)
    assert can_transition(IdeaStage.scheduled, IdeaStage.discussed)


def test_invalid_transitions_rejected():
    assert not can_transition(IdeaStage.harvested, IdeaStage.scheduled)
    assert not can_transition(IdeaStage.discussed, IdeaStage.harvested)
    assert not can_transition(IdeaStage.curated_approved, IdeaStage.discussed)


def test_effective_score_and_is_overridden():
    idea = Idea(title="t", problem_statement="p", computed_score=42.0)
    assert idea.is_overridden is False
    assert idea.effective_score == 42.0

    idea.override_score = 90.0
    assert idea.is_overridden is True
    assert idea.effective_score == 90.0
    # Override never erases the computed score.
    assert idea.computed_score == 42.0
