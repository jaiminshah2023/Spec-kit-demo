from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.models.idea import IdeaStage, SourceType
from app.schemas.tag import TagOut


class IdeaCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    problem_statement: str = Field(min_length=1)
    domain_tag_ids: list[str] = Field(default_factory=list)
    therapeutic_tag_ids: list[str] = Field(default_factory=list)
    origin_company: str | None = Field(default=None, max_length=80)


class IdeaUpdate(BaseModel):
    title: str | None = Field(default=None, max_length=200)
    problem_statement: str | None = None
    domain_tag_ids: list[str] | None = None
    therapeutic_tag_ids: list[str] | None = None
    origin_company: str | None = Field(default=None, max_length=80)


class IdeaSummary(BaseModel):
    id: str
    title: str
    source_type: SourceType
    effective_score: float
    is_overridden: bool
    stage: IdeaStage
    related: bool = False
    origin_company: str | None = None
    vote_count: int = 0


class IdeaOut(IdeaSummary):
    problem_statement: str
    source_transcript_id: str | None = None
    computed_score: float
    score_wk: float
    score_wd: float
    score_c: float
    scoring_config_version: int | None = None
    override_score: float | None = None
    override_author_id: str | None = None
    override_reason: str | None = None
    domain_tags: list[TagOut] = Field(default_factory=list)
    therapeutic_tags: list[TagOut] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class StageChange(BaseModel):
    stage: IdeaStage


class ScoreOverride(BaseModel):
    # Range validated in the endpoint so out-of-range returns 400 (per API contract), not 422.
    override_score: float
    reason: str = Field(min_length=1)


class AuditEntryOut(BaseModel):
    id: str
    entity_type: str
    entity_id: str
    action: str
    actor_id: str | None = None
    before: dict | None = None
    after: dict | None = None
    created_at: datetime
