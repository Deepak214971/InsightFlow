"""Dashboard aggregation service."""

from __future__ import annotations

import re
from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.models import (
    Discussion,
    IntelligenceItem,
    IntelligenceStatus,
    IntelligenceType,
    Project,
)

MONTHS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}


def _health_band(healthy: bool, at_risk: bool) -> str:
    if at_risk:
        return "red"
    if not healthy:
        return "yellow"
    return "green"


def project_health(db: Session, project: Project) -> dict:
    discussion_ids = _project_discussion_ids(db, project.id)
    base = _intelligence_query(db, discussion_ids)

    open_actions = len(_rows(db, base, item_type=IntelligenceType.ACTION,
                              statuses={IntelligenceStatus.CONFIRMED, IntelligenceStatus.DRAFT}))
    overdue = sum(
        1
        for row in _rows(db, base, item_type=IntelligenceType.ACTION,
                         statuses={IntelligenceStatus.CONFIRMED, IntelligenceStatus.DRAFT})
        if _is_overdue(row.deadline)
    )
    high_risks = len(_rows(db, base, item_type=IntelligenceType.RISK,
                           statuses={IntelligenceStatus.CONFIRMED, IntelligenceStatus.DRAFT}))
    unresolved = len(_rows(db, base, item_type=IntelligenceType.QUESTION,
                           statuses={IntelligenceStatus.CONFIRMED, IntelligenceStatus.DRAFT}))
    dependencies = len(_rows(db, base, item_type=IntelligenceType.DEPENDENCY,
                             statuses={IntelligenceStatus.CONFIRMED, IntelligenceStatus.DRAFT}))
    decisions = len(_rows(db, base, item_type=IntelligenceType.DECISION,
                          statuses={IntelligenceStatus.CONFIRMED, IntelligenceStatus.DRAFT}))

    activity_cutoff = datetime.now().replace(microsecond=0) - timedelta(days=7)
    recent = db.execute(
        select(func.count(Discussion.id)).where(
            Discussion.project_id == project.id,
            Discussion.created_at >= activity_cutoff,
        )
    ).scalar_one()

    return {
        "schedule": _health_band(open_actions == 0, overdue > 0),
        "dependencies": _health_band(dependencies == 0, dependencies > 2),
        "risks": _health_band(high_risks == 0, high_risks >= 2),
        "team_activity": _health_band(recent >= 1, recent == 0),
        "open_actions": open_actions,
        "overdue_actions": overdue,
        "high_risks": high_risks,
        "unresolved_questions": unresolved,
    }


def action_center(db: Session, project: Project) -> list[dict]:
    discussion_ids = _project_discussion_ids(db, project.id)
    if not discussion_ids:
        return []
    rows = _rows(db, _intelligence_query(db, discussion_ids),
                 item_type=IntelligenceType.ACTION,
                 statuses={IntelligenceStatus.CONFIRMED, IntelligenceStatus.DRAFT})
    out = []
    for row in rows:
        out.append({
            "id": row.id,
            "summary": row.summary,
            "owner": row.owner,
            "deadline": row.deadline,
            "status": _action_status(row.deadline),
            "discussion_title": row.discussion_title,
            "confidence": row.confidence,
        })
    out.sort(key=lambda r: r["deadline"])
    return out


def decision_log(db: Session, project: Project) -> list[dict]:
    discussion_ids = _project_discussion_ids(db, project.id)
    if not discussion_ids:
        return []
    rows = _rows(db, _intelligence_query(db, discussion_ids),
                 item_type=IntelligenceType.DECISION,
                 statuses={IntelligenceStatus.CONFIRMED, IntelligenceStatus.DRAFT})
    return [
        {
            "id": row.id,
            "summary": row.summary,
            "reason": row.reason,
            "participants": row.participants,
            "source_discussion": row.discussion_title,
            "confidence": row.confidence,
        }
        for row in rows
    ]


class _Row:
    def __init__(self, item: IntelligenceItem, discussion_title: str):
        self.id = item.id
        self.summary = item.summary
        self.owner = item.owner
        self.deadline = item.deadline
        self.confidence = item.confidence
        self.reason = item.reason
        self.participants = item.participants
        self.discussion_title = discussion_title


def _project_discussion_ids(db: Session, project_id: int) -> list[int]:
    rows = db.execute(
        select(Discussion.id).where(Discussion.project_id == project_id)
    ).scalars().all()
    return list(rows)


def _intelligence_query(db: Session, discussion_ids: list[int]):
    if not discussion_ids:
        return None
    stmt = (
        select(IntelligenceItem)
        .where(IntelligenceItem.discussion_id.in_(discussion_ids))
        .order_by(IntelligenceItem.created_at.desc())
    )
    return stmt


def _rows(db: Session, query, item_type, statuses) -> list[_Row]:
    if query is None:
        return []
    rows = db.execute(query).scalars().all()
    titles = _discussion_titles(db, [r.discussion_id for r in rows])
    return [
        _Row(r, titles.get(r.discussion_id, ""))
        for r in rows
        if r.item_type == item_type and r.status in statuses
    ]


def _discussion_titles(db: Session, ids: list[int]) -> dict[int, str]:
    if not ids:
        return {}
    stmt = select(Discussion.id, Discussion.title).where(Discussion.id.in_(ids))
    return dict(db.execute(stmt).all())


def _is_overdue(deadline: str) -> bool:
    if not deadline:
        return False
    normalized = deadline.strip().lower()
    today = datetime.now().strftime("%a").lower()
    weekdays = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]

    # Relative references
    if normalized in ("today", "eod", "eow", "tomorrow"):
        return False
    if normalized in weekdays:
        return False
    if normalized == today:
        return False

    # Explicit date like "Aug 16", "aug 16", "16 aug", "8/16"
    m = re.match(r"([a-z]{3})\s+(\d{1,2})", normalized)
    if m:
        month = MONTHS.get(m.group(1)[:3])
        if month:
            day = int(m.group(2))
            due = datetime(datetime.now().year, month, day)
            return due < datetime.now()
    m = re.match(r"(\d{1,2})/(\d{1,2})", normalized)
    if m:
        due = datetime(datetime.now().year, int(m.group(1)), int(m.group(2)))
        return due < datetime.now()

    # Unknown format treated as a past/pending reference
    return True


def _action_status(deadline: str) -> str:
    if _is_overdue(deadline):
        return "Overdue"
    if deadline:
        return "Open"
    return "Pending"
