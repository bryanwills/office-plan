"""Ollama, Kokoro, and SearXNG status."""

from __future__ import annotations

import os
from typing import Any

import httpx


def _ollama_url() -> str:
    return os.environ.get("OLLAMA_URL", "http://100.73.71.29:11434").rstrip("/")


def _kokoro_url() -> str:
    return os.environ.get("KOKORO_URL", "http://100.73.71.29:8880").rstrip("/")


def _searxng_url() -> str:
    return os.environ.get("SEARXNG_URL", "http://100.73.71.29:8888").rstrip("/")


async def fetch_ai() -> dict[str, Any]:
    ollama_up = False
    models: list[dict[str, Any]] = []
    kokoro_up = False
    searxng_up = False

    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            r = await client.get(f"{_ollama_url()}/api/version")
            ollama_up = r.status_code < 400
        except Exception:
            ollama_up = False

        try:
            r = await client.get(f"{_ollama_url()}/api/ps")
            if r.status_code < 400:
                data = r.json()
                for m in data.get("models") or []:
                    vram = m.get("size_vram") or m.get("size") or 0
                    models.append(
                        {
                            "name": m.get("name") or m.get("model") or "?",
                            "vram_gb": round(int(vram) / (1024**3), 2),
                        }
                    )
        except Exception:
            pass

        try:
            r = await client.get(f"{_kokoro_url()}/v1/audio/voices")
            kokoro_up = r.status_code < 400
        except Exception:
            kokoro_up = False

        try:
            r = await client.get(_searxng_url())
            searxng_up = r.status_code < 400
        except Exception:
            searxng_up = False

    return {
        "ollama_up": ollama_up,
        "models_loaded": models,
        "kokoro_up": kokoro_up,
        "searxng_up": searxng_up,
    }