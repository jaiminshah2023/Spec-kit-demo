"""Backlog search: FTS5 free-text + structured tag/source/stage/score filters + related tags."""

from __future__ import annotations

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.db import reindex_idea
from app.models.idea import Idea, IdeaStage, SourceType
from app.models.tag import IdeaTag, Tag, TagRelationship


def index_idea(session: Session, idea: Idea, tag_names: list[str]) -> None:
    """Keep the FTS index in sync for one idea."""
    conn = session.connection()
    reindex_idea(
        conn,
        idea_id=idea.id,
        title=idea.title,
        problem_statement=idea.problem_statement,
        tags=" ".join(tag_names),
    )


def _related_tag_ids(session: Session, tag_ids: list[str]) -> set[str]:
    if not tag_ids:
        return set()
    rels = session.scalars(
        select(TagRelationship.related_tag_id).where(TagRelationship.tag_id.in_(tag_ids))
    ).all()
    return set(rels)


def _resolve_tag_ids(session: Session, names: list[str]) -> list[str]:
    if not names:
        return []
    rows = session.scalars(select(Tag.id).where(Tag.name.in_(names))).all()
    return list(rows)


def search_ideas(
    session: Session,
    *,
    q: str | None = None,
    domains: list[str] | None = None,
    therapeutic_units: list[str] | None = None,
    source_type: str | None = None,
    stage: str | None = None,
    min_score: float | None = None,
    max_score: float | None = None,
    include_related_tags: bool = True,
) -> list[tuple[Idea, bool]]:
    """Return (idea, is_related) tuples matching the filters.

    ``is_related`` is True when the idea matched only via a semantically related tag rather
    than an exact tag filter (FR-019 / SC-007).
    """
    # Free-text candidate set via FTS5 (None => all ideas).
    fts_ids: set[str] | None = None
    if q and q.strip():
        conn = session.connection()
        rows = conn.execute(
            text("SELECT idea_id FROM ideas_fts WHERE ideas_fts MATCH :q"),
            {"q": _fts_query(q)},
        ).fetchall()
        fts_ids = {r[0] for r in rows}

    # Resolve requested tag filters and their related tags.
    requested_names = list(domains or []) + list(therapeutic_units or [])
    exact_tag_ids = _resolve_tag_ids(session, requested_names)
    related_tag_ids = _related_tag_ids(session, exact_tag_ids) if include_related_tags else set()
    related_tag_ids -= set(exact_tag_ids)

    stmt = select(Idea)
    if source_type:
        stmt = stmt.where(Idea.source_type == SourceType(source_type))
    if stage:
        stmt = stmt.where(Idea.stage == IdeaStage(stage))
    ideas = session.scalars(stmt).all()

    # Map idea -> set(tag_ids) for tag filtering.
    idea_tags: dict[str, set[str]] = {}
    for it in session.scalars(select(IdeaTag)).all():
        idea_tags.setdefault(it.idea_id, set()).add(it.tag_id)

    results: list[tuple[Idea, bool]] = []
    for idea in ideas:
        if fts_ids is not None and idea.id not in fts_ids:
            continue
        eff = idea.effective_score
        if min_score is not None and eff < min_score:
            continue
        if max_score is not None and eff > max_score:
            continue

        if exact_tag_ids:
            tags_on_idea = idea_tags.get(idea.id, set())
            is_exact = bool(tags_on_idea & set(exact_tag_ids))
            is_related = (not is_exact) and bool(tags_on_idea & related_tag_ids)
            if not (is_exact or is_related):
                continue
            results.append((idea, is_related))
        else:
            results.append((idea, False))

    results.sort(key=lambda pair: pair[0].effective_score, reverse=True)
    return results


def _fts_query(q: str) -> str:
    """Build a safe FTS5 MATCH expression: prefix-match each whitespace token."""
    tokens = [t for t in "".join(c if c.isalnum() else " " for c in q).split() if t]
    if not tokens:
        return '""'
    return " OR ".join(f'{t}*' for t in tokens)
