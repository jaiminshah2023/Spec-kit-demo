from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_session
from app.models.tag import Tag, TagKind
from app.schemas.tag import TagOut

router = APIRouter(prefix="/api/tags", tags=["tags"])


@router.get("", response_model=list[TagOut])
def list_tags(kind: TagKind | None = None, session: Session = Depends(get_session)):
    stmt = select(Tag)
    if kind is not None:
        stmt = stmt.where(Tag.kind == kind)
    return list(session.scalars(stmt).all())
