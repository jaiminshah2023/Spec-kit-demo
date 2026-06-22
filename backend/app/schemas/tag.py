from __future__ import annotations

from pydantic import BaseModel

from app.models.tag import TagKind


class TagOut(BaseModel):
    id: str
    name: str
    kind: TagKind
