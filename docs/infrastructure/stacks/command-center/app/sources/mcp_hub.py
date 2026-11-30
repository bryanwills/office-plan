"""MCP hub client (Streamable HTTP) with startup tool discovery."""

from __future__ import annotations

import json
import logging
import os
import re
from typing import Any

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

logger = logging.getLogger("command_center.mcp")

_DISCOVERED: dict[str, list[str]] = {}


def hub_base() -> str:
    return os.environ.get("MCP_HUB_URL", "http://100.90.171.127:8096").rstrip("/")


def hub_token() -> str:
    return os.environ.get("MCP_HUB_TOKEN", "")


def server_url(name: str) -> str:
    return f"{hub_base()}/servers/{name}/mcp"


def _pick_tool(names: list[str], candidates: list[str]) -> str | None:
    lower = {n.lower(): n for n in names}
    for c in candidates:
        if c.lower() in lower:
            return lower[c.lower()]
    for c in candidates:
        for n in names:
            if c.lower() in n.lower():
                return n
    return None


def _root_cause(exc: BaseException) -> str:
    """Unwrap ExceptionGroup/TaskGroup errors so logs show the real failure."""
    while getattr(exc, "exceptions", None):
        exc = exc.exceptions[0]
    return f"{type(exc).__name__}: {exc}"


def discovered_tools(server: str) -> list[str]:
    return list(_DISCOVERED.get(server, []))


async def discover_server(server: str) -> list[str]:
    token = hub_token()
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    url = server_url(server)
    names: list[str] = []
    try:
        async with httpx.AsyncClient(headers=headers, timeout=15.0) as http:
            async with streamable_http_client(url, http_client=http) as streams:
                async with ClientSession(streams[0], streams[1]) as session:
                    await session.initialize()
                    cursor = None
                    while True:
                        params = {"cursor": cursor} if cursor else None
                        result = await session.list_tools(params=params)
                        for tool in result.tools:
                            names.append(tool.name)
                        if not result.nextCursor:
                            break
                        cursor = result.nextCursor
    except Exception as exc:
        logger.warning("MCP tools/list failed for %s: %s", server, _root_cause(exc))
        return []
    _DISCOVERED[server] = names
    logger.info("MCP server %s tools: %s", server, ", ".join(names) or "(none)")
    return names


async def discover_all() -> None:
    for name in ("google", "simplefin", "time"):
        await discover_server(name)


def _extract_json(text: str) -> Any:
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    match = re.search(r"[\[{][\s\S]*[\]}]", text)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass
    return text


def parse_tool_result(result: Any) -> Any:
    if result.isError:
        parts = []
        for block in result.content:
            if hasattr(block, "text"):
                parts.append(block.text)
        raise RuntimeError("; ".join(parts) or "MCP tool error")
    if not result.content:
        return None
    texts = [b.text for b in result.content if hasattr(b, "text") and b.text]
    combined = "\n".join(texts)
    return _extract_json(combined)


async def call_tool(server: str, tool: str, arguments: dict[str, Any] | None = None) -> Any:
    token = hub_token()
    if not token:
        raise RuntimeError("MCP_HUB_TOKEN is not set")
    headers = {"Authorization": f"Bearer {token}"}
    url = server_url(server)
    args = arguments or {}
    async with httpx.AsyncClient(headers=headers, timeout=120.0) as http:
        async with streamable_http_client(url, http_client=http) as streams:
            async with ClientSession(streams[0], streams[1]) as session:
                await session.initialize()
                result = await session.call_tool(tool, args)
                return parse_tool_result(result)


async def call_google(candidates: list[str], arguments: dict[str, Any]) -> Any:
    names = discovered_tools("google")
    if not names:
        await discover_server("google")
        names = discovered_tools("google")
    tool = _pick_tool(names, candidates)
    if not tool:
        raise RuntimeError(f"no google tool among {candidates}")
    return await call_tool("google", tool, arguments)


async def call_simplefin(candidates: list[str], arguments: dict[str, Any] | None = None) -> Any:
    names = discovered_tools("simplefin")
    if not names:
        await discover_server("simplefin")
        names = discovered_tools("simplefin")
    tool = _pick_tool(names, candidates)
    if not tool:
        raise RuntimeError("simplefin list_accounts tool not found")
    return await call_tool("simplefin", tool, arguments or {})