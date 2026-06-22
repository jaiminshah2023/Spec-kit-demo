from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.models.expert import Availability, InvitationStatus, OrganizationType


class ExpertCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    role: str = Field(min_length=1)
    organization_type: OrganizationType
    location: str | None = None
    availability: Availability = Availability.available
    featured: bool = False
    expertise: list[str] = Field(default_factory=list)
    linked_idea_ids: list[str] = Field(default_factory=list)


class ExpertOut(BaseModel):
    id: str
    name: str
    role: str
    organization_type: OrganizationType
    location: str | None = None
    availability: Availability
    featured: bool
    invitation_status: InvitationStatus
    expertise: list[str] = Field(default_factory=list)
    linked_idea_ids: list[str] = Field(default_factory=list)
    created_at: datetime
