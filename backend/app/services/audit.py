"""Append-only audit writer (constitution III)."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.audit import AuditEntry


def record(
    session: Session,
    *,
    entity_type: str,
    entity_id: str,
    action: str,
    actor_id: str | None = None,
    before: dict | None = None,
    after: dict | None = None,
) -> AuditEntry:
    """Insert one audit entry. Caller commits as part of the surrounding transaction."""
    entry = AuditEntry(
        entity_type=entity_type,
        entity_id=entity_id,
        action=action,
        actor_id=actor_id,
        before=before,
        after=after,
    )
    session.add(entry)
    return entry
