"""seed sample backlog ideas (mock data for the Agenda Board)

Revision ID: 0003_seed_sample_ideas
Revises: 0002_experts_votes_origin
Create Date: 2026-06-19

Idempotent: only seeds when the ideas table is empty (won't clobber user-created ideas).
Each idea gets a stage, origin/company, precomputed score, a functional-domain tag, a
"created" audit entry (so the board shows an owner), the FTS index row, and some votes.
"""

from __future__ import annotations

import datetime
import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_seed_sample_ideas"
down_revision: str | None = "0002_experts_votes_origin"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_TS = datetime.datetime(2026, 6, 19, 0, 0, 0)

# (title, origin, stage, score, domain_tag_name, owner, votes)
_IDEAS = [
    ("AI-Powered Drug Discovery Pipeline", "Pfizer", "harvested", 78.0, "Patient Identification", "Dr. Sarah Chen", 3),
    ("LLM Integration for Clinical Trials", "Microsoft", "harvested", 64.0, "Campaign Measurement Intelligence", "Dr. Michael Rodriguez", 1),
    ("Generative Campaign Asset Studio", "OpenAI", "harvested", 67.0, "Campaign Measurement Intelligence", "Dr. Emily Watson", 2),
    ("Chatbot for Internal Knowledge Base", "OpenAI", "curated_approved", 71.0, "Omnichannel Intelligence", "Dr. Emily Watson", 2),
    ("Computer Vision for Lab Automation", "Google", "curated_approved", 58.0, "Field Force Enablement", "David Thompson", 0),
    ("Field Force Next-Best-Action Engine", "Microsoft", "curated_approved", 74.0, "Field Force Enablement", "David Thompson", 3),
    ("NLP for Adverse Event Detection", "Pfizer", "scheduled", 83.0, "Patient Identification", "Dr. Robert Kim", 4),
    ("AI Ethics Guidelines Review", "Pfizer", "scheduled", 60.0, "Brand Optimization", "Dr. Carlos Martinez", 1),
    ("Omnichannel Patient Journey Orchestration", "Pfizer", "scheduled", 86.0, "Omnichannel Intelligence", "Dr. Robert Kim", 4),
    ("Q3 AI Initiatives Roadmap", "Pfizer", "discussed", 90.0, "Omnichannel Intelligence", "Dr. Sarah Chen", 5),
]


def upgrade() -> None:
    bind = op.get_bind()
    if (bind.execute(sa.text("SELECT COUNT(*) FROM ideas")).scalar() or 0) > 0:
        return  # don't seed if there are already ideas

    domain_ids = {
        name: tid
        for tid, name in bind.execute(
            sa.text("SELECT id, name FROM tags WHERE kind = 'functional_domain'")
        ).all()
    }

    ideas_tbl = sa.table(
        "ideas",
        sa.column("id"), sa.column("title"), sa.column("problem_statement"),
        sa.column("source_type"), sa.column("origin_company"),
        sa.column("computed_score"), sa.column("score_wk"), sa.column("score_wd"),
        sa.column("score_c"), sa.column("scoring_config_version"),
        sa.column("stage"), sa.column("created_at"), sa.column("updated_at"),
    )
    idea_tags_tbl = sa.table("idea_tags", sa.column("id"), sa.column("idea_id"), sa.column("tag_id"))
    votes_tbl = sa.table(
        "idea_votes", sa.column("id"), sa.column("idea_id"), sa.column("actor_id"),
        sa.column("created_at"),
    )
    audit_tbl = sa.table(
        "audit_entries",
        sa.column("id"), sa.column("entity_type"), sa.column("entity_id"),
        sa.column("action"), sa.column("actor_id"), sa.column("created_at"),
    )

    idea_rows, tag_rows, vote_rows, audit_rows = [], [], [], []
    for title, origin, stage, score, domain, owner, votes in _IDEAS:
        iid = str(uuid.uuid4())
        idea_rows.append({
            "id": iid, "title": title,
            "problem_statement": f"{title}: a frontier-AI opportunity to advance commercial outcomes.",
            "source_type": "internal_transcript", "origin_company": origin,
            "computed_score": score, "score_wk": score, "score_wd": score, "score_c": score,
            "scoring_config_version": 1, "stage": stage,
            "created_at": _TS, "updated_at": _TS,
        })
        if domain in domain_ids:
            tag_rows.append({"id": str(uuid.uuid4()), "idea_id": iid, "tag_id": domain_ids[domain]})
        audit_rows.append({
            "id": str(uuid.uuid4()), "entity_type": "idea", "entity_id": iid,
            "action": "created", "actor_id": owner, "created_at": _TS,
        })
        for v in range(votes):
            vote_rows.append({
                "id": str(uuid.uuid4()), "idea_id": iid, "actor_id": f"seed-voter-{v}",
                "created_at": _TS,
            })

    op.bulk_insert(ideas_tbl, idea_rows)
    if tag_rows:
        op.bulk_insert(idea_tags_tbl, tag_rows)
    if vote_rows:
        op.bulk_insert(votes_tbl, vote_rows)
    op.bulk_insert(audit_tbl, audit_rows)

    # Keep the FTS search index in sync with the seeded ideas.
    for row in idea_rows:
        bind.execute(
            sa.text(
                "INSERT INTO ideas_fts (idea_id, title, problem_statement, tags) "
                "VALUES (:id, :t, :p, :tags)"
            ),
            {"id": row["id"], "t": row["title"], "p": row["problem_statement"], "tags": row["origin_company"]},
        )


def downgrade() -> None:
    bind = op.get_bind()
    ids = [r[0] for r in bind.execute(
        sa.text("SELECT entity_id FROM audit_entries WHERE actor_id LIKE 'Dr.%' OR actor_id = 'David Thompson'")
    ).all()]
    # Best-effort cleanup of seeded rows.
    bind.execute(sa.text("DELETE FROM idea_votes WHERE actor_id LIKE 'seed-voter-%'"))
    for iid in ids:
        bind.execute(sa.text("DELETE FROM idea_tags WHERE idea_id = :i"), {"i": iid})
        bind.execute(sa.text("DELETE FROM ideas_fts WHERE idea_id = :i"), {"i": iid})
        bind.execute(sa.text("DELETE FROM ideas WHERE id = :i"), {"i": iid})
        bind.execute(sa.text("DELETE FROM audit_entries WHERE entity_id = :i"), {"i": iid})
