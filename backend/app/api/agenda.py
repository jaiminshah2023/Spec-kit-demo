"""Agenda Board API (feature 002): board projection + meeting-summary export."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, require_council_owner
from app.db import get_session
from app.schemas.agenda import BoardOut
from app.services import agenda as agenda_service
from app.services import audit

router = APIRouter(prefix="/api/agenda", tags=["agenda"])


@router.get("/board", response_model=BoardOut)
def board(
    q: str | None = None,
    origin_company: str | None = None,
    owner: str | None = None,
    session: Session = Depends(get_session),
):
    return {"columns": agenda_service.build_board(session, q=q, origin_company=origin_company, owner=owner)}


@router.get("/export")
def export(
    format: str = "markdown",
    session: Session = Depends(get_session),
    user: CurrentUser = Depends(require_council_owner),
):
    content = agenda_service.export_summary(session, fmt=format)
    audit.record(
        session,
        entity_type="agenda",
        entity_id="scheduled",
        action="agenda_exported",
        actor_id=user.id,
        after={"format": format},
    )
    session.commit()
    return Response(
        content=content,
        media_type="text/markdown",
        headers={"Content-Disposition": "attachment; filename=meeting-summary.md"},
    )
