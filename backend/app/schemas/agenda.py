from __future__ import annotations

from pydantic import BaseModel


class BoardCard(BaseModel):
    id: str
    title: str
    effective_score: float
    origin_company: str | None = None
    owner_initials: str | None = None
    vote_count: int
    stage: str


class BoardColumn(BaseModel):
    stage: str
    count: int
    cards: list[BoardCard]


class BoardOut(BaseModel):
    columns: list[BoardColumn]


class VoteOut(BaseModel):
    idea_id: str
    vote_count: int
    voted: bool
