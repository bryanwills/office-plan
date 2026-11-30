"""Morning brief text (Ollama) and speech (Kokoro)."""

from __future__ import annotations

import os
from typing import Any

import httpx


def _ollama_url() -> str:
    return os.environ.get("OLLAMA_URL", "http://100.73.71.29:11434").rstrip("/")


def _kokoro_url() -> str:
    return os.environ.get("KOKORO_URL", "http://100.73.71.29:8880").rstrip("/")


def _brief_model() -> str:
    return os.environ.get("BRIEF_MODEL", "qwen3.5:9b")


def _kokoro_voice() -> str:
    return os.environ.get("KOKORO_VOICE", "bm_george")


def _summary_blurb(summary: dict[str, Any]) -> str:
    parts: list[str] = []
    parts.append(summary.get("greeting", "Hello, Bryan"))
    w = summary.get("weather")
    if w:
        parts.append(
            f"Weather in {w.get('place')}: {w.get('temp_f')}F, {w.get('summary')}."
        )
    cal = summary.get("calendar") or []
    if cal:
        parts.append(f"Next event: {cal[0].get('title')} at {cal[0].get('start')}.")
    email = summary.get("email")
    if email:
        parts.append(f"Unread email: {email.get('unread', 0)}.")
    tasks = summary.get("tasks") or []
    if tasks:
        parts.append(f"Open tasks highlighted: {tasks[0].get('title')}.")
    care_due = (summary.get("care") or {}).get("due") or []
    for item in care_due[:3]:
        parts.append(item.get("message", ""))
    focus = summary.get("focus", {}).get("active")
    if focus:
        parts.append(
            f"Focus now: {focus.get('subject')} ({focus.get('elapsed_min')} min)."
        )
    alerts = summary.get("alerts") or []
    for a in alerts[:2]:
        parts.append(a.get("message", ""))
    return "\n".join(p for p in parts if p)


async def generate_brief_text(summary: dict[str, Any]) -> str:
    ctx = _summary_blurb(summary)
    system = (
        "You are a calm personal assistant for Bryan. Write a spoken morning brief "
        "in 2-4 short sentences. Be warm and concise. Mention overdue care items "
        "kindly, without guilt. No movie quotes, no sir, no copyrighted character voices."
    )
    payload = {
        "model": _brief_model(),
        "messages": [
            {"role": "system", "content": system},
            {
                "role": "user",
                "content": f"Context:\n{ctx}\n\nWrite the brief.",
            },
        ],
        "think": False,
        "stream": False,
    }
    async with httpx.AsyncClient(timeout=120.0) as client:
        r = await client.post(f"{_ollama_url()}/v1/chat/completions", json=payload)
        if r.status_code >= 400:
            r = await client.post(
                f"{_ollama_url()}/api/chat",
                json={
                    "model": _brief_model(),
                    "messages": payload["messages"],
                    "stream": False,
                    "think": False,
                },
            )
        r.raise_for_status()
        data = r.json()
    if "choices" in data:
        return (data["choices"][0]["message"]["content"] or "").strip()
    if "message" in data:
        return (data["message"].get("content") or "").strip()
    return ctx.replace("\n", " ")[:500]


async def synthesize_brief_mp3(text: str) -> bytes:
    body = {
        "model": "kokoro",
        "input": text,
        "voice": _kokoro_voice(),
        "response_format": "mp3",
    }
    async with httpx.AsyncClient(timeout=180.0) as client:
        r = await client.post(f"{_kokoro_url()}/v1/audio/speech", json=body)
        r.raise_for_status()
        return r.content