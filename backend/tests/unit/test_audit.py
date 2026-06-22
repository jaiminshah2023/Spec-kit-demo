"""T062 Unit test for the append-only audit writer."""

from sqlalchemy import select

from app.models.audit import AuditEntry
from app.services import audit


def test_record_inserts_entry(session):
    audit.record(
        session,
        entity_type="idea",
        entity_id="idea-1",
        action="created",
        actor_id="user-1",
        after={"title": "x"},
    )
    session.commit()
    rows = session.scalars(
        select(AuditEntry).where(AuditEntry.entity_id == "idea-1")
    ).all()
    assert len(rows) == 1
    assert rows[0].action == "created"
    assert rows[0].after == {"title": "x"}
    assert rows[0].created_at is not None
