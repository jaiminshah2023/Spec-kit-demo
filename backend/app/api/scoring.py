"""Scoring-config API: read active config; create a new version (council owner) + recompute."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, require_council_owner
from app.db import get_session
from app.models.scoring_config import ScoringConfig
from app.schemas.scoring import ScoringConfigCreate, ScoringConfigOut
from app.services import audit
from app.services.scoring_config import get_active_config, recompute_all

router = APIRouter(prefix="/api/scoring-config", tags=["scoring"])


@router.get("", response_model=ScoringConfigOut)
def read_active(session: Session = Depends(get_session)):
    config = get_active_config(session)
    if config is None:
        raise HTTPException(status_code=404, detail="No active scoring config")
    return config


@router.post("", response_model=ScoringConfigOut, status_code=201)
def create_config(
    payload: ScoringConfigCreate,
    session: Session = Depends(get_session),
    user: CurrentUser = Depends(require_council_owner),
):
    if payload.w1 + payload.w2 + payload.w3 <= 0:
        raise HTTPException(status_code=400, detail="weights must sum to a positive value")

    # Deactivate prior active config (append-only versions; exactly one active).
    session.execute(update(ScoringConfig).values(is_active=False))
    config = ScoringConfig(
        w1=payload.w1,
        w2=payload.w2,
        w3=payload.w3,
        keywords_wk=payload.keywords_wk,
        keywords_wd=payload.keywords_wd,
        keywords_c=payload.keywords_c,
        is_active=True,
        created_by_id=user.id,
    )
    session.add(config)
    session.flush()
    audit.record(
        session,
        entity_type="scoring_config",
        entity_id=str(config.version),
        action="config_changed",
        actor_id=user.id,
        after={"version": config.version, "w": [config.w1, config.w2, config.w3]},
    )
    session.commit()

    # Recompute all idea scores against the new active config (FR-013).
    recompute_all(session, config, actor_id=user.id)
    return config
