from __future__ import annotations

from types import SimpleNamespace

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from app.auth.jwt import get_current_user
from app.auth.services.auth_service import build_login_response, user_requires_small_2fa
from app.auth.services.lagoon_service import (
    PERMISSION_CONTROL,
    PERMISSION_EDIT,
    PERMISSION_VIEW,
    role_grants_product_permission,
)
from app.db.session import get_db
from app.modules.small.router import router as small_product_router
from app.routers.small.chemicals import router as small_chemicals_router
from app.routers.small.control import router as small_control_router
from app.routers.small.schedules import router as small_schedules_router
from app.security.rbac import ensure_small_permission
from app.security.small_permissions import (
    ALL_SMALL_PERMISSIONS,
    SMALL_OPERATE,
    SMALL_SCHEDULE_VIEW,
    SMALL_VIEW,
    resolve_small_permissions,
)


def _user(email: str, *roles: str) -> SimpleNamespace:
    return SimpleNamespace(
        id=42,
        email=email,
        roles=[
            SimpleNamespace(
                name=role,
                product_type="small" if role.endswith("Small") else "crystal",
            )
            for role in roles
        ],
        role=None,
    )


def test_admin_small_receives_every_small_permission() -> None:
    assert set(resolve_small_permissions(["AdminSmall"])) == set(
        ALL_SMALL_PERMISSIONS
    )


def test_visual_small_is_strictly_read_only() -> None:
    assert resolve_small_permissions(["VisualSmall"]) == sorted(
        [SMALL_SCHEDULE_VIEW, SMALL_VIEW]
    )


def test_backend_rejects_operation_even_with_forged_permission_claim() -> None:
    payload = {
        "sub": "24",
        "roles": ["VisualSmall"],
        "permissions": [SMALL_OPERATE],
    }

    with pytest.raises(HTTPException) as exc_info:
        ensure_small_permission(payload, SMALL_OPERATE)

    assert exc_info.value.status_code == 403


def test_backend_accepts_admin_small_operation() -> None:
    payload = {"sub": "35", "roles": ["AdminSmall"]}

    authorized = ensure_small_permission(payload, SMALL_OPERATE)

    assert SMALL_OPERATE in authorized["permissions"]


def test_visual_small_product_scope_never_grants_edit_or_control() -> None:
    roles = ["VisualSmall"]

    assert role_grants_product_permission(roles, "small", PERMISSION_VIEW) is True
    assert role_grants_product_permission(roles, "small", PERMISSION_EDIT) is False
    assert (
        role_grants_product_permission(roles, "small", PERMISSION_CONTROL)
        is False
    )


def test_login_response_exposes_role_derived_permissions() -> None:
    response = build_login_response(
        _user("water@example.com", "AdminSmall")
    )

    assert set(response["user"]["permissions"]) == set(ALL_SMALL_PERMISSIONS)


def test_only_the_authorized_existing_user_bypasses_small_2fa() -> None:
    bypass_user = _user(
        "THEINSOHN@CRYSTAL-LAGOONS.COM",
        "AdminCrystal",
        "VisualSmall",
    )
    other_read_only_user = _user(
        "operations@example.com",
        "AdminCrystal",
        "VisualSmall",
    )

    assert user_requires_small_2fa(bypass_user) is False
    assert user_requires_small_2fa(other_read_only_user) is True


def _read_only_small_client() -> TestClient:
    app = FastAPI()
    app.include_router(small_product_router)
    app.include_router(small_control_router)
    app.include_router(small_chemicals_router)
    app.include_router(small_schedules_router)
    app.dependency_overrides[get_current_user] = lambda: {
        "sub": "24",
        "email": "reader@example.com",
        "roles": ["VisualSmall"],
    }

    def override_db():
        yield object()

    app.dependency_overrides[get_db] = override_db
    return TestClient(app)


@pytest.mark.parametrize(
    ("method", "path", "payload"),
    [
        (
            "POST",
            "/small/control",
            {"lagoon_id": "small_sim", "action": "partir"},
        ),
        (
            "PUT",
            "/small/control/value",
            {
                "lagoon_id": "small_sim",
                "module_id": "pump_p430",
                "command_id": "set_manual_mode",
                "value": True,
            },
        ),
        (
            "POST",
            "/small/chemicals",
            {
                "lagoon_id": "small_sim",
                "chemical": "chlorine",
                "amount": 1,
                "unit": "kg",
            },
        ),
        (
            "DELETE",
            "/small/chemicals?lagoon_id=small_sim&chemical=chlorine",
            None,
        ),
        (
            "POST",
            "/small/tags/write",
            {
                "lagoon_id": "small_sim",
                "tag_id": "TAGS_03_INT",
                "value": 1,
            },
        ),
        (
            "POST",
            "/small/lagoons/small_sim/pump-schedules",
            {
                "pump_id": "A-C1LO",
                "cycle": 1,
                "monday": True,
                "start_time": "08:00",
                "end_time": "10:00",
                "enabled": True,
            },
        ),
        (
            "PUT",
            "/small/lagoons/small_sim/pump-schedules/"
            "11111111-1111-1111-1111-111111111111",
            {
                "pump_id": "A-C1LO",
                "cycle": 1,
                "monday": True,
                "start_time": "08:00",
                "end_time": "10:00",
                "enabled": True,
            },
        ),
        (
            "DELETE",
            "/small/lagoons/small_sim/pump-schedules/"
            "11111111-1111-1111-1111-111111111111",
            None,
        ),
    ],
)
def test_read_only_role_gets_403_from_small_mutations(
    method: str,
    path: str,
    payload: dict | None,
) -> None:
    response = _read_only_small_client().request(
        method,
        path,
        json=payload,
    )

    assert response.status_code == 403
    assert response.json() == {"detail": "Forbidden"}
