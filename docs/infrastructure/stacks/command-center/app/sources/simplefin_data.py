"""SimpleFIN accounts via MCP hub."""

from __future__ import annotations

from typing import Any

from app.sources import mcp_hub


def _parse_accounts(payload: Any) -> dict[str, Any] | None:
    accounts_raw: list[Any] = []
    if isinstance(payload, dict):
        accounts_raw = payload.get("accounts") or payload.get("items") or []
        if not accounts_raw and "balance" in payload:
            accounts_raw = [payload]
    elif isinstance(payload, list):
        accounts_raw = payload

    accounts: list[dict[str, Any]] = []
    total = 0.0
    for acct in accounts_raw:
        if not isinstance(acct, dict):
            continue
        bal = acct.get("balance") or acct.get("available_balance") or acct.get("amount")
        try:
            balance = float(bal)
        except (TypeError, ValueError):
            balance = 0.0
        total += balance
        accounts.append(
            {
                "name": str(acct.get("name") or acct.get("id") or "Account"),
                "org": str(acct.get("org") or acct.get("institution") or ""),
                "balance": round(balance, 2),
            }
        )
    if not accounts:
        return None
    return {"total": round(total, 2), "currency": "USD", "accounts": accounts}


async def fetch_finances() -> dict[str, Any] | None:
    try:
        raw = await mcp_hub.call_simplefin(["list_accounts"], {})
        return _parse_accounts(raw)
    except Exception as exc:
        root = exc
        while getattr(root, "exceptions", None):
            root = root.exceptions[0]
        if "SIMPLEFIN_ACCESS_URL is not set" in str(root):
            return None  # not configured yet: show "not configured", no alert
        raise