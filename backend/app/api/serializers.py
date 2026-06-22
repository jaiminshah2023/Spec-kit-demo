"""Helpers to serialize ORM Idea instances into API schemas (with tags split by kind)."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.idea import Idea
from app.models.tag import IdeaTag, Tag, TagKind
from app.models.vote import IdeaVote
from app.schemas.idea import IdeaOut, IdeaSummary
from app.schemas.tag import TagOut


def _tags_for(session: Session, idea_id: str) -> list[Tag]:
    tag_ids = session.scalars(select(IdeaTag.tag_id).where(IdeaTag.idea_id == idea_id)).all()
    if not tag_ids:
        return []
    return list(session.scalars(select(Tag).where(Tag.id.in_(tag_ids))).all())


def _vote_count(session: Session, idea_id: str) -> int:
    return int(
        session.scalar(select(func.count(IdeaVote.id)).where(IdeaVote.idea_id == idea_id)) or 0
    )


def to_summary(idea: Idea, *, related: bool = False, vote_count: int = 0) -> IdeaSummary:
    return IdeaSummary(
        id=idea.id,
        title=idea.title,
        source_type=idea.source_type,
        effective_score=idea.effective_score,
        is_overridden=idea.is_overridden,
        stage=idea.stage,
        related=related,
        origin_company=idea.origin_company,
        vote_count=vote_count,
    )


def to_out(session: Session, idea: Idea) -> IdeaOut:
    tags = _tags_for(session, idea.id)
    domain = [TagOut(id=t.id, name=t.name, kind=t.kind) for t in tags if t.kind == TagKind.functional_domain]
    therapeutic = [
        TagOut(id=t.id, name=t.name, kind=t.kind) for t in tags if t.kind == TagKind.therapeutic_unit
    ]
    return IdeaOut(
        id=idea.id,
        title=idea.title,
        source_type=idea.source_type,
        effective_score=idea.effective_score,
        is_overridden=idea.is_overridden,
        stage=idea.stage,
        related=False,
        origin_company=idea.origin_company,
        vote_count=_vote_count(session, idea.id),
        problem_statement=idea.problem_statement,
        source_transcript_id=idea.source_transcript_id,
        computed_score=idea.computed_score,
        score_wk=idea.score_wk,
        score_wd=idea.score_wd,
        score_c=idea.score_c,
        scoring_config_version=idea.scoring_config_version,
        override_score=idea.override_score,
        override_author_id=idea.override_author_id,
        override_reason=idea.override_reason,
        domain_tags=domain,
        therapeutic_tags=therapeutic,
        created_at=idea.created_at,
        updated_at=idea.updated_at,
    )
