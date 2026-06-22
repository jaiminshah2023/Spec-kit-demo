"""Transcript -> ideas extraction service: LLM call, dedup, mapping, audit, scoring."""

from __future__ import annotations

import hashlib

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models._common import utcnow
from app.models.idea import Idea, SourceType
from app.models.tag import IdeaTag, Tag, TagKind
from app.models.transcript import TranscriptStatus, TranscriptSubmission
from app.services import audit, llm
from app.services.scoring import compute_score
from app.services.search import index_idea
from app.services.scoring_config import get_active_config


def normalize_hash(text: str) -> str:
    normalized = " ".join((text or "").split()).lower()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def find_duplicate(session: Session, content_hash: str) -> TranscriptSubmission | None:
    return session.scalars(
        select(TranscriptSubmission).where(TranscriptSubmission.content_hash == content_hash)
    ).first()


def _domain_tag_lookup(session: Session) -> dict[str, Tag]:
    tags = session.scalars(
        select(Tag).where(Tag.kind == TagKind.functional_domain)
    ).all()
    return {t.name.lower(): t for t in tags}


def process_transcript(
    session: Session, submission: TranscriptSubmission, *, actor_id: str | None = None
) -> list[Idea]:
    """Extract ideas from a submission, persist them with provenance, score, audit, index."""
    submission.status = TranscriptStatus.processing
    session.flush()

    domain_lookup = _domain_tag_lookup(session)
    known_domains = [t.name for t in domain_lookup.values()]

    extracted = llm.extract_ideas(submission.raw_text, known_domains)

    config = get_active_config(session)
    created: list[Idea] = []
    seen_titles: set[str] = set()

    for item in extracted:
        title = (item.get("title") or "").strip()[:200]
        problem = (item.get("problem_statement") or "").strip()
        if not title or not problem:
            continue
        key = title.lower()
        if key in seen_titles:
            continue  # dedup within a single transcript (FR-010)
        seen_titles.add(key)

        idea = Idea(
            title=title,
            problem_statement=problem,
            source_type=SourceType.internal_transcript,
            source_transcript_id=submission.id,
        )

        if config is not None:
            result = compute_score(
                f"{title}\n{problem}",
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

        session.add(idea)
        session.flush()

        # Assign matching functional-domain tags from the model output (FR-009 / U1).
        assigned_tag_names: list[str] = []
        for dom in item.get("functional_domains", []) or []:
            tag = domain_lookup.get((dom or "").strip().lower())
            if tag is not None:
                session.add(IdeaTag(idea_id=idea.id, tag_id=tag.id))
                assigned_tag_names.append(tag.name)

        index_idea(session, idea, assigned_tag_names)
        audit.record(
            session,
            entity_type="idea",
            entity_id=idea.id,
            action="created",
            actor_id=actor_id,
            after={"title": title, "source_transcript_id": submission.id},
        )
        created.append(idea)

    submission.status = (
        TranscriptStatus.processed if created else TranscriptStatus.no_ideas_found
    )
    submission.processed_at = utcnow()
    audit.record(
        session,
        entity_type="transcript",
        entity_id=submission.id,
        action="updated",
        actor_id=actor_id,
        after={"status": submission.status.value, "extracted": len(created)},
    )
    session.commit()
    return created
