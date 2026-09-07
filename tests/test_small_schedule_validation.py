from __future__ import annotations

import pytest

from app.services.small_schedule_validation import (
    time_to_minutes,
    validate_schedule,
)


def cycle(number: int = 1, **overrides):
    value = {
        "cycle": number,
        "monday": True,
        "tuesday": False,
        "wednesday": False,
        "thursday": False,
        "friday": False,
        "saturday": False,
        "sunday": False,
        "start_time": "08:00",
        "end_time": "10:00",
        "enabled": True,
    }
    value.update(overrides)
    return value


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("00:00", 0),
        ("08:30", 510),
        ("23:59", 1439),
        ("8:30", None),
        ("24:00", None),
        ("12:60", None),
        ("08:30:00", None),
    ],
)
def test_time_to_minutes_is_strict(value: str, expected: int | None) -> None:
    assert time_to_minutes(value) == expected


@pytest.mark.parametrize(
    ("start", "end"),
    [
        ("10:00", "10:00"),
        ("10:00", "08:00"),
        ("20:00", "05:00"),
    ],
)
def test_invalid_or_midnight_crossing_ranges_are_rejected(
    start: str,
    end: str,
) -> None:
    result = validate_schedule(
        [cycle(start_time=start, end_time=end)]
    )
    assert result["is_valid"] is False
    assert any(error["code"] == "invalid_range" for error in result["errors"])


def test_consecutive_half_open_intervals_are_valid() -> None:
    result = validate_schedule(
        [
            cycle(1, start_time="08:00", end_time="10:00"),
            cycle(2, start_time="10:00", end_time="12:00"),
        ]
    )
    assert result["is_valid"] is True


def test_overlapping_active_intervals_on_a_shared_day_are_rejected() -> None:
    result = validate_schedule(
        [
            cycle(1, start_time="08:00", end_time="12:00"),
            cycle(
                2,
                monday=True,
                thursday=True,
                start_time="09:00",
                end_time="10:00",
            ),
        ]
    )
    assert result["is_valid"] is False
    assert len(
        [error for error in result["errors"] if error["code"] == "overlap"]
    ) == 2


def test_same_times_on_different_days_are_valid() -> None:
    result = validate_schedule(
        [
            cycle(1, monday=True),
            cycle(2, monday=False, thursday=True),
        ]
    )
    assert result["is_valid"] is True


def test_active_cycle_requires_a_day_and_inactive_cycle_is_excluded() -> None:
    active = validate_schedule([cycle(monday=False)])
    inactive = validate_schedule([cycle(monday=False, enabled=False)])

    assert any(error["code"] == "no_days" for error in active["errors"])
    assert inactive["is_valid"] is True
