"""Expert Directory services (feature 002): list/filter and create."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.expert import (
    Availability,
    Expert,
    ExpertExpertise,
    ExpertIdea,
    OrganizationType,
)
from app.services import audit


def _expertise_map(session: Session, expert_ids: list[str]) -> dict[str, list[str]]:
    if not expert_ids:
        return {}
    rows = session.scalars(
        select(ExpertExpertise).where(ExpertExpertise.expert_id.in_(expert_ids))
    ).all()
    out: dict[str, list[str]] = {}
    for r in rows:
        out.setdefault(r.expert_id, []).append(r.label)
    return out


def _linked_ideas_map(session: Session, expert_ids: list[str]) -> dict[str, list[str]]:
    if not expert_ids:
        return {}
    rows = session.scalars(
        select(ExpertIdea).where(ExpertIdea.expert_id.in_(expert_ids))
    ).all()
    out: dict[str, list[str]] = {}
    for r in rows:
        out.setdefault(r.expert_id, []).append(r.idea_id)
    return out


def to_dict(expert: Expert, expertise: list[str], linked: list[str]) -> dict:
    return {
        "id": expert.id,
        "name": expert.name,
        "role": expert.role,
        "organization_type": expert.organization_type.value,
        "location": expert.location,
        "availability": expert.availability.value,
        "featured": expert.featured,
        "invitation_status": expert.invitation_status.value,
        "expertise": expertise,
        "linked_idea_ids": linked,
        "created_at": expert.created_at,
    }


def list_experts(
    session: Session,
    *,
    q: str | None = None,
    organization: str | None = None,
    availability: str | None = None,
    expertise: list[str] | None = None,
    featured: bool | None = None,
) -> list[dict]:
    experts = session.scalars(select(Expert)).all()
    ids = [e.id for e in experts]
    exp_map = _expertise_map(session, ids)
    linked_map = _linked_ideas_map(session, ids)

    ql = (q or "").strip().lower()
    want_expertise = {x.strip().lower() for x in (expertise or []) if x.strip()}

    results: list[dict] = []
    for e in experts:
        if ql and ql not in e.name.lower():
            continue
        if organization and e.organization_type.value != organization:
            continue
        if availability and e.availability.value != availability:
            continue
        if featured is not None and e.featured != featured:
            continue
        labels = exp_map.get(e.id, [])
        if want_expertise and not (want_expertise & {l.lower() for l in labels}):
            continue
        results.append(to_dict(e, labels, linked_map.get(e.id, [])))

    # featured first, then name
    results.sort(key=lambda d: (not d["featured"], d["name"].lower()))
    return results


def get_expert(session: Session, expert_id: str) -> dict | None:
    e = session.get(Expert, expert_id)
    if e is None:
        return None
    exp = [r.label for r in session.scalars(
        select(ExpertExpertise).where(ExpertExpertise.expert_id == e.id)
    ).all()]
    linked = [r.idea_id for r in session.scalars(
        select(ExpertIdea).where(ExpertIdea.expert_id == e.id)
    ).all()]
    return to_dict(e, exp, linked)


def create_expert(session: Session, payload: dict, *, actor_id: str) -> dict:
    expert = Expert(
        name=payload["name"].strip(),
        role=payload["role"].strip(),
        organization_type=OrganizationType(payload["organization_type"]),
        location=(payload.get("location") or None),
        availability=Availability(payload["availability"]),
        featured=bool(payload.get("featured", False)),
    )
    session.add(expert)
    session.flush()

    labels = []
    for label in payload.get("expertise", []) or []:
        label = (label or "").strip()
        if label and label.lower() not in {x.lower() for x in labels}:
            labels.append(label)
            session.add(ExpertExpertise(expert_id=expert.id, label=label))
    for idea_id in payload.get("linked_idea_ids", []) or []:
        session.add(ExpertIdea(expert_id=expert.id, idea_id=idea_id))

    audit.record(
        session,
        entity_type="expert",
        entity_id=expert.id,
        action="expert_created",
        actor_id=actor_id,
        after={"name": expert.name, "role": expert.role},
    )
    session.commit()
    return to_dict(expert, labels, list(payload.get("linked_idea_ids", []) or []))
