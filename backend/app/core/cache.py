"""In-memory TTL + LRU cache for embeddings, reranker scores, and catalog lookups."""

from __future__ import annotations

import hashlib
import time
from collections import OrderedDict
from threading import RLock
from typing import Generic, TypeVar

ValueT = TypeVar("ValueT")


class TTLLRUCache(Generic[ValueT]):
    """Thread-safe bounded LRU cache with per-entry TTL expiration."""

    def __init__(self, *, max_size: int = 2048, ttl_seconds: float = 1800.0) -> None:
        self._max_size = max(1, max_size)
        self._ttl = max(0.1, ttl_seconds)
        self._store: OrderedDict[str, tuple[float, ValueT]] = OrderedDict()
        self._lock = RLock()
        self._hits = 0
        self._misses = 0

    @staticmethod
    def make_key(*parts: str) -> str:
        joined = "\x1f".join(parts)
        return hashlib.sha256(joined.encode("utf-8")).hexdigest()

    def get(self, key: str) -> ValueT | None:
        now = time.monotonic()
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                self._misses += 1
                return None
            expires_at, value = entry
            if now >= expires_at:
                del self._store[key]
                self._misses += 1
                return None
            self._store.move_to_end(key)
            self._hits += 1
            return value

    def set(self, key: str, value: ValueT) -> None:
        expires_at = time.monotonic() + self._ttl
        with self._lock:
            if key in self._store:
                self._store.move_to_end(key)
            self._store[key] = (expires_at, value)
            while len(self._store) > self._max_size:
                self._store.popitem(last=False)

    def clear(self) -> None:
        with self._lock:
            self._store.clear()
            self._hits = 0
            self._misses = 0

    @property
    def stats(self) -> dict[str, int | float]:
        with self._lock:
            total = self._hits + self._misses
            return {
                "size": len(self._store),
                "hits": self._hits,
                "misses": self._misses,
                "hit_rate": round(self._hits / total, 4) if total > 0 else 0.0,
            }
