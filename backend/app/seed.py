"""Seed reference data: functional-domain + therapeutic-unit tags, related-tag links,
and a baseline active scoring config. Idempotent — safe to run repeatedly."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.scoring_config import ScoringConfig
from app.models.tag import Tag, TagKind, TagRelationship

FUNCTIONAL_DOMAINS = [
    "Omnichannel Intelligence",
    "Campaign Measurement Intelligence",
    "Patient Identification",
    "Field Force Enablement",
    "Brand Optimization",
]

THERAPEUTIC_UNITS = ["Oncology", "Vaccines", "Rare Diseases", "Immunology"]

# Semantically related domain pairs (symmetric).
RELATED_DOMAIN_PAIRS = [
    ("Omnichannel Intelligence", "Campaign Measurement Intelligence"),
    ("Omnichannel Intelligence", "Field Force Enablement"),
    ("Brand Optimization", "Campaign Measurement Intelligence"),
]

BASELINE_CONFIG = {
    "w1": 1.0,
    "w2": 1.0,
    "w3": 1.0,
    "keywords_wk": ["field force", "marketing", "operations", "ways of working", "engagement"],
    "keywords_wd": ["data", "code generation", "ml", "engineering", "model", "automation"],
    "keywords_c": ["market", "customer", "brand", "scalability", "revenue", "commercial"],
}


def _get_or_create_tag(session: Session, name: str, kind: TagKind) -> Tag:
    tag = session.scalars(
        select(Tag).where(Tag.name == name, Tag.kind == kind)
    ).first()
    if tag is None:
        tag = Tag(name=name, kind=kind)
        session.add(tag)
        session.flush()
    return tag


def seed(session: Session) -> None:
    domain_tags = {n: _get_or_create_tag(session, n, TagKind.functional_domain) for n in FUNCTIONAL_DOMAINS}
    for n in THERAPEUTIC_UNITS:
        _get_or_create_tag(session, n, TagKind.therapeutic_unit)

    for a, b in RELATED_DOMAIN_PAIRS:
        for src, dst in ((a, b), (b, a)):
            exists = session.scalars(
                select(TagRelationship).where(
                    TagRelationship.tag_id == domain_tags[src].id,
                    TagRelationship.related_tag_id == domain_tags[dst].id,
                )
            ).first()
            if exists is None:
                session.add(
                    TagRelationship(
                        tag_id=domain_tags[src].id, related_tag_id=domain_tags[dst].id
                    )
                )

    if session.scalars(select(ScoringConfig).where(ScoringConfig.is_active.is_(True))).first() is None:
        session.add(ScoringConfig(is_active=True, **BASELINE_CONFIG))

    session.commit()
