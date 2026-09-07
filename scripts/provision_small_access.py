from __future__ import annotations

import argparse
from getpass import getpass
import os
from pathlib import Path
import sys

from sqlalchemy import func

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.auth.password import hash_password
from app.db.session import SessionLocal, engine
from app.models.role import ProductType, Role
from app.models.small_pump_schedule import SmallPumpSchedule
from app.models.user import User


WATER_EMAIL = "water@crystal-lagoons.com"
SMALL_ADMIN_EMAILS = (
    WATER_EMAIL,
    "rhenriquez@vigaflow.com",
)
SMALL_READ_ONLY_EMAILS = (
    "theinsohn@crystal-lagoons.com",
)


def _get_or_create_role(db, name: str) -> Role:
    role = (
        db.query(Role)
        .filter(
            Role.name == name,
            Role.product_type == ProductType.SMALL,
        )
        .one_or_none()
    )
    if role is None:
        role = Role(name=name, product_type=ProductType.SMALL)
        db.add(role)
        db.flush()
    return role


def _find_user(db, email: str) -> User | None:
    return (
        db.query(User)
        .filter(func.lower(User.email) == email.lower())
        .one_or_none()
    )


def _ensure_role(user: User, role: Role) -> bool:
    if any(current.id == role.id for current in user.roles):
        return False
    user.roles.append(role)
    return True


def _read_water_password(reset_password: bool) -> str | None:
    password = os.getenv("SMALL_WATER_PASSWORD")
    if password:
        return password
    if reset_password:
        return getpass("Water department password: ")
    return None


def provision(*, reset_water_password: bool = False) -> None:
    SmallPumpSchedule.__table__.create(bind=engine, checkfirst=True)
    db = SessionLocal()
    try:
        admin_role = _get_or_create_role(db, "AdminSmall")
        visual_role = _get_or_create_role(db, "VisualSmall")
        password = _read_water_password(reset_water_password)

        water_user = _find_user(db, WATER_EMAIL)
        if water_user is None:
            if password is None:
                password = getpass("Water department password: ")
            water_user = User(
                email=WATER_EMAIL,
                password_hash=hash_password(password),
                is_active=True,
            )
            db.add(water_user)
            db.flush()
        elif reset_water_password:
            if password is None:
                raise RuntimeError("A water password is required")
            water_user.password_hash = hash_password(password)
            water_user.is_active = True

        assignments: list[tuple[str, Role]] = [
            *((email, admin_role) for email in SMALL_ADMIN_EMAILS),
            *((email, visual_role) for email in SMALL_READ_ONLY_EMAILS),
        ]
        changed: list[str] = []
        for email, role in assignments:
            user = _find_user(db, email)
            if user is None:
                raise RuntimeError(f"Required existing user was not found: {email}")
            user.is_active = True
            if _ensure_role(user, role):
                changed.append(f"{email} -> {role.name}")

        db.commit()
        print("SMALL access provisioned successfully.")
        if changed:
            print("Assignments added:")
            for assignment in changed:
                print(f"- {assignment}")
        else:
            print("All role assignments were already present.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Provision SMALL operator and read-only access."
    )
    parser.add_argument(
        "--reset-water-password",
        action="store_true",
        help="Replace the water department password with a newly hashed value.",
    )
    args = parser.parse_args()
    provision(reset_water_password=args.reset_water_password)


if __name__ == "__main__":
    main()
