"""Proactive intelligence: move from reporting to prediction.

Detects:
- Deadline monitoring: actions due within 48 hours
- Dependency monitoring: dependencies that remain open
- Risk detection: high-risk items clustered in a project
- Decision conflict detection: new discussion contradicting an earlier decision
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.models import (
    Discussion,
    GithubIssue,
    IntelligenceItem,
    IntelligenceStatus,
    IntelligenceType,
    Project,
)

MONTHS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}
NEGATION = {"not", "no", "never", "won't", "cannot", "can't", "instead", "rather", "against", "revert", "undo"}


def compute_alerts(db: Session, project: Project) -> list[dict]:
    alerts: list[dict] = []
    discussion_ids = [
        r for r in
        db.execute(select(Discussion.id).where(Discussion.project_id == project.id)).scalars()
    ]
    if not discussion_ids:
        return alerts

    items = db.execute(
        select(IntelligenceItem).where(
            IntelligenceItem.discussion_id.in_(discussion_ids),
            IntelligenceItem.status != IntelligenceStatus.REJECTED,
        )
    ).scalars().all()

    now = datetime.now()

    # 1. Deadline monitoring: due within 48 hours
    for item in items:
        if item.item_type == IntelligenceType.ACTION and item.deadline:
            due = _parse_deadline(item.deadline)
            if due:
                hours = (due - now).total_seconds() / 3600
                if 0 <= hours <= 48:
                    alerts.append({
                        "id": f"deadline-{item.id}",
                        "severity": "warning",
                        "kind": "deadline",
                        "title": "Action due within 48 hours",
                        "message": f"{_owner_label(item)} Action due {item.deadline}: {item.summary[:100]}",
                        "discussion_id": item.discussion_id,
                    })
                elif hours < 0:
                    alerts.append({
                        "id": f"overdue-{item.id}",
                        "severity": "critical",
                        "kind": "overdue",
                        "title": "Overdue action",
                        "message": f"Action was due {item.deadline} and has no status update: {item.summary[:100]}",
                        "discussion_id": item.discussion_id,
                    })

    # 2. Dependency monitoring: open dependencies
    open_deps = [i for i in items if i.item_type == IntelligenceType.DEPENDENCY]
    for dep in open_deps:
        alerts.append({
            "id": f"dependency-{dep.id}",
            "severity": "warning",
            "kind": "dependency",
            "title": "Open dependency",
            "message": f"Project depends on: {dep.summary[:120]}",
            "discussion_id": dep.discussion_id,
        })

    # 3. Risk detection: multiple risks on one discussion or high total
    risks = [i for i in items if i.item_type == IntelligenceType.RISK]
    if len(risks) >= 2:
        alerts.append({
            "id": "risk-cluster",
            "severity": "critical",
            "kind": "risk",
            "title": "Multiple risks detected",
            "message": f"{len(risks)} open risks in this project require attention.",
        })
    for risk in risks[:2]:
        alerts.append({
            "id": f"risk-{risk.id}",
            "severity": "warning",
            "kind": "risk",
            "title": "Open risk",
            "message": f"{risk.summary[:120]}",
            "discussion_id": risk.discussion_id,
        })

    # 4. GitHub issues as risks (Phase 4 integration)
    gh_issues = db.execute(
        select(GithubIssue).where(GithubIssue.state == "open").order_by(GithubIssue.created_at.desc())
    ).scalars().all()
    for issue in gh_issues:
        if issue.risk_level == "high" or issue.risk_level == "medium":
            alerts.append({
                "id": f"github-{issue.id}",
                "severity": "critical" if issue.risk_level == "high" else "warning",
                "kind": "github",
                "title": f"GitHub issue {issue.repo}#{issue.number}",
                "message": f"{issue.title[:120]} ({issue.risk_level} risk, {_age_label(issue.created_at)})",
            })

    # 5. Decision conflict detection
    decisions = [i for i in items if i.item_type == IntelligenceType.DECISION]
    discussions = db.execute(
        select(Discussion).where(Discussion.project_id == project.id)
    ).scalars().all()
    for discussion in discussions:
        lowered = discussion.body.lower()
        negations = [w for w in NEGATION if f" {w}" in lowered or lowered.startswith(w)]
        if negations and decisions:
            alerts.append({
                "id": f"conflict-{discussion.id}",
                "severity": "warning",
                "kind": "conflict",
                "title": "Potential decision conflict",
                "message": (
                    f"Discussion \"{discussion.title}\" contradicts an earlier decision "
                    f"(indicators: {', '.join(sorted(negations))}). "
                    f"Review against the decision log before proceeding."
                ),
                "discussion_id": discussion.id,
            })
            break

    return alerts[:12]


def _parse_deadline(deadline: str) -> datetime | None:
    normalized = deadline.strip().lower()
    now = datetime.now()
    if normalized in ("today", "eod", "eow"):
        return now.replace(hour=23, minute=59)
    if normalized == "tomorrow":
        return (now + timedelta(days=1)).replace(hour=23, minute=59)
    weekdays = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
    if normalized in weekdays:
        target = now + timedelta(days=(weekdays.index(normalized) - now.weekday() + 7) % 7 or 7)
        return target.replace(hour=23, minute=59)
    m = re.match(r"([a-z]{3})\s+(\d{1,2})", normalized)
    if m and m.group(1)[:3] in MONTHS:
        return datetime(now.year, MONTHS[m.group(1)[:3]], int(m.group(2)))
    m = re.match(r"(\d{1,2})/(\d{1,2})", normalized)
    if m:
        return datetime(now.year, int(m.group(1)), int(m.group(2)))
    return None


def _owner_label(item: IntelligenceItem) -> str:
    return f"{item.owner}:" if item.owner else ""


def _age_label(created_at: datetime) -> str:
    days = (datetime.now() - created_at).days
    return f"{days} days old"
