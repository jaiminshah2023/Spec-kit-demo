from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.models.transcript import TranscriptStatus


class TranscriptCreate(BaseModel):
    origin_label: str = Field(min_length=1)
    raw_text: str = Field(min_length=1)


class TranscriptOut(BaseModel):
    id: str
    origin_label: str
    status: TranscriptStatus
    submitted_at: datetime
    processed_at: datetime | None = None
    extracted_idea_ids: list[str] = Field(default_factory=list)
