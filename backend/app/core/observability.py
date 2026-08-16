"""Observability primitives: structured JSON logging and a lightweight
metrics registry that exports Prometheus text format.

Kept dependency-free so the MVP runs anywhere; swap for OpenTelemetry +
Prometheus client in production without changing call sites.
"""

from __future__ import annotations

import json
import logging
import threading
import time
from collections import defaultdict
from datetime import datetime, timezone


# ---- Structured JSON logging ------------------------------------------------

class JsonFormatter(logging.Formatter):
    """Format log records as single-line JSON for machine parsing."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        extra = getattr(record, "extra_fields", None)
        if extra:
            payload.update(extra)
        return json.dumps(payload, default=str)


def setup_logging(json_output: bool = True, level: int = logging.INFO) -> None:
    root = logging.getLogger()
    root.setLevel(level)
    for handler in list(root.handlers):
        root.removeHandler(handler)
    handler = logging.StreamHandler()
    if json_output:
        handler.setFormatter(JsonFormatter())
    else:
        handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
        )
    root.addHandler(handler)


# ---- Metrics registry -------------------------------------------------------

class MetricsRegistry:
    """Minimal Prometheus-style counter/histogram registry.

    - counters: monotonically increasing values (requests, errors, cost)
    - histograms: observations bucketed into Prometheus-style le buckets
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._counters: dict[tuple[str, tuple, ...], float] = defaultdict(float)
        self._histograms: dict[tuple[str, tuple, ...], list[float]] = defaultdict(list)
        self._counter_docs: dict[str, str] = {}
        self._histogram_docs: dict[str, str] = {}

    def inc(self, name: str, labels: dict | None = None, value: float = 1.0, doc: str = "") -> None:
        key = (name, _label_tuple(labels))
        with self._lock:
            if name not in self._counter_docs and doc:
                self._counter_docs[name] = doc
            self._counters[key] += value

    def observe(self, name: str, value: float, labels: dict | None = None, doc: str = "") -> None:
        key = (name, _label_tuple(labels))
        with self._lock:
            if name not in self._histogram_docs and doc:
                self._histogram_docs[name] = doc
            self._histograms[key].append(value)

    def render(self) -> str:
        lines: list[str] = []
        with self._lock:
            for name in sorted({k[0] for k in self._counters}):
                doc = self._counter_docs.get(name, "")
                lines.append(f"# HELP {name} {doc}")
                lines.append(f"# TYPE {name} counter")
                for (n, labels), value in sorted(self._counters.items()):
                    if n != name:
                        continue
                    lines.append(f"{n}{_label_str(labels)} {value}")
            for name in sorted({k[0] for k in self._histograms}):
                doc = self._histogram_docs.get(name, "")
                lines.append(f"# HELP {name} {doc}")
                lines.append(f"# TYPE {name} histogram")
                for (n, labels), observations in sorted(self._histograms.items()):
                    if n != name:
                        continue
                    total = len(observations)
                    for le, count in _buckets(observations):
                        label_suffix = _label_str(labels)
                        lines.append(
                            f'{n}_bucket{{le="{le}"}}' + label_suffix + f" {count}"
                        )
                    lines.append(f"{n}_sum{_label_str(labels)} {sum(observations)}")
                    lines.append(f"{n}_count{_label_str(labels)} {total}")
        return "\n".join(lines) + "\n"


BUCKETS = (0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, float("inf"))


def _buckets(observations: list[float]) -> list[tuple[str, int]]:
    out = []
    for le in BUCKETS:
        count = sum(1 for v in observations if v <= le)
        label = "+Inf" if le == float("inf") else f"{le:g}"
        out.append((label, count))
    return out


def _label_tuple(labels: dict | None) -> tuple:
    if not labels:
        return ()
    return tuple(sorted((str(k), str(v)) for k, v in labels.items()))


def _label_str(labels: tuple) -> str:
    if not labels:
        return ""
    parts = ",".join(f'{k}="{v}"' for k, v in labels)
    return "{" + parts + "}"


metrics = MetricsRegistry()

HTTP_REQUESTS = "http_requests_total"
HTTP_DURATION = "http_request_duration_seconds"
HTTP_ERRORS = "http_errors_total"
RATE_LIMITED = "http_rate_limited_total"
AI_CALLS = "ai_calls_total"
AI_DURATION = "ai_call_duration_seconds"
AI_INPUT_TOKENS = "ai_input_tokens_total"
AI_COST_USD = "ai_cost_usd_total"
AI_REJECTED = "ai_prompt_rejected_total"
INTELLIGENCE_CREATED = "intelligence_items_created_total"


class MetricsMiddleware:
    """Record per-request metrics keyed by method, path, and status class."""

    def __init__(self, app, registry: MetricsRegistry = metrics):
        self.app = app
        self.registry = registry

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        import time as _time

        from starlette.requests import Request

        request = Request(scope, receive)
        method = scope.get("method", "GET")
        path = _metric_path(scope.get("path", ""))

        async def send_wrapper(message):
            if message["type"] == "http.response.start":
                status = message.get("status", 200)
                labels = {"method": method, "path": path, "status": str(status)}
                self.registry.inc(HTTP_REQUESTS, labels)
                if status >= 500:
                    self.registry.inc(HTTP_ERRORS, labels)
                duration = _time.monotonic() - start
                self.registry.observe(HTTP_DURATION, duration, {"method": method, "path": path})
            await send(message)

        start = _time.monotonic()
        await self.app(scope, receive, send_wrapper)


def _metric_path(path: str) -> str:
    """Normalize paths with ids to a small cardinality label."""
    segments = path.split("/")
    normalized = []
    for seg in segments:
        if seg.isdigit() or (seg.startswith("#") and seg[1:].isdigit()):
            normalized.append("{id}")
        else:
            normalized.append(seg)
    return "/".join(normalized)
