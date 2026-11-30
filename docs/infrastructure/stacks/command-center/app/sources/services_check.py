"""HTTP health checks for configurable services."""

from __future__ import annotations

import json
import os
from typing import Any

import httpx

DEFAULT_SERVICES = [
    {"name": "buzz", "group": "apps", "url": "https://buzz.bryanwills.dev/health"},
    {
        "name": "mcp-hub",
        "group": "infra",
        "url": "http://100.90.171.127:8096/status",
        "bearer_env": "MCP_HUB_TOKEN",
    },
    {"name": "argo", "group": "infra", "url": "https://argo.bryanwills.dev"},
    {"name": "vaultwarden", "group": "apps", "url": "https://vault.bryanwills.dev/alive"},
    {"name": "ghost", "group": "apps", "url": "https://blog.bryanwills.dev"},
    {"name": "docmost", "group": "apps", "url": "https://docmost.bryanwills.dev"},
    {"name": "affine", "group": "apps", "url": "https://affine.bryanwills.dev"},
    {"name": "n8n", "group": "automation", "url": "https://n8n.bryanwills.dev"},
    {"name": "grafana", "group": "observability", "url": "https://grafana.bryanwills.dev"},
    {"name": "uptime", "group": "observability", "url": "https://status.bryanwills.dev"},
]


def service_list() -> list[dict[str, Any]]:
    raw = os.environ.get("SERVICES_JSON")
    if raw:
        try:
            data = json.loads(raw)
            if isinstance(data, list):
                return data
        except json.JSONDecodeError:
            pass
    return DEFAULT_SERVICES


async def check_one(entry: dict[str, Any]) -> dict[str, Any]:
    name = str(entry.get("name", "unknown"))
    group = str(entry.get("group", "other"))
    url = str(entry.get("url", ""))
    headers: dict[str, str] = {}
    bearer_env = entry.get("bearer_env")
    if bearer_env:
        token = os.environ.get(str(bearer_env), "")
        if token:
            headers["Authorization"] = f"Bearer {token}"
    status = "down"
    detail = "no response"
    try:
        async with httpx.AsyncClient(timeout=5.0, follow_redirects=True) as client:
            resp = await client.get(url, headers=headers)
        if resp.status_code < 400:
            status = "up"
            detail = f"HTTP {resp.status_code}"
        elif resp.status_code < 500:
            status = "degraded"
            detail = f"HTTP {resp.status_code}"
        else:
            status = "down"
            detail = f"HTTP {resp.status_code}"
    except Exception as exc:
        detail = str(exc)[:120]
    return {"name": name, "group": group, "status": status, "detail": detail}


async def fetch_services() -> list[dict[str, Any]]:
    entries = service_list()
    out: list[dict[str, Any]] = []
    async with httpx.AsyncClient(timeout=5.0) as _:
        for entry in entries:
            out.append(await check_one(entry))
    return out