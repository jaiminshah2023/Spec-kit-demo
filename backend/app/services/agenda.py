"""Agenda Board services (feature 002): board projection, voting, meeting-summary export."""

from __future__ import annotations

import re

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.audit import AuditEntry
from app.models.idea import Idea, IdeaStage
from app.models.vote import IdeaVote
from app.services import audit

STAGES = [
    IdeaStage.harvested,
    IdeaStage.curated_approved,
    IdeaStage.scheduled,
    IdeaStage.discussed,
]


def _initials(value: str | None) -> str | None:
    if not value:
        return None
    parts = [p for p in re.split(r"[^A-Za-z0-9]+", value) if p]
    if not parts:
        return None
    letters = "".join(p[0] for p in parts[:2]).upper()
    return letters or None


def vote_counts(session: Session) -> dict[str, int]:
    rows = session.execute(
        select(IdeaVote.idea_id, func.count(IdeaVote.id)).group_by(IdeaVote.idea_id)
    ).all()
    return {idea_id: count for idea_id, count in rows}


def creators(session: Session) -> dict[str, str]:
    """Map idea_id -> the actor that created it (earliest 'created' audit entry)."""
    rows = session.scalars(
        select(AuditEntry)
        .where(AuditEntry.entity_type == "idea", AuditEntry.action == "created")
        .order_by(AuditEntry.created_at)
    ).all()
    out: dict[str, str] = {}
    for entry in rows:
        out.setdefault(entry.entity_id, entry.actor_id or "")
    return out


def build_board(
    session: Session,
    *,
    q: str | None = None,
    origin_company: str | None = None,
    owner: str | None = None,
) -> list[dict]:
    ideas = session.scalars(select(Idea)).all()
    counts = vote_counts(session)
    created_by = creators(session)

    ql = (q or "").strip().lower()
    columns: list[dict] = []
    for stage in STAGES:
        cards = []
        for idea in ideas:
            if idea.stage != stage:
                continue
            owner_actor = created_by.get(idea.id, "")
            if ql and ql not in idea.title.lower() and ql not in (idea.problem_statement or "").lower():
                continue
            if origin_company and (idea.origin_company or "") != origin_company:
                continue
            if owner and owner_actor != owner:
                continue
            cards.append(
                {
                    "id": idea.id,
                    "title": idea.title,
                    "effective_score": idea.effective_score,
                    "origin_company": idea.origin_company,
                    "owner_initials": _initials(owner_actor),
                    "vote_count": counts.get(idea.id, 0),
                    "stage": idea.stage.value,
                }
            )
        cards.sort(key=lambda c: (c["vote_count"], c["effective_score"]), reverse=True)
        columns.append({"stage": stage.value, "count": len(cards), "cards": cards})
    return columns


def add_vote(session: Session, idea_id: str, actor_id: str) -> tuple[int, bool]:
    """Idempotent up-vote. Returns (vote_count, voted_now)."""
    existing = session.scalars(
        select(IdeaVote).where(IdeaVote.idea_id == idea_id, IdeaVote.actor_id == actor_id)
    ).first()
    voted_now = False
    if existing is None:
        session.add(IdeaVote(idea_id=idea_id, actor_id=actor_id))
        session.flush()
        voted_now = True
        count = session.scalar(
            select(func.count(IdeaVote.id)).where(IdeaVote.idea_id == idea_id)
        )
        audit.record(
            session,
            entity_type="idea",
            entity_id=idea_id,
            action="idea_voted",
            actor_id=actor_id,
            after={"vote_count": count},
        )
        session.commit()
    count = session.scalar(select(func.count(IdeaVote.id)).where(IdeaVote.idea_id == idea_id))
    return int(count or 0), voted_now


def export_summary(session: Session, fmt: str = "markdown") -> str:
    """Generate a meeting summary of the Scheduled column (deterministic, no LLM)."""
    counts = vote_counts(session)
    scheduled = session.scalars(
        select(Idea).where(Idea.stage == IdeaStage.scheduled)
    ).all()
    scheduled.sort(key=lambda i: (counts.get(i.id, 0), i.effective_score), reverse=True)

    lines = ["# AI Tech Think Tank Council — Meeting Agenda", ""]
    if not scheduled:
        lines.append("_No ideas are currently scheduled._")
    for i, idea in enumerate(scheduled, 1):
        origin = f" · {idea.origin_company}" if idea.origin_company else ""
        lines.append(
            f"{i}. **{idea.title}** — score {idea.effective_score:.1f} · "
            f"votes {counts.get(idea.id, 0)}{origin}"
        )
    return "\n".join(lines) + "\n"
