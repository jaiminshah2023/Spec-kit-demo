"""initial schema: all tables + FTS5 index + seed reference data

Revision ID: 0001_initial
Revises:
Create Date: 2026-06-19

This initial migration creates the full schema from the SQLAlchemy metadata (guaranteeing it
matches the models), adds the SQLite FTS5 search index, and seeds reference data (tags,
related-tag links, baseline scoring config) via transaction-safe bulk inserts.
"""

from __future__ import annotations

import datetime
import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from app.db import Base, setup_fts
import app.models  # noqa: F401  (register tables on Base.metadata)
from app.seed import (
    BASELINE_CONFIG,
    FUNCTIONAL_DOMAINS,
    RELATED_DOMAIN_PAIRS,
    THERAPEUTIC_UNITS,
)

revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_SEED_TS = datetime.datetime(2026, 6, 19, 0, 0, 0)


def _seed(bind) -> None:
    tags_tbl = sa.table(
        "tags", sa.column("id"), sa.column("name"), sa.column("kind")
    )
    rel_tbl = sa.table(
        "tag_relationships",
        sa.column("id"),
        sa.column("tag_id"),
        sa.column("related_tag_id"),
        sa.column("weight"),
    )
    cfg_tbl = sa.table(
        "scoring_configs",
        sa.column("w1"),
        sa.column("w2"),
        sa.column("w3"),
        sa.column("keywords_wk", sa.JSON),
        sa.column("keywords_wd", sa.JSON),
        sa.column("keywords_c", sa.JSON),
        sa.column("is_active"),
        sa.column("created_at"),
    )

    name_to_id: dict[str, str] = {}
    tag_rows = []
    for name in FUNCTIONAL_DOMAINS:
        tid = str(uuid.uuid4())
        name_to_id[name] = tid
        tag_rows.append({"id": tid, "name": name, "kind": "functional_domain"})
    for name in THERAPEUTIC_UNITS:
        tag_rows.append({"id": str(uuid.uuid4()), "name": name, "kind": "therapeutic_unit"})
    op.bulk_insert(tags_tbl, tag_rows)

    rel_rows = []
    for a, b in RELATED_DOMAIN_PAIRS:
        for src, dst in ((a, b), (b, a)):
            rel_rows.append(
                {
                    "id": str(uuid.uuid4()),
                    "tag_id": name_to_id[src],
                    "related_tag_id": name_to_id[dst],
                    "weight": 1.0,
                }
            )
    op.bulk_insert(rel_tbl, rel_rows)

    op.bulk_insert(
        cfg_tbl,
        [
            {
                "w1": BASELINE_CONFIG["w1"],
                "w2": BASELINE_CONFIG["w2"],
                "w3": BASELINE_CONFIG["w3"],
                "keywords_wk": BASELINE_CONFIG["keywords_wk"],
                "keywords_wd": BASELINE_CONFIG["keywords_wd"],
                "keywords_c": BASELINE_CONFIG["keywords_c"],
                "is_active": True,
                "created_at": _SEED_TS,
            }
        ],
    )


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)
    setup_fts(bind)
    _seed(bind)


def downgrade() -> None:
    bind = op.get_bind()
    op.execute("DROP TABLE IF EXISTS ideas_fts")
    Base.metadata.drop_all(bind=bind)
