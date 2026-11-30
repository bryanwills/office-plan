"""Background cache with per-source TTL and graceful partial failure."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable

logger = logging.getLogger("command_center.cache")


@dataclass
class CacheSlot:
    name: str
    ttl_sec: float
    fetch: Callable[[], Awaitable[Any]]
    value: Any = None
    error: str | None = None
    updated_at: datetime | None = None
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)

    def is_stale(self) -> bool:
        if self.updated_at is None:
            return True
        age = (datetime.now(timezone.utc) - self.updated_at).total_seconds()
        return age >= self.ttl_sec


class SourceCache:
    def __init__(self) -> None:
        self.slots: dict[str, CacheSlot] = {}
        self._task: asyncio.Task | None = None
        self._stop = asyncio.Event()

    def register(
        self, name: str, ttl_sec: float, fetch: Callable[[], Awaitable[Any]]
    ) -> None:
        self.slots[name] = CacheSlot(name=name, ttl_sec=ttl_sec, fetch=fetch)

    def get(self, name: str) -> tuple[Any, str | None]:
        slot = self.slots.get(name)
        if not slot:
            return None, "unknown source"
        return slot.value, slot.error

    def alerts(self) -> list[dict[str, str]]:
        out: list[dict[str, str]] = []
        for slot in self.slots.values():
            if slot.error:
                out.append(
                    {
                        "level": "warn",
                        "message": f"{slot.name}: {slot.error}",
                    }
                )
        return out

    async def refresh_one(self, slot: CacheSlot) -> None:
        async with slot.lock:
            try:
                slot.value = await slot.fetch()
                slot.error = None
                slot.updated_at = datetime.now(timezone.utc)
            except Exception as exc:
                root = exc
                while getattr(root, "exceptions", None):  # unwrap anyio/ExceptionGroup
                    root = root.exceptions[0]
                slot.error = f"{type(root).__name__}: {root}"[:200]
                logger.warning("refresh %s failed: %s", slot.name, slot.error)

    async def refresh_stale(self) -> None:
        tasks = []
        for slot in self.slots.values():
            if slot.is_stale():
                tasks.append(self.refresh_one(slot))
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    async def _loop(self, interval: float) -> None:
        while not self._stop.is_set():
            await self.refresh_stale()
            try:
                await asyncio.wait_for(self._stop.wait(), timeout=interval)
            except asyncio.TimeoutError:
                pass

    async def start(self, interval: float = 15.0) -> None:
        await self.refresh_stale()
        self._stop.clear()
        self._task = asyncio.create_task(self._loop(interval))

    async def stop(self) -> None:
        self._stop.set()
        if self._task:
            await self._task
            self._task = None