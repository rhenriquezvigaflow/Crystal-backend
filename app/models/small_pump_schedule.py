from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class SmallPumpSchedule(Base):
    __tablename__ = "small_pump_schedule"
    __table_args__ = (
        UniqueConstraint(
            "lagoon_id",
            "pump_id",
            "cycle",
            name="uq_small_pump_schedule_lagoon_pump_cycle",
        ),
        CheckConstraint("cycle >= 1", name="ck_small_pump_schedule_cycle"),
        CheckConstraint(
            "start_time ~ '^([01][0-9]|2[0-3]):[0-5][0-9]$'",
            name="ck_small_pump_schedule_start_time",
        ),
        CheckConstraint(
            "end_time ~ '^([01][0-9]|2[0-3]):[0-5][0-9]$'",
            name="ck_small_pump_schedule_end_time",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    lagoon_id: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    pump_id: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    cycle: Mapped[int] = mapped_column(Integer, nullable=False)
    monday: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    tuesday: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    wednesday: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    thursday: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    friday: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    saturday: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    sunday: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    start_time: Mapped[str] = mapped_column(String(5), nullable=False)
    end_time: Mapped[str] = mapped_column(String(5), nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_by: Mapped[str] = mapped_column(String(150), nullable=False)
    updated_by: Mapped[str] = mapped_column(String(150), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
