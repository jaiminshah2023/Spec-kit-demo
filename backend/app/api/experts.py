"""Expert Directory API (feature 002)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, get_current_user, require_council_owner
from app.db import get_session
from app.schemas.expert import ExpertCreate, ExpertOut
from app.services import experts as expert_service

router = APIRouter(prefix="/api/experts", tags=["experts"])


@router.get("", response_model=dict)
def list_experts(
    q: str | None = None,
    organization: str | None = None,
    availability: str | None = None,
    expertise: list[str] | None = Query(default=None),
    featured: bool | None = None,
    session: Session = Depends(get_session),
):
    items = expert_service.list_experts(
        session,
        q=q,
        organization=organization,
        availability=availability,
        expertise=expertise,
        featured=featured,
    )
    return {"items": items, "total": len(items)}


@router.post("", response_model=ExpertOut, status_code=201)
def create_expert(
    payload: ExpertCreate,
    session: Session = Depends(get_session),
    user: CurrentUser = Depends(require_council_owner),
):
    return expert_service.create_expert(session, payload.model_dump(), actor_id=user.id)


@router.get("/{expert_id}", response_model=ExpertOut)
def get_expert(expert_id: str, session: Session = Depends(get_session)):
    data = expert_service.get_expert(session, expert_id)
    if data is None:
        raise HTTPException(status_code=404, detail="Expert not found")
    return data


# get_current_user imported for symmetry / future per-user features
_ = get_current_user
