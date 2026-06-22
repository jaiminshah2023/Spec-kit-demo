"""experts + idea votes + idea.origin_company (feature 002)

Revision ID: 0002_experts_votes_origin
Revises: 0001_initial
Create Date: 2026-06-19

Additive migration: creates the Expert domain tables + idea_votes, adds the optional
ideas.origin_company column (batch ALTER for SQLite), and seeds a few sample experts.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from app.db import Base
import app.models  # noqa: F401  (register all tables, incl. new ones)

revision: str = "0002_experts_votes_origin"
down_revision: str | None = "0001_initial"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_NEW_TABLES = ["experts", "expert_expertise", "expert_ideas", "idea_votes"]

_SAMPLE_EXPERTS = [
    ("Dr. Sarah Chen", "Principal Data Scientist", "internal", "Cambridge, MA",
     "available", True, ["Machine Learning", "Drug Discovery"]),
    ("Dr. Michael Rodriguez", "AI Research Director", "internal", "New York, NY",
     "limited", True, ["Natural Language Processing", "Large Language Models"]),
    ("Dr. Emily Watson", "Senior ML Engineer", "internal", "Boston, MA",
     "available", True, ["Computer Vision", "Medical Imaging", "Deep Learning"]),
    ("Dr. Robert Kim", "AI Ethics Researcher", "external", "Palo Alto, CA",
     "available", True, ["AI Ethics", "Bias Detection"]),
    ("David Thompson", "Senior Software Architect", "external", "Austin, TX",
     "available", False, ["System Architecture", "Cloud Architecture", "AI Security"]),
    ("Dr. Amanda Foster", "Computational Biology Director", "internal", "Cambridge, MA",
     "unavailable", False, ["Genomics", "Bioinformatics", "Machine Learning"]),
    ("Dr. Carlos Martinez", "AI Regulatory Expert", "external", "Bethesda, MD",
     "available", False, ["Regulatory Compliance", "FDA Guidelines", "AI Validation"]),
]


def _seed_experts(bind) -> None:
    experts_tbl = sa.table(
        "experts",
        sa.column("id"), sa.column("name"), sa.column("role"),
        sa.column("organization_type"), sa.column("location"),
        sa.column("availability"), sa.column("featured"), sa.column("invitation_status"),
        sa.column("created_at", sa.DateTime), sa.column("updated_at", sa.DateTime),
    )
    expertise_tbl = sa.table(
        "expert_expertise", sa.column("id"), sa.column("expert_id"), sa.column("label")
    )
    import datetime
    ts = datetime.datetime(2026, 6, 19, 0, 0, 0)
    expert_rows, expertise_rows = [], []
    for name, role, org, loc, avail, feat, skills in _SAMPLE_EXPERTS:
        eid = str(uuid.uuid4())
        expert_rows.append({
            "id": eid, "name": name, "role": role, "organization_type": org,
            "location": loc, "availability": avail, "featured": feat,
            "invitation_status": "none", "created_at": ts, "updated_at": ts,
        })
        for label in skills:
            expertise_rows.append({"id": str(uuid.uuid4()), "expert_id": eid, "label": label})
    op.bulk_insert(experts_tbl, expert_rows)
    op.bulk_insert(expertise_tbl, expertise_rows)


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    # Create the new tables (skipped if already present — `create_all` is checkfirst).
    # NOTE: feature-001's migration builds the schema via `Base.metadata.create_all`, which
    # reflects the *current* models — so the new tables / `origin_company` column may already
    # exist by the time we get here. These guards keep `upgrade head` idempotent. (A stricter
    # point-in-time history would use explicit `op.create_table` calls instead.)
    Base.metadata.create_all(bind=bind, tables=[Base.metadata.tables[t] for t in _NEW_TABLES])

    # Add the optional origin/company column only if it isn't already present.
    idea_columns = {c["name"] for c in inspector.get_columns("ideas")}
    if "origin_company" not in idea_columns:
        with op.batch_alter_table("ideas") as batch:
            batch.add_column(sa.Column("origin_company", sa.String(length=80), nullable=True))

    # Seed sample experts only if the table is empty.
    if (bind.execute(sa.text("SELECT COUNT(*) FROM experts")).scalar() or 0) == 0:
        _seed_experts(bind)


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    idea_columns = {c["name"] for c in inspector.get_columns("ideas")}
    if "origin_company" in idea_columns:
        with op.batch_alter_table("ideas") as batch:
            batch.drop_column("origin_company")
    existing = set(inspector.get_table_names())
    for t in reversed(_NEW_TABLES):
        if t in existing:
            op.drop_table(t)
