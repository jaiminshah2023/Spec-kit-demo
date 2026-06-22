from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class ScoringConfigCreate(BaseModel):
    w1: float = Field(ge=0)
    w2: float = Field(ge=0)
    w3: float = Field(ge=0)
    keywords_wk: list[str] = Field(default_factory=list)
    keywords_wd: list[str] = Field(default_factory=list)
    keywords_c: list[str] = Field(default_factory=list)


class ScoringConfigOut(BaseModel):
    version: int
    w1: float
    w2: float
    w3: float
    keywords_wk: list[str]
    keywords_wd: list[str]
    keywords_c: list[str]
    is_active: bool
    created_at: datetime
