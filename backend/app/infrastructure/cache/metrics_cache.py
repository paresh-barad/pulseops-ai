"""Cache-ready metrics snapshot store."""

import json
import time
from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class MetricsCache(Protocol):
    """Protocol for metrics cache backends (in-memory, Redis, etc.)."""

    async def get(self, key: str) -> dict[str, Any] | None: ...
    async def set(self, key: str, value: dict[str, Any], ttl_seconds: int) -> None: ...
    async def delete(self, key: str) -> None: ...


class InMemoryMetricsCache:
    """TTL-based in-memory cache for development and single-instance deployments."""

    def __init__(self) -> None:
        self._store: dict[str, tuple[float, dict[str, Any]]] = {}

    async def get(self, key: str) -> dict[str, Any] | None:
        entry = self._store.get(key)
        if not entry:
            return None
        expires_at, value = entry
        if time.monotonic() > expires_at:
            self._store.pop(key, None)
            return None
        return json.loads(json.dumps(value))

    async def set(self, key: str, value: dict[str, Any], ttl_seconds: int) -> None:
        expires_at = time.monotonic() + ttl_seconds
        self._store[key] = (expires_at, json.loads(json.dumps(value)))

    async def delete(self, key: str) -> None:
        self._store.pop(key, None)

    def clear(self) -> None:
        self._store.clear()


_metrics_cache = InMemoryMetricsCache()


def get_metrics_cache() -> MetricsCache:
    return _metrics_cache
