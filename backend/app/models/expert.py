"""Expert Directory domain (feature 002): experts, expertise tags, optional idea links."""

from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.models._common import new_uuid, utcnow


class OrganizationType(str, enum.Enum):
    internal = "internal"
    external = "external"


class Availability(str, enum.Enum):
    available = "available"
    limited = "limited"
    unavailable = "unavailable"


class InvitationStatus(str, enum.Enum):
    none = "none"
    invited = "invited"
    accepted = "accepted"
    declined = "declined"


class Expert(Base):
    __tablename__ = "experts"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_uuid)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    role: Mapped[str] = mapped_column(String, nullable=False)
    organization_type: Mapped[OrganizationType] = mapped_column(
        Enum(OrganizationType, native_enum=False), nullable=False
    )
    location: Mapped[str | None] = mapped_column(String, nullable=True)
    availability: Mapped[Availability] = mapped_column(
        Enum(Availability, native_enum=False), default=Availability.available, nullable=False
    )
    featured: Mapped[bool] = mapped_column(default=False, nullable=False)
    invitation_status: Mapped[InvitationStatus] = mapped_column(
        Enum(InvitationStatus, native_enum=False), default=InvitationStatus.none, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow, onupdate=utcnow, nullable=False
    )


class ExpertExpertise(Base):
    __tablename__ = "expert_expertise"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_uuid)
    expert_id: Mapped[str] = mapped_column(ForeignKey("experts.id"), nullable=False)
    label: Mapped[str] = mapped_column(String, nullable=False)


class ExpertIdea(Base):
    """Optional link between an expert and a backlog idea they specialize in."""

    __tablename__ = "expert_ideas"
    __table_args__ = (UniqueConstraint("expert_id", "idea_id", name="uq_expert_idea"),)

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_uuid)
    expert_id: Mapped[str] = mapped_column(ForeignKey("experts.id"), nullable=False)
    idea_id: Mapped[str] = mapped_column(ForeignKey("ideas.id"), nullable=False)
