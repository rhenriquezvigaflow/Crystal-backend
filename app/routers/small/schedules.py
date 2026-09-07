from __future__ import annotations

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.services.lagoon_service import PERMISSION_VIEW, ensure_lagoon_access
from app.core.lagoon_aliases import normalize_lagoon_id
from app.db.session import get_db
from app.models.role import ProductType
from app.models.small_pump_schedule import SmallPumpSchedule
from app.security.rbac import extract_user_roles, require_small_permission
from app.security.small_permissions import (
    SMALL_SCHEDULE_CREATE,
    SMALL_SCHEDULE_DELETE,
    SMALL_SCHEDULE_UPDATE,
    SMALL_SCHEDULE_VIEW,
)
from app.services.small_schedule_validation import validate_schedule


router = APIRouter(prefix="/small", tags=["Small Pump Schedules"])


class SmallPumpScheduleInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pump_id: str = Field(min_length=1, max_length=150)
    cycle: int = Field(ge=1, le=64)
    monday: bool = False
    tuesday: bool = False
    wednesday: bool = False
    thursday: bool = False
    friday: bool = False
    saturday: bool = False
    sunday: bool = False
    start_time: str
    end_time: str
    enabled: bool = True

    @field_validator("pump_id")
    @classmethod
    def normalize_pump_id(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("pump_id must not be blank")
        return cleaned


class SmallPumpScheduleOut(SmallPumpScheduleInput):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    lagoon_id: str
    created_by: str
    updated_by: str
    created_at: datetime
    updated_at: datetime


def _user_context(user: dict) -> tuple[str, str, list[str]]:
    user_id = user.get("sub")
    if not isinstance(user_id, str) or not user_id.strip():
        raise HTTPException(status_code=401, detail="Invalid token payload")
    return user_id, str(user.get("email", "-")), extract_user_roles(user)


def _ensure_lagoon(
    db: Session,
    lagoon_id: str,
    user: dict,
) -> tuple[str, str]:
    user_id, email, roles = _user_context(user)
    ensure_lagoon_access(
        db=db,
        user_id=user_id,
        user_email=email,
        user_roles=roles,
        lagoon_id=lagoon_id,
        permission=PERMISSION_VIEW,
        expected_product_type=ProductType.SMALL,
    )
    return user_id, email


def _schedule_values(payload: SmallPumpScheduleInput) -> dict:
    return payload.model_dump()


def _validate_or_422(cycles: list[object]) -> None:
    validation = validate_schedule(cycles)
    if not validation["is_valid"]:
        raise HTTPException(
            status_code=422,
            detail={
                "message": "Invalid pump schedule",
                "errors": validation["errors"],
            },
        )


def _pump_schedules(
    db: Session,
    *,
    lagoon_id: str,
    pump_id: str,
) -> list[SmallPumpSchedule]:
    return (
        db.query(SmallPumpSchedule)
        .filter(
            SmallPumpSchedule.lagoon_id == lagoon_id,
            SmallPumpSchedule.pump_id == pump_id,
        )
        .order_by(SmallPumpSchedule.cycle.asc())
        .all()
    )


@router.get(
    "/lagoons/{lagoon_id}/pump-schedules",
    response_model=list[SmallPumpScheduleOut],
)
def list_pump_schedules(
    lagoon_id: str,
    pump_id: str | None = None,
    db: Session = Depends(get_db),
    user: dict = Depends(require_small_permission(SMALL_SCHEDULE_VIEW)),
):
    lagoon_id = normalize_lagoon_id(lagoon_id)
    _ensure_lagoon(db, lagoon_id, user)
    query = db.query(SmallPumpSchedule).filter(
        SmallPumpSchedule.lagoon_id == lagoon_id
    )
    if pump_id:
        query = query.filter(SmallPumpSchedule.pump_id == pump_id)
    return query.order_by(
        SmallPumpSchedule.pump_id.asc(),
        SmallPumpSchedule.cycle.asc(),
    ).all()


@router.post(
    "/lagoons/{lagoon_id}/pump-schedules",
    response_model=SmallPumpScheduleOut,
    status_code=status.HTTP_201_CREATED,
)
def create_pump_schedule(
    lagoon_id: str,
    payload: SmallPumpScheduleInput,
    db: Session = Depends(get_db),
    user: dict = Depends(require_small_permission(SMALL_SCHEDULE_CREATE)),
):
    lagoon_id = normalize_lagoon_id(lagoon_id)
    user_id, _ = _ensure_lagoon(db, lagoon_id, user)
    existing = _pump_schedules(
        db,
        lagoon_id=lagoon_id,
        pump_id=payload.pump_id,
    )
    if any(item.cycle == payload.cycle for item in existing):
        raise HTTPException(status_code=409, detail="Schedule cycle already exists")

    _validate_or_422([*existing, _schedule_values(payload)])
    schedule = SmallPumpSchedule(
        lagoon_id=lagoon_id,
        created_by=user_id,
        updated_by=user_id,
        **_schedule_values(payload),
    )
    db.add(schedule)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Schedule cycle already exists",
        ) from exc
    db.refresh(schedule)
    return schedule


@router.put(
    "/lagoons/{lagoon_id}/pump-schedules/{schedule_id}",
    response_model=SmallPumpScheduleOut,
)
def update_pump_schedule(
    lagoon_id: str,
    schedule_id: UUID,
    payload: SmallPumpScheduleInput,
    db: Session = Depends(get_db),
    user: dict = Depends(require_small_permission(SMALL_SCHEDULE_UPDATE)),
):
    lagoon_id = normalize_lagoon_id(lagoon_id)
    user_id, _ = _ensure_lagoon(db, lagoon_id, user)
    schedule = (
        db.query(SmallPumpSchedule)
        .filter(
            SmallPumpSchedule.id == schedule_id,
            SmallPumpSchedule.lagoon_id == lagoon_id,
        )
        .one_or_none()
    )
    if schedule is None:
        raise HTTPException(status_code=404, detail="Schedule not found")

    existing = [
        item
        for item in _pump_schedules(
            db,
            lagoon_id=lagoon_id,
            pump_id=payload.pump_id,
        )
        if item.id != schedule.id
    ]
    if any(item.cycle == payload.cycle for item in existing):
        raise HTTPException(status_code=409, detail="Schedule cycle already exists")
    _validate_or_422([*existing, _schedule_values(payload)])

    for field, value in _schedule_values(payload).items():
        setattr(schedule, field, value)
    schedule.updated_by = user_id
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Schedule cycle already exists",
        ) from exc
    db.refresh(schedule)
    return schedule


@router.delete(
    "/lagoons/{lagoon_id}/pump-schedules/{schedule_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_pump_schedule(
    lagoon_id: str,
    schedule_id: UUID,
    db: Session = Depends(get_db),
    user: dict = Depends(require_small_permission(SMALL_SCHEDULE_DELETE)),
):
    lagoon_id = normalize_lagoon_id(lagoon_id)
    _ensure_lagoon(db, lagoon_id, user)
    schedule = (
        db.query(SmallPumpSchedule)
        .filter(
            SmallPumpSchedule.id == schedule_id,
            SmallPumpSchedule.lagoon_id == lagoon_id,
        )
        .one_or_none()
    )
    if schedule is None:
        raise HTTPException(status_code=404, detail="Schedule not found")
    db.delete(schedule)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
