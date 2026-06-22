"""Transcripts API: submit for extraction (with dedup) and check status."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, get_current_user
from app.db import get_session
from app.models.idea import Idea
from app.models.transcript import TranscriptSubmission
from app.schemas.transcript import TranscriptCreate, TranscriptOut
from app.services import extraction

router = APIRouter(prefix="/api/transcripts", tags=["transcripts"])


def _to_out(session: Session, sub: TranscriptSubmission) -> TranscriptOut:
    idea_ids = session.scalars(
        select(Idea.id).where(Idea.source_transcript_id == sub.id)
    ).all()
    return TranscriptOut(
        id=sub.id,
        origin_label=sub.origin_label,
        status=sub.status,
        submitted_at=sub.submitted_at,
        processed_at=sub.processed_at,
        extracted_idea_ids=list(idea_ids),
    )


@router.post("", response_model=TranscriptOut)
def submit_transcript(
    payload: TranscriptCreate,
    response: Response,
    session: Session = Depends(get_session),
    user: CurrentUser = Depends(get_current_user),
):
    content_hash = extraction.normalize_hash(payload.raw_text)
    existing = extraction.find_duplicate(session, content_hash)
    if existing is not None:
        # Dedup: return the existing submission with 200 (FR-010).
        response.status_code = 200
        return _to_out(session, existing)

    sub = TranscriptSubmission(
        origin_label=payload.origin_label.strip(),
        raw_text=payload.raw_text,
        content_hash=content_hash,
    )
    session.add(sub)
    session.commit()

    # Process synchronously for this slice (small transcripts). Could move to a worker later.
    extraction.process_transcript(session, sub, actor_id=user.id)
    response.status_code = 202
    return _to_out(session, sub)


@router.get("/{transcript_id}", response_model=TranscriptOut)
def get_transcript(transcript_id: str, session: Session = Depends(get_session)):
    sub = session.get(TranscriptSubmission, transcript_id)
    if sub is None:
        raise HTTPException(status_code=404, detail="Transcript not found")
    return _to_out(session, sub)
