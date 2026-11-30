"""Read-only SimpleFIN Bridge MCP server (stdio)."""

from __future__ import annotations

import json
import os
import time
from collections import defaultdict
from typing import Any
from urllib.parse import urlparse

import httpx
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("simplefin")

_ACCOUNTS_TTL_SEC = 600
_accounts_cache: dict[str, Any] = {"fetched_at": 0.0, "payload": None}


def _redact(msg: str, secret: str) -> str:
    if not secret:
        return msg
    return msg.replace(secret, "***")


def _parse_access_url(raw: str) -> tuple[str, tuple[str, str]]:
    parsed = urlparse(raw.strip())
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("SIMPLEFIN_ACCESS_URL is missing or invalid")
    username = parsed.username or ""
    password = parsed.password or ""
    host = parsed.hostname
    if parsed.port:
        host = f"{host}:{parsed.port}"
    base = f"{parsed.scheme}://{host}{parsed.path.rstrip('/')}"
    return base, (username, password)


def _access_url_env() -> tuple[str, tuple[str, str]]:
    raw = os.environ.get("SIMPLEFIN_ACCESS_URL", "").strip()
    if not raw:
        raise RuntimeError("SIMPLEFIN_ACCESS_URL is not set")
    return _parse_access_url(raw)


def _fetch_accounts(
    client: httpx.Client,
    base: str,
    auth: tuple[str, str],
    *,
    start_date: int,
    end_date: int,
    balances_only: bool,
    pending: bool,
) -> dict[str, Any]:
    params: dict[str, str | int] = {
        "start-date": start_date,
        "end-date": end_date,
    }
    if pending:
        params["pending"] = 1
    if balances_only:
        params["balances-only"] = 1

    try:
        resp = client.get(f"{base}/accounts", params=params, auth=auth, timeout=60.0)
        resp.raise_for_status()
    except httpx.HTTPError as exc:
        secret = auth[1]
        raise RuntimeError(_redact(f"SimpleFIN request failed: {exc}", secret)) from exc

    return resp.json()


def _get_accounts_payload(
    *,
    start_date: int | None = None,
    end_date: int | None = None,
    balances_only: bool = False,
    pending: bool = False,
) -> dict[str, Any]:
    now = time.time()
    use_cache = (
        balances_only
        and not pending
        and _accounts_cache["payload"] is not None
        and (now - float(_accounts_cache["fetched_at"])) < _ACCOUNTS_TTL_SEC
    )
    if use_cache:
        return _accounts_cache["payload"]

    base, auth = _access_url_env()
    end = end_date if end_date is not None else int(now)
    start = start_date if start_date is not None else end - 86400

    with httpx.Client() as client:
        payload = _fetch_accounts(
            client,
            base,
            auth,
            start_date=start,
            end_date=end,
            balances_only=balances_only,
            pending=pending,
        )

    if balances_only and not pending:
        _accounts_cache["fetched_at"] = now
        _accounts_cache["payload"] = payload
    return payload


def _compact(data: Any) -> str:
    return json.dumps(data, separators=(",", ":"), ensure_ascii=False)


@mcp.tool()
def list_accounts() -> str:
    """List SimpleFIN accounts with balances (cached 10 minutes)."""
    payload = _get_accounts_payload(balances_only=True, pending=False)
    out = []
    for acct in payload.get("accounts", []):
        out.append(
            {
                "id": acct.get("id"),
                "org_name": acct.get("org", {}).get("name")
                if isinstance(acct.get("org"), dict)
                else acct.get("org"),
                "account_name": acct.get("name"),
                "currency": acct.get("currency"),
                "balance": acct.get("balance"),
                "available_balance": acct.get("available-balance"),
                "balance_date": acct.get("balance-date"),
            }
        )
    return _compact(out)


def _transaction_rows(account_id: str, days: int) -> list[dict[str, Any]]:
    days = max(1, min(int(days), 90))
    end = int(time.time())
    start = end - days * 86400
    payload = _get_accounts_payload(
        start_date=start, end_date=end, balances_only=False, pending=True
    )
    rows: list[dict[str, Any]] = []
    for acct in payload.get("accounts", []):
        acct_id = acct.get("id", "")
        if account_id and acct_id != account_id:
            continue
        for txn in acct.get("transactions") or []:
            rows.append(
                {
                    "account_id": acct_id,
                    "date": txn.get("posted") or txn.get("transacted_at"),
                    "amount": txn.get("amount"),
                    "description": txn.get("description"),
                    "payee": txn.get("payee"),
                    "pending": txn.get("pending"),
                }
            )
    rows.sort(key=lambda r: (r.get("date") or 0), reverse=True)
    return rows


@mcp.tool()
def get_transactions(account_id: str = "", days: int = 30) -> str:
    """Return recent transactions; optional account_id filter."""
    return _compact(_transaction_rows(account_id, days))


@mcp.tool()
def spending_summary(days: int = 30) -> str:
    """Sum outflows by description/payee (top 15)."""
    days = max(1, min(int(days), 90))
    raw = _transaction_rows(account_id="", days=days)
    totals: dict[str, float] = defaultdict(float)
    for txn in raw:
        try:
            amount = float(txn.get("amount") or 0)
        except (TypeError, ValueError):
            continue
        if amount >= 0:
            continue
        label = (txn.get("payee") or txn.get("description") or "unknown").strip()
        totals[label] += abs(amount)
    top = sorted(totals.items(), key=lambda kv: kv[1], reverse=True)[:15]
    return _compact([{"label": k, "total_outflow": round(v, 2)} for k, v in top])


if __name__ == "__main__":
    mcp.run(transport="stdio")