"""SQLite persistence for care, focus, and settings."""

from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any

CARE_TYPES = frozenset({"water", "food", "bathroom", "break", "meds"})
DEFAULT_SETTINGS = {
    "water_min": 75,
    "food_min": 240,
    "bathroom_min": 150,
    "break_min": 50,
    "quiet_start": "22:30",
    "quiet_end": "07:30",
}


def data_dir() -> str:
    return os.environ.get("DATA_DIR", "/data")


def db_path() -> str:
    path = data_dir()
    os.makedirs(path, exist_ok=True)
    return os.path.join(path, "command-center.db")


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(db_path(), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


@contextmanager
def connection():
    conn = _connect()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS care_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT NOT NULL,
                at TEXT NOT NULL,
                source TEXT NOT NULL DEFAULT 'web'
            );
            CREATE INDEX IF NOT EXISTS idx_care_type_at ON care_log(type, at DESC);

            CREATE TABLE IF NOT EXISTS focus_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject TEXT NOT NULL,
                started_at TEXT NOT NULL,
                stopped_at TEXT,
                budget_min INTEGER NOT NULL,
                source TEXT NOT NULL DEFAULT 'web'
            );
            CREATE INDEX IF NOT EXISTS idx_focus_active ON focus_sessions(stopped_at);

            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            """
        )
        for key, value in DEFAULT_SETTINGS.items():
            conn.execute(
                "INSERT OR IGNORE INTO settings(key, value) VALUES (?, ?)",
                (key, str(value)),
            )


def _iso(dt: datetime) -> str:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(s: str | None) -> datetime | None:
    if not s:
        return None
    s = s.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(s)
    except ValueError:
        return None


def get_settings() -> dict[str, Any]:
    with connection() as conn:
        rows = conn.execute("SELECT key, value FROM settings").fetchall()
    out: dict[str, Any] = dict(DEFAULT_SETTINGS)
    for row in rows:
        k, v = row["key"], row["value"]
        if k.endswith("_min"):
            out[k] = int(v)
        else:
            out[k] = v
    return out


def update_settings(payload: dict[str, Any]) -> dict[str, Any]:
    allowed = set(DEFAULT_SETTINGS.keys())
    with connection() as conn:
        for key, value in payload.items():
            if key not in allowed:
                continue
            conn.execute(
                "INSERT INTO settings(key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (key, str(value)),
            )
    return get_settings()


def record_care(
    care_type: str, at: datetime | None, source: str
) -> dict[str, str | None]:
    if care_type not in CARE_TYPES:
        raise ValueError(f"unknown care type: {care_type}")
    ts = _iso(at or datetime.now(timezone.utc))
    with connection() as conn:
        conn.execute(
            "INSERT INTO care_log(type, at, source) VALUES (?, ?, ?)",
            (care_type, ts, source),
        )
    return get_care_last()


def get_care_last() -> dict[str, str | None]:
    with connection() as conn:
        out: dict[str, str | None] = {t: None for t in CARE_TYPES}
        for t in CARE_TYPES:
            row = conn.execute(
                "SELECT at FROM care_log WHERE type=? ORDER BY at DESC LIMIT 1",
                (t,),
            ).fetchone()
            if row:
                out[t] = row["at"]
    return out


def start_focus(subject: str, budget_min: int, source: str) -> dict[str, Any] | None:
    now = _iso(datetime.now(timezone.utc))
    with connection() as conn:
        conn.execute(
            "UPDATE focus_sessions SET stopped_at=? WHERE stopped_at IS NULL",
            (now,),
        )
        conn.execute(
            "INSERT INTO focus_sessions(subject, started_at, budget_min, source) "
            "VALUES (?, ?, ?, ?)",
            (subject, now, budget_min, source),
        )
    return get_active_focus()


def stop_focus() -> None:
    now = _iso(datetime.now(timezone.utc))
    with connection() as conn:
        conn.execute(
            "UPDATE focus_sessions SET stopped_at=? WHERE stopped_at IS NULL",
            (now,),
        )


def get_active_focus() -> dict[str, Any] | None:
    with connection() as conn:
        row = conn.execute(
            "SELECT subject, started_at, budget_min FROM focus_sessions "
            "WHERE stopped_at IS NULL ORDER BY id DESC LIMIT 1"
        ).fetchone()
    if not row:
        return None
    started = parse_iso(row["started_at"])
    if not started:
        return None
    elapsed = int((datetime.now(timezone.utc) - started).total_seconds() / 60)
    return {
        "subject": row["subject"],
        "started_at": row["started_at"],
        "budget_min": row["budget_min"],
        "elapsed_min": max(0, elapsed),
    }


def focus_today() -> list[dict[str, Any]]:
    """Minutes per subject for sessions that started today (local TZ from env)."""
    import zoneinfo

    tz_name = os.environ.get("TZ", "America/New_York")
    tz = zoneinfo.ZoneInfo(tz_name)
    now_local = datetime.now(tz)
    day_start = now_local.replace(hour=0, minute=0, second=0, microsecond=0)
    day_start_utc = day_start.astimezone(timezone.utc)

    with connection() as conn:
        rows = conn.execute(
            "SELECT subject, started_at, stopped_at FROM focus_sessions "
            "WHERE started_at >= ?",
            (_iso(day_start_utc),),
        ).fetchall()

    totals: dict[str, int] = {}
    now_utc = datetime.now(timezone.utc)
    for row in rows:
        subj = row["subject"]
        started = parse_iso(row["started_at"])
        stopped = parse_iso(row["stopped_at"]) or now_utc
        if not started:
            continue
        mins = max(0, int((stopped - started).total_seconds() / 60))
        totals[subj] = totals.get(subj, 0) + mins
    return [{"subject": k, "minutes": v} for k, v in sorted(totals.items())]