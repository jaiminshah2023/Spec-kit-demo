"""Transcript submission model."""

from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.models._common import new_uuid, utcnow


class TranscriptStatus(str, enum.Enum):
    received = "received"
    processing = "processing"
    processed = "processed"
    failed = "failed"
    no_ideas_found = "no_ideas_found"


class TranscriptSubmission(Base):
    __tablename__ = "transcript_submissions"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_uuid)
    origin_label: Mapped[str] = mapped_column(String, nullable=False)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    content_hash: Mapped[str] = mapped_column(String, nullable=False, index=True)
    status: Mapped[TranscriptStatus] = mapped_column(
        Enum(TranscriptStatus, native_enum=False),
        default=TranscriptStatus.received,
        nullable=False,
    )
    submitted_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
