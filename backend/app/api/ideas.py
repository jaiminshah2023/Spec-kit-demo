"""Ideas API: backlog list/search, CRUD, stage transitions, score override, audit trail."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api import serializers
from app.api.deps import CurrentUser, get_current_user, require_council_owner
from app.db import get_session
from app.models.audit import AuditEntry
from app.models.idea import Idea, IdeaStage, can_transition
from app.models.tag import IdeaTag, Tag
from app.schemas.agenda import VoteOut
from app.schemas.idea import (
    AuditEntryOut,
    IdeaCreate,
    IdeaOut,
    IdeaSummary,
    IdeaUpdate,
    ScoreOverride,
    StageChange,
)
from app.services import agenda as agenda_service
from app.services import audit
from app.services.scoring_config import get_active_config, score_idea_with
from app.services.search import index_idea, search_ideas

router = APIRouter(prefix="/api/ideas", tags=["ideas"])


def _tag_names(session: Session, idea_id: str) -> list[str]:
    tag_ids = session.scalars(select(IdeaTag.tag_id).where(IdeaTag.idea_id == idea_id)).all()
    if not tag_ids:
        return []
    return list(session.scalars(select(Tag.name).where(Tag.id.in_(tag_ids))).all())


def _rescore(session: Session, idea: Idea) -> None:
    config = get_active_config(session)
    if config is not None:
        score_idea_with(idea, config)


@router.get("", response_model=dict)
def list_ideas(
    q: str | None = None,
    domain: list[str] | None = Query(default=None),
    therapeutic_unit: list[str] | None = Query(default=None),
    source_type: str | None = None,
    stage: str | None = None,
    min_score: float | None = None,
    max_score: float | None = None,
    include_related_tags: bool = True,
    session: Session = Depends(get_session),
):
    pairs = search_ideas(
        session,
        q=q,
        domains=domain,
        therapeutic_units=therapeutic_unit,
        source_type=source_type,
        stage=stage,
        min_score=min_score,
        max_score=max_score,
        include_related_tags=include_related_tags,
    )
    items = [serializers.to_summary(idea, related=related) for idea, related in pairs]
    return {"items": [i.model_dump() for i in items], "total": len(items)}


@router.post("", response_model=IdeaOut, status_code=201)
def create_idea(
    payload: IdeaCreate,
    session: Session = Depends(get_session),
    user: CurrentUser = Depends(get_current_user),
):
    idea = Idea(
        title=payload.title.strip(),
        problem_statement=payload.problem_statement.strip(),
        origin_company=(payload.origin_company or None),
    )
    session.add(idea)
    session.flush()

    tag_ids = list(payload.domain_tag_ids) + list(payload.therapeutic_tag_ids)
    for tid in tag_ids:
        if session.get(Tag, tid) is None:
            raise HTTPException(status_code=400, detail=f"Unknown tag id: {tid}")
        session.add(IdeaTag(idea_id=idea.id, tag_id=tid))

    _rescore(session, idea)
    index_idea(session, idea, _tag_names(session, idea.id))
    audit.record(
        session,
        entity_type="idea",
        entity_id=idea.id,
        action="created",
        actor_id=user.id,
        after={"title": idea.title},
    )
    session.commit()
    return serializers.to_out(session, idea)


@router.get("/{idea_id}", response_model=IdeaOut)
def get_idea(idea_id: str, session: Session = Depends(get_session)):
    idea = session.get(Idea, idea_id)
    if idea is None:
        raise HTTPException(status_code=404, detail="Idea not found")
    return serializers.to_out(session, idea)


@router.patch("/{idea_id}", response_model=IdeaOut)
def update_idea(
    idea_id: str,
    payload: IdeaUpdate,
    session: Session = Depends(get_session),
    user: CurrentUser = Depends(get_current_user),
):
    idea = session.get(Idea, idea_id)
    if idea is None:
        raise HTTPException(status_code=404, detail="Idea not found")

    before = {"title": idea.title, "problem_statement": idea.problem_statement}
    if payload.title is not None:
        if not payload.title.strip():
            raise HTTPException(status_code=400, detail="title cannot be empty")
        idea.title = payload.title.strip()
    if payload.problem_statement is not None:
        idea.problem_statement = payload.problem_statement.strip()
    if payload.origin_company is not None:
        idea.origin_company = payload.origin_company or None

    if payload.domain_tag_ids is not None or payload.therapeutic_tag_ids is not None:
        # Replace tag set with provided ids (validate first).
        new_ids = list(payload.domain_tag_ids or []) + list(payload.therapeutic_tag_ids or [])
        for tid in new_ids:
            if session.get(Tag, tid) is None:
                raise HTTPException(status_code=400, detail=f"Unknown tag id: {tid}")
        for it in session.scalars(select(IdeaTag).where(IdeaTag.idea_id == idea.id)).all():
            session.delete(it)
        session.flush()
        for tid in new_ids:
            session.add(IdeaTag(idea_id=idea.id, tag_id=tid))

    _rescore(session, idea)
    session.flush()
    index_idea(session, idea, _tag_names(session, idea.id))
    audit.record(
        session,
        entity_type="idea",
        entity_id=idea.id,
        action="updated",
        actor_id=user.id,
        before=before,
        after={"title": idea.title, "problem_statement": idea.problem_statement},
    )
    session.commit()
    return serializers.to_out(session, idea)


@router.post("/{idea_id}/stage", response_model=IdeaOut)
def change_stage(
    idea_id: str,
    payload: StageChange,
    session: Session = Depends(get_session),
    user: CurrentUser = Depends(get_current_user),
):
    idea = session.get(Idea, idea_id)
    if idea is None:
        raise HTTPException(status_code=404, detail="Idea not found")
    if not can_transition(idea.stage, payload.stage):
        raise HTTPException(
            status_code=400,
            detail=f"Cannot move stage {idea.stage.value} -> {payload.stage.value}",
        )
    before = {"stage": idea.stage.value}
    idea.stage = payload.stage
    audit.record(
        session,
        entity_type="idea",
        entity_id=idea.id,
        action="stage_changed",
        actor_id=user.id,
        before=before,
        after={"stage": idea.stage.value},
    )
    session.commit()
    return serializers.to_out(session, idea)


@router.post("/{idea_id}/score-override", response_model=IdeaOut)
def override_score(
    idea_id: str,
    payload: ScoreOverride,
    session: Session = Depends(get_session),
    user: CurrentUser = Depends(require_council_owner),
):
    idea = session.get(Idea, idea_id)
    if idea is None:
        raise HTTPException(status_code=404, detail="Idea not found")
    if not (0.0 <= payload.override_score <= 100.0):
        raise HTTPException(status_code=400, detail="override_score must be between 0 and 100")

    before = {"override_score": idea.override_score, "computed_score": idea.computed_score}
    idea.override_score = payload.override_score
    idea.override_author_id = user.id
    idea.override_reason = payload.reason
    idea.override_at = datetime.now(timezone.utc)
    audit.record(
        session,
        entity_type="idea",
        entity_id=idea.id,
        action="score_overridden",
        actor_id=user.id,
        before=before,
        after={
            "override_score": idea.override_score,
            "reason": idea.override_reason,
            "computed_score": idea.computed_score,
        },
    )
    session.commit()
    return serializers.to_out(session, idea)


@router.get("/{idea_id}/audit", response_model=list[AuditEntryOut])
def idea_audit(idea_id: str, session: Session = Depends(get_session)):
    if session.get(Idea, idea_id) is None:
        raise HTTPException(status_code=404, detail="Idea not found")
    entries = session.scalars(
        select(AuditEntry)
        .where(AuditEntry.entity_type == "idea", AuditEntry.entity_id == idea_id)
        .order_by(AuditEntry.created_at)
    ).all()
    return list(entries)


@router.post("/{idea_id}/vote", response_model=VoteOut)
def vote_idea(
    idea_id: str,
    session: Session = Depends(get_session),
    user: CurrentUser = Depends(get_current_user),
):
    if session.get(Idea, idea_id) is None:
        raise HTTPException(status_code=404, detail="Idea not found")
    count, voted = agenda_service.add_vote(session, idea_id, user.id)
    return VoteOut(idea_id=idea_id, vote_count=count, voted=voted)
