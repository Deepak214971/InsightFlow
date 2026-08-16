"""Reliability primitives: retry with exponential backoff and an
idempotency-key store so mutations are safe to replay.

The idempotency store is an in-memory dict with TTL, suitable for a single
process. For multi-instance production, swap this for Redis-backed storage
behind the same interface.
"""

from __future__ import annotations

import logging
import threading
import time
from collections import OrderedDict
from typing import Callable, TypeVar

logger = logging.getLogger(__name__)

T = TypeVar("T")


def retry(
    func: Callable[[], T],
    retries: int = 3,
    backoff_seconds: float = 0.5,
    exceptions: tuple[type[Exception], ...] = (Exception,),
) -> T:
    """Run `func`, retrying with exponential backoff on failure.

    Raises the last exception when retries are exhausted.
    """
    attempt = 0
    last_exc: Exception | None = None
    while attempt <= retries:
        try:
            return func()
        except exceptions as exc:  # noqa: PERF203
            last_exc = exc
            if attempt >= retries:
                break
            delay = backoff_seconds * (2**attempt)
            logger.warning("Retry %d/%d after error: %s", attempt + 1, retries, exc)
            time.sleep(delay)
            attempt += 1
    assert last_exc is not None
    raise last_exc


class IdempotencyStore:
    """TTL-based idempotency key store keyed by (key, route).

    Records the JSON result of a completed mutation; replays return the same
    result instead of executing again.
    """

    def __init__(self, ttl_seconds: int = 3600, max_entries: int = 10_000):
        self._ttl = ttl_seconds
        self._max = max_entries
        self._lock = threading.Lock()
        self._store: OrderedDict[tuple[str, str], tuple[float, dict]] = OrderedDict()

    def get(self, key: str, route: str) -> dict | None:
        with self._lock:
            entry = self._store.get((key, route))
            if entry is None:
                return None
            expires_at, payload = entry
            if time.monotonic() > expires_at:
                del self._store[(key, route)]
                return None
            return payload

    def put(self, key: str, route: str, payload: dict) -> None:
        with self._lock:
            entry = (time.monotonic() + self._ttl, payload)
            self._store[(key, route)] = entry
            self._store.move_to_end((key, route))
            while len(self._store) > self._max:
                self._store.popitem(last=False)

    def clear(self) -> None:
        with self._lock:
            self._store.clear()


idempotency_store = IdempotencyStore()
