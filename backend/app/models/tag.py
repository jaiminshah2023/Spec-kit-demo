"""Tag taxonomy + related-tag relationships (for semantic filtering) + Idea<->Tag join."""

from __future__ import annotations

import enum

from sqlalchemy import Enum, Float, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.models._common import new_uuid


class TagKind(str, enum.Enum):
    functional_domain = "functional_domain"
    therapeutic_unit = "therapeutic_unit"


class Tag(Base):
    __tablename__ = "tags"
    __table_args__ = (UniqueConstraint("name", "kind", name="uq_tag_name_kind"),)

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_uuid)
    name: Mapped[str] = mapped_column(String, nullable=False)
    kind: Mapped[TagKind] = mapped_column(Enum(TagKind, native_enum=False), nullable=False)


class TagRelationship(Base):
    """Directional related-tag link; insert both directions for symmetric relatedness."""

    __tablename__ = "tag_relationships"
    __table_args__ = (
        UniqueConstraint("tag_id", "related_tag_id", name="uq_tag_rel"),
    )

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_uuid)
    tag_id: Mapped[str] = mapped_column(ForeignKey("tags.id"), nullable=False)
    related_tag_id: Mapped[str] = mapped_column(ForeignKey("tags.id"), nullable=False)
    weight: Mapped[float] = mapped_column(Float, default=1.0)


class IdeaTag(Base):
    __tablename__ = "idea_tags"
    __table_args__ = (UniqueConstraint("idea_id", "tag_id", name="uq_idea_tag"),)

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_uuid)
    idea_id: Mapped[str] = mapped_column(ForeignKey("ideas.id"), nullable=False)
    tag_id: Mapped[str] = mapped_column(ForeignKey("tags.id"), nullable=False)
