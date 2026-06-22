"""Scoring-config helpers: fetch active config and recompute all idea scores."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.idea import Idea
from app.models.scoring_config import ScoringConfig
from app.services import audit
from app.services.scoring import compute_score


def get_active_config(session: Session) -> ScoringConfig | None:
    return session.scalars(
        select(ScoringConfig).where(ScoringConfig.is_active.is_(True))
    ).first()


def score_idea_with(idea: Idea, config: ScoringConfig) -> None:
    result = compute_score(
        f"{idea.title}\n{idea.problem_statement}",
        w1=config.w1,
        w2=config.w2,
        w3=config.w3,
        keywords_wk=config.keywords_wk,
        keywords_wd=config.keywords_wd,
        keywords_c=config.keywords_c,
    )
    idea.computed_score = result.score
    idea.score_wk, idea.score_wd, idea.score_c = result.wk, result.wd, result.c
    idea.scoring_config_version = config.version


def recompute_all(session: Session, config: ScoringConfig, *, actor_id: str | None = None) -> int:
    """Recompute computed_score for every idea against the given config. Returns count."""
    ideas = session.scalars(select(Idea)).all()
    for idea in ideas:
        before = idea.computed_score
        score_idea_with(idea, config)
        audit.record(
            session,
            entity_type="idea",
            entity_id=idea.id,
            action="score_computed",
            actor_id=actor_id,
            before={"computed_score": before},
            after={"computed_score": idea.computed_score, "config_version": config.version},
        )
    session.commit()
    return len(ideas)
