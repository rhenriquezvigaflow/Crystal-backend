from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from typing import Any


SCHEDULE_DAY_FIELDS = (
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
)
STRICT_TIME_PATTERN = re.compile(r"^(?:[01][0-9]|2[0-3]):[0-5][0-9]$")


def time_to_minutes(value: str) -> int | None:
    if not isinstance(value, str) or not STRICT_TIME_PATTERN.fullmatch(value):
        return None
    return int(value[:2]) * 60 + int(value[3:])


def _read(cycle: object, field: str) -> Any:
    if isinstance(cycle, Mapping):
        return cycle.get(field)
    return getattr(cycle, field, None)


def _selected_days(cycle: object) -> list[str]:
    return [day for day in SCHEDULE_DAY_FIELDS if _read(cycle, day) is True]


def _error(
    cycle: int,
    code: str,
    field: str,
    message: str,
    *,
    related_cycle: int | None = None,
    shared_days: list[str] | None = None,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "cycle": cycle,
        "code": code,
        "field": field,
        "message": message,
    }
    if related_cycle is not None:
        result["related_cycle"] = related_cycle
    if shared_days:
        result["shared_days"] = shared_days
    return result


def validate_schedule(cycles: Iterable[object]) -> dict[str, Any]:
    """Validate same-day [start, end) intervals without Date or timezone logic."""
    errors: list[dict[str, Any]] = []
    active_intervals: list[tuple[object, int, int, list[str]]] = []

    for item in cycles:
        cycle = int(_read(item, "cycle") or 0)
        start = time_to_minutes(_read(item, "start_time"))
        end = time_to_minutes(_read(item, "end_time"))
        days = _selected_days(item)
        enabled = _read(item, "enabled") is True

        if start is None:
            errors.append(
                _error(
                    cycle,
                    "invalid_time",
                    "start_time",
                    "Enter a valid start time in HH:mm format.",
                )
            )
        if end is None:
            errors.append(
                _error(
                    cycle,
                    "invalid_time",
                    "end_time",
                    "Enter a valid end time in HH:mm format.",
                )
            )
        if start is not None and end is not None:
            if start >= end:
                errors.append(
                    _error(
                        cycle,
                        "invalid_range",
                        "time_range",
                        "Start time must be before end time.",
                    )
                )
            elif enabled:
                active_intervals.append((item, start, end, days))
        if enabled and not days:
            errors.append(
                _error(
                    cycle,
                    "no_days",
                    "days",
                    "Select at least one day.",
                )
            )

    for first_index, first in enumerate(active_intervals):
        first_item, first_start, first_end, first_days = first
        first_cycle = int(_read(first_item, "cycle") or 0)
        for second_item, second_start, second_end, second_days in (
            active_intervals[first_index + 1 :]
        ):
            shared_days = [day for day in first_days if day in second_days]
            overlaps = first_start < second_end and second_start < first_end
            if not shared_days or not overlaps:
                continue
            second_cycle = int(_read(second_item, "cycle") or 0)
            errors.extend(
                [
                    _error(
                        first_cycle,
                        "overlap",
                        "overlap",
                        f"This schedule overlaps with cycle {second_cycle}.",
                        related_cycle=second_cycle,
                        shared_days=shared_days,
                    ),
                    _error(
                        second_cycle,
                        "overlap",
                        "overlap",
                        f"This schedule overlaps with cycle {first_cycle}.",
                        related_cycle=first_cycle,
                        shared_days=shared_days,
                    ),
                ]
            )

    return {"is_valid": not errors, "errors": errors}
