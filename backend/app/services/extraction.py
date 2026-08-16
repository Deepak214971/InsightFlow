"""AI provider abstraction.

All providers return the same shape: a list of extraction dicts. The rule-based
provider is deterministic and needs no API key, keeping the MVP fully runnable.

Production hardening (Phase 9): HTTP providers apply prompt-injection
sanitization, retry with exponential backoff, and report latency/cost/usage
metrics. Provider output is never trusted: it still passes through schema
validation and business rules in `analysis.py`.
"""

from __future__ import annotations

import json
import re
from abc import ABC, abstractmethod

from app.config import settings
from app.core import observability
from app.core.ai_safety import sanitize_prompt_input
from app.core.reliability import retry
from app.services.ai_provider import PROMPT

ACTION_VERBS = [
    "will", "need to", "have to", "must", "should", "going to", "plan to",
    "coordinate", "prepare", "create", "update", "fix", "implement", "follow up",
    "follow-up", "followup", "send", "share", "review", "test", "submit",
    "deliver", "push", "release", "resolve", "handle", "own", "drive",
    "arrange", "get back", "respond", "schedule", "book", "chase",
]
DEADLINE_WORDS = [
    "today", "tomorrow", "eod", "eow", "monday", "tuesday", "wednesday",
    "thursday", "friday", "saturday", "sunday", "by friday", "by monday",
]
RISK_WORDS = [
    "risk", "block", "blocked", "blocking", "delayed", "delay", "can't",
    "cannot", "won't", "not be able", "unavailable", "hard to", "problem",
    "issues", "issue", "failure", "fail", "stuck", "concern", "worried",
    "danger", "blocker", "dependent on", "waiting on", "pending",
]
DECISION_WORDS = [
    "decide", "decided", "decision", "we will", "let's go with", "going with",
    "agreed", "agree", "move to", "we'll go", "final decision", "settled on",
]
DEPENDENCY_WORDS = [
    "depend", "depends", "dependent", "waiting for", "waiting on", "until",
    "once we get", "as soon as", "before we can", "blocked by", "requires",
    "need the", "need ", "cannot start until", "after the",
]
QUESTION_WORDS = [
    "?", "any idea", "thoughts?", "who should", "what should", "how should",
    "when should", "can someone", "does anyone", "what's the plan",
]

DAY_MAP = {
    "monday": "Monday", "tuesday": "Tuesday", "wednesday": "Wednesday",
    "thursday": "Thursday", "friday": "Friday", "saturday": "Saturday",
    "sunday": "Sunday",
}


class ExtractionProvider(ABC):
    name: str = "base"

    @abstractmethod
    def extract(self, text: str) -> list[dict]:
        """Return a list of extraction dicts."""


class RuleBasedProvider(ExtractionProvider):
    """Deterministic regex/keyword extractor. Works offline, no API key."""

    name = "rule"

    def extract(self, text: str) -> list[dict]:
        items: list[dict] = []
        lowered = text.lower()
        sentences = re.split(r"(?<=[.!?])\s+|\n+", text)
        sentences = [s.strip() for s in sentences if s.strip()]

        for sentence in sentences:
            s_low = sentence.lower()

            # Questions
            if "?" in s_low or any(w in s_low for w in QUESTION_WORDS[1:]):
                items.append(self._make(
                    "question", sentence, sentence, confidence=0.7,
                ))

            # Actions
            matched_verb = next(
                (v for v in ACTION_VERBS if v in s_low), None
            )
            if matched_verb and not s_low.startswith("we can't") and "?" not in s_low:
                deadline = self._find_deadline(s_low)
                owner = self._find_owner(sentence)
                conf = 0.8 if (owner or deadline) else 0.55
                items.append(self._make(
                    "action", sentence, sentence,
                    owner=owner, deadline=deadline, confidence=conf,
                ))

            # Dependencies
            if any(w in s_low for w in DEPENDENCY_WORDS) and "?" not in s_low:
                items.append(self._make(
                    "dependency", sentence, sentence,
                    confidence=0.72,
                ))

            # Risks
            if any(w in s_low for w in RISK_WORDS) and "?" not in s_low:
                items.append(self._make(
                    "risk", sentence, sentence,
                    reason="Flagged by risk indicators in source message.",
                    confidence=0.75,
                ))

            # Decisions
            if any(w in s_low for w in DECISION_WORDS) and "?" not in s_low:
                participants = self._find_owner(sentence)
                items.append(self._make(
                    "decision", sentence, sentence,
                    owner="", deadline="",
                    reason="Decision expressed in the source message.",
                    participants=participants, confidence=0.68,
                ))

        return self._dedupe(items)

    def _make(self, item_type: str, summary: str, source: str,
              owner: str = "", deadline: str = "", confidence: float = 0.5,
              reason: str = "", participants: str = "") -> dict:
        return {
            "type": item_type,
            "summary": summary[:500],
            "owner": owner,
            "deadline": deadline,
            "confidence": round(confidence, 2),
            "reason": reason,
            "participants": participants,
            "source_message": source[:1000],
        }

    def _find_deadline(self, text: str) -> str:
        for word in DEADLINE_WORDS:
            if word in text:
                return DAY_MAP.get(word, word.capitalize())
        return ""

    def _find_owner(self, text: str) -> str:
        # Subject before "will": "Priya will prepare", "Rahul will coordinate"
        m = re.search(r"\b([A-Z][a-zA-Z]+)\s+will\b", text)
        if m:
            name = m.group(1)
            if name not in ("We", "I", "It", "This", "That"):
                return name
        # "by <Name>" fallback only when the token is not a weekday
        m = re.search(r"\bby\s+([A-Z][a-zA-Z]+)\b", text)
        if m:
            name = m.group(1)
            if name.lower() not in DAY_MAP:
                return name
        return ""

    def _dedupe(self, items: list[dict]) -> list[dict]:
        seen = set()
        out = []
        for item in items:
            key = (item["type"], item["summary"][:120].lower())
            if key in seen:
                continue
            seen.add(key)
            out.append(item)
        return out


class HttpJsonProvider(ExtractionProvider):
    """Calls a generic OpenAI-compatible chat completions endpoint."""

    def __init__(self, api_key: str, base_url: str, model: str, name: str):
        self._api_key = api_key
        self._base_url = base_url
        self._model = model
        self.name = name

    def extract(self, text: str) -> list[dict]:
        import httpx

        sanitized, flagged = sanitize_prompt_input(
            text, max_chars=settings.ai_max_input_chars
        )
        if flagged:
            observability.metrics.inc(observability.AI_REJECTED, {"provider": self.name})

        url = self._base_url.rstrip("/") + "/chat/completions"
        payload = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": PROMPT},
                {"role": "user", "content": sanitized},
            ],
            "temperature": 0.2,
        }
        headers = {"Authorization": f"Bearer {self._api_key}"}

        def _call() -> httpx.Response:
            return httpx.post(url, json=payload, headers=headers, timeout=settings.ai_timeout_seconds)

        started = _now()
        try:
            resp = retry(
                _call,
                retries=settings.ai_retries,
                backoff_seconds=settings.ai_retry_backoff_seconds,
            )
            resp.raise_for_status()
            elapsed = _now() - started
            observability.metrics.inc(observability.AI_CALLS, {"provider": self.name})
            observability.metrics.observe(
                observability.AI_DURATION, elapsed, {"provider": self.name}
            )
            # Estimate usage for cost tracking (provider-dependent precision).
            tokens = _estimate_tokens(PROMPT + sanitized)
            observability.metrics.inc(
                observability.AI_INPUT_TOKENS, {"provider": self.name}, value=tokens
            )
            observability.metrics.inc(
                observability.AI_COST_USD, {"provider": self.name}, value=_estimate_cost(tokens)
            )
            content = resp.json()["choices"][0]["message"]["content"]
            return self._parse_content(content)
        except Exception:
            # Fall back to deterministic extraction on any provider failure
            return RuleBasedProvider().extract(text)

    def _parse_content(self, content: str) -> list[dict]:
        content = content.strip()
        # Strip markdown fences if present
        content = re.sub(r"^```(?:json)?\s*", "", content)
        content = re.sub(r"\s*```$", "", content)
        try:
            data = json.loads(content)
        except json.JSONDecodeError:
            start = content.find("[")
            end = content.rfind("]")
            if start == -1 or end == -1:
                return []
            try:
                data = json.loads(content[start : end + 1])
            except json.JSONDecodeError:
                return []
        if not isinstance(data, list):
            return []
        out = []
        for raw in data:
            if not isinstance(raw, dict):
                continue
            item = {
                "type": str(raw.get("type", "")).lower(),
                "summary": str(raw.get("summary", ""))[:500],
                "owner": str(raw.get("owner", "")) or "",
                "deadline": str(raw.get("deadline", "")) or "",
                "confidence": float(raw.get("confidence", 0.0) or 0.0),
                "reason": str(raw.get("reason", "")) or "",
                "participants": str(raw.get("participants", "")) or "",
                "source_message": str(raw.get("source_message", ""))[:1000],
            }
            if item["type"] and item["summary"]:
                out.append(item)
        return out


def get_provider() -> ExtractionProvider:
    provider_name = settings.ai_provider.lower()
    if provider_name == "rule":
        return RuleBasedProvider()

    api_key = settings.user_llm_api_key
    if not api_key:
        return RuleBasedProvider()

    base_url = settings.user_llm_base_url or _default_base_url(provider_name)
    model = settings.user_llm_model or _default_model(provider_name)
    return HttpJsonProvider(api_key=api_key, base_url=base_url, model=model, name=provider_name)


def _default_base_url(provider: str) -> str:
    return {
        "openai": "https://api.openai.com/v1",
        "anthropic": "https://api.anthropic.com/v1",
        "gemini": "https://generativelanguage.googleapis.com/v1beta/openai",
    }.get(provider, "https://api.openai.com/v1")


def _default_model(provider: str) -> str:
    return {
        "openai": "gpt-4o-mini",
        "anthropic": "claude-3-5-haiku-latest",
        "gemini": "gemini-1.5-flash",
    }.get(provider, "gpt-4o-mini")


def _now() -> float:
    import time

    return time.monotonic()


def _estimate_tokens(text: str) -> int:
    """Rough token estimate (~4 chars/token); providers report exact usage
    in production but this keeps cost tracking deterministic offline."""
    return max(1, len(text) // 4)


def _estimate_cost(input_tokens: int) -> float:
    """Approximate USD cost per 1M input tokens for the fallback estimate."""
    return input_tokens / 1_000_000 * 0.6
