"""Dates of a task: wall-clock text in the user's time zone, without an offset.

``due`` is a day or a day with a time, ``remind_at`` a day with a time. Both
sort as text once a whole day counts until its last minute.
"""
from __future__ import annotations

import re
from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

NEAR_DAYS = 7
_DAY_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
_MINUTE_RE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}")


def is_day(value: object) -> bool:
    if not isinstance(value, str) or _DAY_RE.fullmatch(value) is None:
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def is_minute(value: object) -> bool:
    """False too for 24:00, which Python reads as midnight of the next day."""
    if not isinstance(value, str) or _MINUTE_RE.fullmatch(value) is None:
        return False
    try:
        return datetime.fromisoformat(value).isoformat(timespec="minutes") == value
    except ValueError:
        return False


def local_time(now: datetime | None, zone: ZoneInfo) -> datetime:
    """``now`` on the user's clock (naive reads as that clock already)."""
    moment = now or datetime.now(UTC)
    return moment.replace(tzinfo=zone) if moment.tzinfo is None else moment.astimezone(zone)


def local_minute(now: datetime | None, zone: ZoneInfo) -> str:
    return local_time(now, zone).strftime("%Y-%m-%dT%H:%M")


def clock_text(now: datetime | None, zone: ZoneInfo) -> str:
    """The user's present time for a model that has no clock."""
    moment = local_time(now, zone)
    weekday = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")[moment.weekday()]
    return f"{weekday} {moment:%Y-%m-%dT%H:%M} {zone.key}"


def _exists(value: str, zone: ZoneInfo) -> bool:
    """False for a minute that the change to summer time leaves out."""
    wall = datetime.fromisoformat(value)
    try:
        back = wall.replace(tzinfo=zone).astimezone(UTC).astimezone(zone)
    except OverflowError:
        return False
    return back.replace(tzinfo=None) == wall


def check_due(value: str, zone: ZoneInfo, now: datetime | None = None) -> str:
    if is_day(value) or (is_minute(value) and _exists(value, zone)):
        return value
    raise ValueError(
        "due must be a real day 'YYYY-MM-DD' or a real day with a time 'YYYY-MM-DDTHH:MM' "
        f"on the user's clock, got {value!r}; now is {clock_text(now, zone)}"
    )


def check_remind_at(value: str, zone: ZoneInfo, now: datetime | None = None) -> str:
    if not is_minute(value) or not _exists(value, zone):
        raise ValueError(
            "remind_at must be a real day with a time 'YYYY-MM-DDTHH:MM' on the user's clock, "
            f"got {value!r}; now is {clock_text(now, zone)}"
        )
    if value < local_minute(now, zone):
        raise ValueError(
            f"remind_at {value} is already over; now is {clock_text(now, zone)}"
        )
    return value


def last_minute(value: str) -> str:
    """The minute until which a date holds: a whole day ends at 23:59."""
    return value if "T" in value else f"{value}T23:59"


def nearest(due: str | None, remind_at: str | None) -> str | None:
    return min((last_minute(value) for value in (due, remind_at) if value), default=None)


def days_left(due: str, minute: str) -> int:
    """Whole days from today to the due day; negative once that day is over."""
    return (date.fromisoformat(due[:10]) - date.fromisoformat(minute[:10])).days


def is_overdue(due: str, minute: str) -> bool:
    return last_minute(due) < minute
