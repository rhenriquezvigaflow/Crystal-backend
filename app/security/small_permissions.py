from __future__ import annotations

from collections.abc import Iterable


SMALL_VIEW = "small_view"
SMALL_OPERATE = "small_operate"
SMALL_SCHEDULE_VIEW = "small_schedule_view"
SMALL_SCHEDULE_CREATE = "small_schedule_create"
SMALL_SCHEDULE_UPDATE = "small_schedule_update"
SMALL_SCHEDULE_DELETE = "small_schedule_delete"

ALL_SMALL_PERMISSIONS = frozenset(
    {
        SMALL_VIEW,
        SMALL_OPERATE,
        SMALL_SCHEDULE_VIEW,
        SMALL_SCHEDULE_CREATE,
        SMALL_SCHEDULE_UPDATE,
        SMALL_SCHEDULE_DELETE,
    }
)

_SMALL_READ_PERMISSIONS = frozenset(
    {
        SMALL_VIEW,
        SMALL_SCHEDULE_VIEW,
    }
)

_ROLE_PERMISSIONS: dict[str, frozenset[str]] = {
    "adminsmall": ALL_SMALL_PERMISSIONS,
    "visualsmall": _SMALL_READ_PERMISSIONS,
    "superadmin": ALL_SMALL_PERMISSIONS,
}


def resolve_small_permissions(roles: Iterable[object] | None) -> list[str]:
    """Return deterministic SMALL permissions derived only from trusted roles."""
    resolved: set[str] = set()
    for raw_role in roles or ():
        if not isinstance(raw_role, str):
            continue
        role = raw_role.strip().lower()
        if role:
            resolved.update(_ROLE_PERMISSIONS.get(role, ()))
    return sorted(resolved)


def has_small_permission(
    roles: Iterable[object] | None,
    permission: str,
) -> bool:
    if permission not in ALL_SMALL_PERMISSIONS:
        raise ValueError(f"Unsupported SMALL permission: {permission}")
    return permission in resolve_small_permissions(roles)
