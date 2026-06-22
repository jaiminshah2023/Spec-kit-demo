"""Idea model + stage state machine."""

from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.models._common import new_uuid, utcnow
from app.models.tag import IdeaTag  # noqa: F401  (ensure join table registered)


class IdeaStage(str, enum.Enum):
    harvested = "harvested"
    curated_approved = "curated_approved"
    scheduled = "scheduled"
    discussed = "discussed"


# Allowed forward transitions for this slice.
STAGE_TRANSITIONS: dict[IdeaStage, set[IdeaStage]] = {
    IdeaStage.harvested: {IdeaStage.curated_approved},
    IdeaStage.curated_approved: {IdeaStage.scheduled},
    IdeaStage.scheduled: {IdeaStage.discussed},
    IdeaStage.discussed: set(),
}


def can_transition(current: IdeaStage, target: IdeaStage) -> bool:
    return target in STAGE_TRANSITIONS.get(current, set())


class SourceType(str, enum.Enum):
    internal_transcript = "internal_transcript"
    news_feed = "news_feed"
    newsletter = "newsletter"


class Idea(Base):
    __tablename__ = "ideas"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_uuid)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    problem_statement: Mapped[str] = mapped_column(Text, nullable=False)

    source_type: Mapped[SourceType] = mapped_column(
        Enum(SourceType, native_enum=False), default=SourceType.internal_transcript, nullable=False
    )
    source_transcript_id: Mapped[str | None] = mapped_column(
        ForeignKey("transcript_submissions.id"), nullable=True
    )
    # feature 002: optional origin/company label shown as a chip on the Agenda Board
    origin_company: Mapped[str | None] = mapped_column(String(80), nullable=True)

    computed_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    score_wk: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    score_wd: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    score_c: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    scoring_config_version: Mapped[int | None] = mapped_column(Integer, nullable=True)

    override_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    override_author_id: Mapped[str | None] = mapped_column(String, nullable=True)
    override_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    override_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    stage: Mapped[IdeaStage] = mapped_column(
        Enum(IdeaStage, native_enum=False), default=IdeaStage.harvested, nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow, onupdate=utcnow, nullable=False
    )

    @property
    def is_overridden(self) -> bool:
        return self.override_score is not None

    @property
    def effective_score(self) -> float:
        return self.override_score if self.override_score is not None else self.computed_score
