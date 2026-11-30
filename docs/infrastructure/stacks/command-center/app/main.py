"""Command center API (Tailscale-only via Traefik)."""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app import db
from app import brief as brief_mod
from app import care_logic
from app.cache import SourceCache
from app.sources import ai_status, google_data, mcp_hub, simplefin_data, services_check, weather

STATIC = Path(__file__).resolve().parent.parent / "static"
cache = SourceCache()


def _now_z() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def build_summary() -> dict[str, Any]:
    tz = os.environ.get("TZ", "America/New_York")
    weather_val, _ = cache.get("weather")
    calendar_val, _ = cache.get("calendar")
    email_val, _ = cache.get("email")
    tasks_val, _ = cache.get("tasks")
    # Finances are intentionally disabled (Bryan, 2026-11-30): never fetched, never returned.
    finances_val = None
    services_val, _ = cache.get("services")
    ai_val, _ = cache.get("ai")

    last = db.get_care_last()
    settings = db.get_settings()
    due = care_logic.care_due(last, settings, tz)
    focus_active = db.get_active_focus()
    focus_today = db.focus_today()

    alerts = cache.alerts()

    return {
        "generated_at": _now_z(),
        "greeting": care_logic.greeting(tz),
        "weather": weather_val,
        "calendar": calendar_val if calendar_val is not None else [],
        "email": email_val,
        "tasks": tasks_val if tasks_val is not None else [],
        "finances": finances_val,
        "services": services_val if services_val is not None else [],
        "ai": ai_val
        if ai_val is not None
        else {
            "ollama_up": False,
            "models_loaded": [],
            "kokoro_up": False,
            "searxng_up": False,
        },
        "care": {"last": last, "due": due},
        "focus": {"active": focus_active, "today": focus_today},
        "alerts": alerts,
    }


def build_wall() -> dict[str, Any]:
    summary = build_summary()
    next_event = summary["calendar"][0] if summary["calendar"] else None
    return {
        "time": _now_z(),
        "next_event": next_event,
        "care_due": summary["care"]["due"],
        "focus": summary["focus"]["active"],
        "weather": summary["weather"],
        "alert_count": len(summary["alerts"]),
    }


async def _discover_mcp_background() -> None:
    try:
        await mcp_hub.discover_all()
    except Exception:
        pass


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    import asyncio

    asyncio.create_task(_discover_mcp_background())
    cache.register("weather", 900, weather.fetch_weather)
    cache.register("calendar", 300, google_data.fetch_calendar)
    cache.register("email", 300, google_data.fetch_email)
    cache.register("tasks", 300, google_data.fetch_tasks)
    # cache.register("finances", 1800, simplefin_data.fetch_finances)  # disabled: do not show balances
    cache.register("services", 60, services_check.fetch_services)
    cache.register("ai", 30, ai_status.fetch_ai)
    await cache.start(interval=15)
    yield
    await cache.stop()


app = FastAPI(title="Command Center", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC), name="static")


class CareBody(BaseModel):
    type: Literal["water", "food", "bathroom", "break", "meds"]
    at: str | None = None
    source: Literal["nexus", "wall", "web"] = "web"


class FocusBody(BaseModel):
    action: Literal["start", "stop"]
    subject: str | None = None
    budget_min: int | None = Field(default=None, ge=1, le=24 * 60)
    source: str = "web"


class SettingsBody(BaseModel):
    water_min: int | None = None
    food_min: int | None = None
    bathroom_min: int | None = None
    break_min: int | None = None
    quiet_start: str | None = None
    quiet_end: str | None = None


@app.get("/healthz")
async def healthz() -> PlainTextResponse:
    return PlainTextResponse("ok")


@app.get("/api/summary")
async def api_summary() -> dict[str, Any]:
    return build_summary()


@app.post("/api/care")
async def api_care(body: CareBody) -> dict[str, Any]:
    at = db.parse_iso(body.at) if body.at else None
    try:
        last = db.record_care(body.type, at, body.source)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    return {"ok": True, "last": last}


@app.post("/api/focus")
async def api_focus(body: FocusBody) -> dict[str, Any]:
    if body.action == "stop":
        db.stop_focus()
        return {"ok": True, "active": None}
    if not body.subject or body.budget_min is None:
        raise HTTPException(400, "subject and budget_min required to start")
    active = db.start_focus(body.subject, body.budget_min, body.source)
    return {"ok": True, "active": active}


@app.get("/api/care/settings")
async def get_care_settings() -> dict[str, Any]:
    return db.get_settings()


@app.put("/api/care/settings")
async def put_care_settings(body: SettingsBody) -> dict[str, Any]:
    payload = body.model_dump(exclude_none=True)
    return db.update_settings(payload)


@app.get("/api/wall")
async def api_wall() -> dict[str, Any]:
    return build_wall()


@app.get("/api/brief")
async def api_brief() -> dict[str, str]:
    summary = build_summary()
    text = await brief_mod.generate_brief_text(summary)
    return {"text": text}


@app.get("/api/brief.mp3")
async def api_brief_mp3() -> Response:
    summary = build_summary()
    text = await brief_mod.generate_brief_text(summary)
    audio = await brief_mod.synthesize_brief_mp3(text)
    return Response(content=audio, media_type="audio/mpeg")


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(STATIC / "index.html")


@app.get("/wall")
async def wall_page() -> FileResponse:
    return FileResponse(STATIC / "wall.html")