"""Care due calculations with quiet hours."""

from __future__ import annotations

import os
from datetime import datetime, time, timezone
from typing import Any
from zoneinfo import ZoneInfo

from app import db

MEDS_INTERVAL_DEFAULT = 480


def _parse_hhmm(value: str) -> time:
    h, m = value.split(":")
    return time(int(h), int(m))


def in_quiet_hours(now: datetime, quiet_start: str, quiet_end: str) -> bool:
    start = _parse_hhmm(quiet_start)
    end = _parse_hhmm(quiet_end)
    t = now.time()
    if start <= end:
        return start <= t < end
    return t >= start or t < end


def care_due(
    last: dict[str, str | None], settings: dict[str, Any], tz_name: str
) -> list[dict[str, Any]]:
    tz = ZoneInfo(tz_name)
    now_local = datetime.now(tz)
    if in_quiet_hours(now_local, settings["quiet_start"], settings["quiet_end"]):
        return []

    type_labels = {
        "water": "Water",
        "food": "Food",
        "bathroom": "Bathroom",
        "break": "Break",
        "meds": "Meds",
    }
    intervals = {
        "water": settings.get("water_min", 75),
        "food": settings.get("food_min", 240),
        "bathroom": settings.get("bathroom_min", 150),
        "break": settings.get("break_min", 50),
        "meds": int(os.environ.get("MEDS_INTERVAL_MIN", str(MEDS_INTERVAL_DEFAULT))),
    }
    due: list[dict[str, Any]] = []
    now_utc = datetime.now(timezone.utc)

    for care_type, interval in intervals.items():
        ts = last.get(care_type)
        label = type_labels.get(care_type, care_type)
        if not ts:
            due.append(
                {
                    "type": care_type,
                    "minutes_overdue": interval,
                    "message": f"{label}: no check-in yet",
                }
            )
            continue
        parsed = db.parse_iso(ts)
        if not parsed:
            continue
        elapsed = int((now_utc - parsed).total_seconds() / 60)
        if elapsed >= interval:
            overdue = elapsed - interval
            due.append(
                {
                    "type": care_type,
                    "minutes_overdue": overdue,
                    "message": f"{label} overdue by {overdue} min",
                }
            )
    return due


def greeting(tz_name: str) -> str:
    tz = ZoneInfo(tz_name)
    hour = datetime.now(tz).hour
    if hour < 12:
        part = "Good morning"
    elif hour < 17:
        part = "Good afternoon"
    else:
        part = "Good evening"
    return f"{part}, Bryan"