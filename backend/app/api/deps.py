"""Request dependencies: current user + role resolution (dev shim; full SSO out of scope)."""

from __future__ import annotations

from dataclasses import dataclass

from fastapi import Depends, Header, HTTPException

from app.config import settings
from app.models.user import UserRole


@dataclass
class CurrentUser:
    id: str
    display_name: str
    role: UserRole


def get_current_user(x_council_role: str | None = Header(default=None)) -> CurrentUser:
    """Resolve the caller from the role header. Defaults to viewer.

    This is a development shim standing in for enterprise SSO (constitution IV); the role
    distinction it provides is what the gated endpoints rely on.
    """
    role = UserRole.viewer
    if x_council_role:
        try:
            role = UserRole(x_council_role.strip())
        except ValueError:
            role = UserRole.viewer
    return CurrentUser(id=f"dev-{role.value}", display_name=role.value, role=role)


def require_council_owner(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    if user.role != UserRole.council_owner:
        raise HTTPException(status_code=403, detail="Council owner role required")
    return user


# Note: the configured header name is settings.app_role_header (default X-Council-Role),
# which FastAPI maps to the `x_council_role` parameter above.
_ = settings.app_role_header
