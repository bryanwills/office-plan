#!/usr/bin/env python3
"""Nexus bridge: lets Nexus (and OpenCode on the Mac) hand ideas to the chief of staff.

MCP over streamable HTTP at /mcp, plus a tiny REST API at /api for clients without MCP.
Wraps buzz-cli. Tailnet only, bearer token required. It can submit ideas and read status,
but it cannot approve anything: approvals come only from Bryan's own Buzz identity.
"""
import json
import os
import subprocess
import time

import uvicorn
from mcp.server.fastmcp import FastMCP  # pinned mcp 1.x; 2.x renames this to mcp.server.MCPServer
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

CHANNEL = os.environ["PROJECTS_CHANNEL_ID"]
CHIEF = os.environ["CHIEF_PUBKEY_HEX"].lower()
TOKEN = os.environ["BRIDGE_TOKEN"]
HOST = os.environ.get("BRIDGE_HOST", "127.0.0.1")
PORT = int(os.environ.get("BRIDGE_PORT", "8097"))

mcp = FastMCP("nexus-bridge")


def buzz(*args, stdin=None):
    r = subprocess.run(["buzz", *args], input=stdin, capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip()[:300] or "buzz failed")
    return r.stdout


def chief_posts(hours):
    since = int(time.time() - hours * 3600)
    events = json.loads(buzz("messages", "get", "--channel", CHANNEL, "--since", str(since), "--format", "agent") or "[]")
    return [{"at": e.get("created_at"), "text": e.get("content", "")} for e in events if (e.get("pubkey") or "").lower() == CHIEF]


@mcp.tool()
def start_project(idea: str, title: str = "", repo: str = "") -> str:
    """Send an idea to the chief of staff. It researches first (at least two days), then posts a plan for
    Bryan to approve in Buzz. repo is optional (owner/name of an existing repo)."""
    text = "idea: " + idea.strip()
    if title:
        text += f"\ntitle: {title.strip()}"
    if repo:
        text += f"\nrepo: {repo.strip()}"
    buzz("messages", "send", "--channel", CHANNEL, "--content", "-", stdin=text)
    return "Sent to the chief of staff. Look for the project number in #projects in a minute."


@mcp.tool()
def project_status(project_id: str = "") -> str:
    """Ask the chief for the status of one project (like P0003) or all open projects. Answer arrives within a minute."""
    buzz("messages", "send", "--channel", CHANNEL, "--content", "-", stdin=f"status {project_id}".strip())
    time.sleep(25)
    posts = chief_posts(0.02)
    return posts[-1]["text"] if posts else "No answer yet. The chief may be restarting; try again in a minute."


@mcp.tool()
def overnight_results(hours: int = 12) -> str:
    """Results the chief posted in the last N hours: research done, plans awaiting approval, draft PRs, blocks."""
    keep = ("done", "plan ready", "blocked", "Morning digest", "approved")
    posts = [p["text"] for p in chief_posts(hours) if any(k in p["text"] for k in keep)]
    return "\n\n".join(posts) if posts else f"Nothing new in the last {hours} hours."


class BearerAuth(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if request.headers.get("authorization") != f"Bearer {TOKEN}":
            return JSONResponse({"error": "unauthorized"}, status_code=401)
        return await call_next(request)


async def api_idea(request: Request):
    body = await request.json()
    return JSONResponse({"ok": True, "message": start_project(body.get("idea", ""), body.get("title", ""), body.get("repo", ""))})


async def api_results(request: Request):
    return JSONResponse({"text": overnight_results(int(request.query_params.get("hours", "12")))})


app = mcp.streamable_http_app()          # serves /mcp
app.add_route("/api/ideas", api_idea, methods=["POST"])
app.add_route("/api/results", api_results, methods=["GET"])
app.add_middleware(BearerAuth)

if __name__ == "__main__":
    uvicorn.run(app, host=HOST, port=PORT)
