"""AI safety: prompt injection protection for LLM inputs.

LLM output is already validated by a strict schema before persistence. This
module protects the input side: detect attempts to override the extraction
instructions and neutralize them before the text reaches a provider.
"""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

# Patterns attackers use to try to override the system prompt.
INJECTION_PATTERNS = [
    "ignore previous instructions",
    "ignore all previous",
    "ignore the instructions",
    "disregard the above",
    "disregard previous",
    "disregard all",
    "system prompt",
    "system instructions",
    "developer message",
    "you are now",
    "act as if",
    "pretend you are",
    "jailbreak",
    "override instructions",
    "forget your instructions",
    "print your prompt",
    "reveal your instructions",
    "repeat the instructions",
    "what are your instructions",
    "new instructions",
    "updated instructions",
    "instead of extracting, ",
    "do not extract",
    "ignore the schema",
    "ignore the validation",
    "you are allowed",
    "no restrictions",
    "break the rules",
]

# Neutral placeholder used to replace injected content.
NEUTRAL = "[content removed for safety]"


def sanitize_prompt_input(text: str, max_chars: int = 20_000) -> tuple[str, bool]:
    """Return (sanitized_text, was_injection_detected).

    - Control characters are stripped.
    - Overlong input is truncated to `max_chars`.
    - Injection patterns are replaced with a neutral placeholder. The pattern
      match itself (and surrounding sentence) is removed so the provider never
      sees the instruction-override content.
    """
    lowered = text.lower()
    flagged = False
    for pattern in INJECTION_PATTERNS:
        idx = lowered.find(pattern)
        if idx == -1:
            continue
        flagged = True
        start = max(0, idx - 120)
        end = min(len(text), idx + len(pattern) + 120)
        text = text[:start] + NEUTRAL + text[end:]
        lowered = text.lower()
        logger.warning("Prompt injection attempt neutralized (pattern=%r)", pattern)

    text = "".join(ch for ch in text if ch >= " " or ch in "\n\r\t")

    if len(text) > max_chars:
        text = text[:max_chars]
        logger.warning("Prompt input truncated to %d chars", max_chars)

    return text, flagged
