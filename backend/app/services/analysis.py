"""Analysis pipeline: LLM -> validation -> business rules -> persistence.

LLM output is treated as untrusted and never directly updates business data.
"""

from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.core import observability
from app.models.models import IntelligenceItem, IntelligenceStatus, IntelligenceType
from app.services.extraction import get_provider

logger = logging.getLogger(__name__)

VALID_TYPES = {t.value for t in IntelligenceType}

PROVIDER_COST = {
    "rule": 0.0,
    "openai": 0.0006,
    "anthropic": 0.0006,
    "gemini": 0.0003,
}


def analyze_discussion(db: Session, discussion_id: int, text: str) -> int:
    """Run the full pipeline and persist validated intelligence items.

    Returns the number of items created. Low-confidence items are stored as
    drafts requiring human confirmation.
    """
    provider = get_provider()
    raw_items = provider.extract(text)

    created = 0
    existing = _existing_signatures(db, discussion_id)
    for raw in raw_items:
        item = _validate(raw)
        if item is None:
            continue
        if _violates_business_rules(item, existing):
            continue

        signature = _signature(item)
        if signature in existing:
            continue
        existing.add(signature)

        obj = IntelligenceItem(
            discussion_id=discussion_id,
            item_type=item["type"],
            summary=item["summary"],
            owner=item["owner"],
            deadline=item["deadline"],
            confidence=item["confidence"],
            status=(
                IntelligenceStatus.DRAFT
                if item["confidence"] < settings.extraction_confidence_threshold
                else IntelligenceStatus.CONFIRMED
            ),
            reason=item["reason"],
            participants=item["participants"],
            source_message=item["source_message"],
            provider=provider.name,
        )
        db.add(obj)
        created += 1

    db.commit()
    if created:
        observability.metrics.inc(
            observability.INTELLIGENCE_CREATED, {"provider": provider.name}, value=created
        )
    return created


def _validate(raw: dict) -> dict | None:
    """Schema validation: reject malformed or unsafe input from the provider."""
    item_type = str(raw.get("type", "")).strip().lower()
    summary = str(raw.get("summary", "")).strip()
    if item_type not in VALID_TYPES:
        return None
    if not summary:
        return None
    if len(summary) > 1000:
        return None

    confidence = raw.get("confidence")
    try:
        confidence = float(confidence)
    except (TypeError, ValueError):
        confidence = 0.0
    confidence = max(0.0, min(1.0, confidence))

    owner = str(raw.get("owner", "") or "").strip()[:255]
    deadline = str(raw.get("deadline", "") or "").strip()[:64]
    reason = str(raw.get("reason", "") or "").strip()[:2000]
    participants = str(raw.get("participants", "") or "").strip()[:2000]
    source = str(raw.get("source_message", "") or "").strip()[:2000]

    return {
        "type": item_type,
        "summary": summary,
        "owner": owner,
        "deadline": deadline,
        "confidence": confidence,
        "reason": reason,
        "participants": participants,
        "source_message": source,
    }


def _violates_business_rules(item: dict, existing: set[str]) -> bool:
    """Business rules that reject otherwise schema-valid items."""
    # Rule: actions/dependencies with confidence below floor are still kept,
    # but marked draft by threshold. Reject zero-confidence noise.
    if item["confidence"] <= 0.05 and item["type"] != "question":
        return True
    # Rule: an item that repeats an existing confirmed item is skipped.
    if _signature(item) in existing:
        return True
    return False


def _signature(item: dict) -> str:
    return f"{item['type']}:{item['summary'][:120].lower()}"


def _existing_signatures(db: Session, discussion_id: int) -> set[str]:
    stmt = select(IntelligenceItem).where(
        IntelligenceItem.discussion_id == discussion_id,
        IntelligenceItem.status != IntelligenceStatus.REJECTED,
    )
    return {_signature_from_obj(o) for o in db.execute(stmt).scalars()}


def _signature_from_obj(obj: IntelligenceItem) -> str:
    return f"{obj.item_type.value}:{obj.summary[:120].lower()}"
