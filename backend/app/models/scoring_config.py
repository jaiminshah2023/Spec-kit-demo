"""Versioned scoring configuration (keyword sets + vector weights). Append-only versions."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.models._common import utcnow


class ScoringConfig(Base):
    __tablename__ = "scoring_configs"

    version: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    w1: Mapped[float] = mapped_column(Float, nullable=False)
    w2: Mapped[float] = mapped_column(Float, nullable=False)
    w3: Mapped[float] = mapped_column(Float, nullable=False)
    keywords_wk: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    keywords_wd: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    keywords_c: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_by_id: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
