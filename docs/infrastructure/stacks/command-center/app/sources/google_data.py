"""Google calendar, Gmail, and Tasks via MCP hub."""

from __future__ import annotations

import os
import re
from datetime import datetime, timedelta, timezone
from typing import Any
from zoneinfo import ZoneInfo

from app.sources import mcp_hub


def _google_email() -> str:
    return os.environ.get("USER_GOOGLE_EMAIL", "").strip()


def _parse_events(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, dict):
        for key in ("events", "items", "calendar_events", "results"):
            if key in payload and isinstance(payload[key], list):
                payload = payload[key]
                break
    if not isinstance(payload, list):
        return []

    out: list[dict[str, Any]] = []
    for ev in payload:
        if not isinstance(ev, dict):
            continue
        title = (
            ev.get("summary")
            or ev.get("title")
            or ev.get("name")
            or "(no title)"
        )
        start = ev.get("start") or ev.get("start_time") or {}
        end = ev.get("end") or ev.get("end_time") or {}
        if isinstance(start, dict):
            start_s = start.get("dateTime") or start.get("date") or ""
        else:
            start_s = str(start)
        if isinstance(end, dict):
            end_s = end.get("dateTime") or end.get("date") or ""
        else:
            end_s = str(end)
        loc = ev.get("location")
        out.append(
            {
                "title": title,
                "start": _to_utc_z(start_s),
                "end": _to_utc_z(end_s),
                "location": loc if loc else None,
            }
        )
    return out


def _to_utc_z(value: str) -> str:
    if not value:
        return ""
    if value.endswith("Z"):
        return value
    if len(value) == 10 and value.count("-") == 2:
        return f"{value}T00:00:00Z"
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return value



# workspace-mcp returns formatted text, not JSON. These parse its current output.
_EVENT_LINE = re.compile(r'^- "(?P<title>.*)" \(Starts: (?P<start>\S+?)[ ,\[].*?Ends: (?P<end>\S+?)[ ,\[\)]', re.M)
_TASK_LINE = re.compile(r'^- (?P<title>.*?) \(ID: [^)]+\)\s*\n(?P<body>(?:  .*\n?)*)', re.M)


def _events_from_text(text: str) -> list[dict[str, Any]]:
    out = []
    for m in _EVENT_LINE.finditer(text):
        all_day = len(m["start"]) == 10
        if all_day:
            tz = ZoneInfo(os.environ.get("TZ", "America/New_York"))
            start = datetime.fromisoformat(m["start"]).replace(tzinfo=tz).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            end = datetime.fromisoformat(m["end"]).replace(tzinfo=tz).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        else:
            start, end = _to_utc_z(m["start"]), _to_utc_z(m["end"])
        out.append({"title": m["title"], "start": start, "end": end, "all_day": all_day, "location": None})
    return out


def _email_from_text(text: str) -> dict[str, Any]:
    found = re.search(r"Found (\d+) messages", text)
    top = []
    for block in re.split(r"\n\s*\d+\. Message ID:", text)[1:]:
        subj = re.search(r"^\s*Subject: (.*)$", block, re.M)
        frm = re.search(r"^\s*From: (.*)$", block, re.M)
        sender = (frm.group(1) if frm else "?").strip()
        sender = re.sub(r"\s*<[^>]+>$", "", sender).strip('" ') or sender
        top.append({"from": sender, "subject": (subj.group(1).strip() if subj else "(no subject)")})
    return {"unread": int(found.group(1)) if found else len(top), "top": top[:5]}


def _tasks_from_text(text: str) -> list[dict[str, Any]]:
    out = []
    for m in _TASK_LINE.finditer(text):
        title = m["title"].strip()
        body = m["body"] or ""
        if not title or re.search(r"Status: completed", body):
            continue
        due = re.search(r"Due: (\S+)", body)
        out.append({"title": title, "due": _to_utc_z(due.group(1)) if due else None})
    return out


async def fetch_calendar() -> list[dict[str, Any]]:
    email = _google_email()
    if not email:
        return []
    tz = ZoneInfo(os.environ.get("TZ", "America/New_York"))
    now = datetime.now(tz)
    end = now + timedelta(hours=24)
    args_variants = [
        {
            "user_google_email": email,
            "time_min": now.isoformat(),
            "time_max": end.isoformat(),
            "max_results": 8,
        },
        {"user_google_email": email, "max_results": 8},
        {"user_google_email": email},
    ]
    candidates = [
        "get_events",
        "list_events",
        "list_calendar_events",
        "get_calendar_events",
        "search_events",
    ]
    last_err: Exception | None = None
    for args in args_variants:
        try:
            raw = await mcp_hub.call_google(candidates, args)
            events = _events_from_text(raw) if isinstance(raw, str) else _parse_events(raw)
            events.sort(key=lambda e: e.get("start", ""))
            return events[:8]
        except Exception as exc:
            last_err = exc
    if last_err:
        raise last_err
    return []


def _parse_email(payload: Any) -> dict[str, Any] | None:
    messages: list[dict[str, Any]] = []
    unread = 0
    if isinstance(payload, dict):
        unread = int(payload.get("unread") or payload.get("unread_count") or 0)
        for key in ("messages", "results", "emails", "top"):
            if key in payload and isinstance(payload[key], list):
                messages = payload[key]
                break
        if not messages and "text" in payload:
            return {"unread": unread, "top": []}
    elif isinstance(payload, list):
        messages = payload
        unread = len(messages)

    top: list[dict[str, str]] = []
    for msg in messages[:5]:
        if not isinstance(msg, dict):
            continue
        top.append(
            {
                "from": str(msg.get("from") or msg.get("sender") or "?"),
                "subject": str(msg.get("subject") or msg.get("title") or "(no subject)"),
            }
        )
    return {"unread": unread, "top": top}


async def fetch_email() -> dict[str, Any] | None:
    email = _google_email()
    if not email:
        return None
    args_variants = [
        {"user_google_email": email, "query": "is:unread in:inbox", "page_size": 25, "include_headers": True},
    ]
    candidates = [
        "search_gmail_messages",
        "gmail_search",
        "search_messages",
        "list_gmail_messages",
        "get_unread_email_count",
    ]
    last_err: Exception | None = None
    for args in args_variants:
        try:
            raw = await mcp_hub.call_google(candidates, args)
            parsed = _email_from_text(raw) if isinstance(raw, str) else _parse_email(raw)
            if parsed is not None:
                if parsed["unread"] == 0 and parsed["top"]:
                    parsed["unread"] = len(parsed["top"])
                return parsed
        except Exception as exc:
            last_err = exc
    if last_err:
        raise last_err
    return {"unread": 0, "top": []}


def _parse_tasks(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, dict):
        for key in ("tasks", "items", "results"):
            if key in payload and isinstance(payload[key], list):
                payload = payload[key]
                break
    if not isinstance(payload, list):
        return []
    out: list[dict[str, Any]] = []
    for t in payload:
        if not isinstance(t, dict):
            continue
        title = t.get("title") or t.get("name") or "(task)"
        due = t.get("due") or t.get("due_date") or t.get("dueDate")
        if due:
            due = _to_utc_z(str(due))
        out.append({"title": title, "due": due})
    return out[:8]


async def fetch_tasks() -> list[dict[str, Any]]:
    email = _google_email()
    if not email:
        return []
    lists_raw = await mcp_hub.call_google(["list_task_lists"], {"user_google_email": email})
    ids = re.findall(r"\(ID: ([^)]+)\)", lists_raw) if isinstance(lists_raw, str) else []
    tasks: list[dict[str, Any]] = []
    for list_id in ids[:3]:
        raw = await mcp_hub.call_google(
            ["list_tasks"],
            {"user_google_email": email, "task_list_id": list_id, "max_results": 20, "show_completed": False},
        )
        tasks += _tasks_from_text(raw) if isinstance(raw, str) else _parse_tasks(raw)
    with_due = [t for t in tasks if t.get("due")]
    without = [t for t in tasks if not t.get("due")]
    with_due.sort(key=lambda t: t["due"] or "")
    return (with_due + without)[:8]