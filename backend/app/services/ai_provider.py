from __future__ import annotations

import json
import re
from abc import ABC, abstractmethod

from app.config import settings

PROMPT = """You are an intelligence extraction engine for a collaboration platform.
Analyze the team communication below and extract structured intelligence.

Extract objects of these types:
- action: a task someone committed to do, with owner and deadline if mentioned
- decision: a choice that was made, with reason and participants
- risk: a threat or blocker that may delay the project
- dependency: something the work depends on
- question: an open question that needs an answer

Respond with ONLY a JSON array. Each element:
{
  "type": "action|decision|risk|dependency|question",
  "summary": "short neutral summary",
  "owner": "person name if mentioned, else empty string",
  "deadline": "due date if mentioned, else empty string",
  "confidence": 0.0-1.0,
  "reason": "for decisions: the rationale; for risks: why it is a risk; else empty",
  "participants": "comma separated names if mentioned, else empty",
  "source_message": "the exact sentence(s) that support this item"
}

Communication:
"""
