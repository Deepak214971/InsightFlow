"""GitHub integration (Phase 4).

Fetches issues from the configured repository via the GitHub REST API, stores
them normalized, and generates risk intelligence. When no token/repo is
configured, it seeds a deterministic sample so the feature is always runnable.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models.models import GithubIssue

logger = logging.getLogger(__name__)

RISK_KEYWORDS = {
    "high": ["critical", "security", "vulnerability", "production outage", "data loss", "p0", "p1"],
    "medium": ["timeout", "intermittent", "flaky", "degraded", "slowness", "certification", "blocker"],
}
OWNER_HINTS = {
    "backend": "Backend Team",
    "api": "Backend Team",
    "frontend": "Frontend Team",
    "ui": "Frontend Team",
    "test": "QA Team",
    "cert": "QA Team",
    "firmware": "Hardware Team",
    "device": "Hardware Team",
}

SAMPLE_ISSUES = [
    {
        "repo": "demo/device-platform",
        "number": 182,
        "title": "API timeout occasionally occurs during device certification",
        "body": "P1: API timeout during certification. Intermittent slowness observed.",
        "state": "open",
        "html_url": "https://github.com/demo/device-platform/issues/182",
        "created_days_ago": 14,
    },
    {
        "repo": "demo/device-platform",
        "number": 421,
        "title": "PR: retry logic for device certification API",
        "body": "Backend retry logic for intermittent timeouts.",
        "state": "open",
        "html_url": "https://github.com/demo/device-platform/pull/421",
        "created_days_ago": 5,
    },
]


def sync_github_issues(db: Session, project_id: int | None = None) -> int:
    """Refresh GithubIssue rows. Returns number of rows written."""
    repo = (settings.github_repo or "").strip()
    token = (settings.github_token or "").strip()

    if not repo or not token:
        return _seed_samples(db, project_id=project_id)

    import httpx

    url = f"https://api.github.com/repos/{repo}/issues"
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    try:
        resp = httpx.get(url, headers=headers, params={"state": "open", "per_page": 50}, timeout=30)
        resp.raise_for_status()
        raw = resp.json()
    except Exception as exc:
        logger.warning("GitHub sync failed (%s); keeping existing rows", exc)
        return 0

    existing = {i.number: i for i in db.execute(select(GithubIssue)).scalars()}
    count = 0
    for item in raw:
        if item.get("pull_request"):
            continue
        number = int(item["number"])
        body = item.get("body") or ""
        issue = existing.get(number)
        if issue is None:
            issue = GithubIssue(repo=repo, number=number)
            db.add(issue)
        issue.title = item.get("title") or ""
        issue.body = body
        issue.state = item.get("state") or "open"
        issue.html_url = item.get("html_url") or ""
        issue.created_at = _parse_github_date(item.get("created_at")) or datetime.now(timezone.utc)
        issue.updated_at = _parse_github_date(item.get("updated_at")) or datetime.now(timezone.utc)
        issue.risk_level, issue.suggested_owner = _assess(body, item.get("title") or "")
        issue.project_id = project_id or issue.project_id
        count += 1
    db.commit()
    return count


def _seed_samples(db: Session, project_id: int | None = None) -> int:
    existing = {i.number: i for i in db.execute(select(GithubIssue)).scalars()}
    count = 0
    for sample in SAMPLE_ISSUES:
        issue = existing.get(sample["number"])
        if issue is None:
            issue = GithubIssue(repo=sample["repo"], number=sample["number"])
            db.add(issue)
        issue.title = sample["title"]
        issue.body = sample["body"]
        issue.state = sample["state"]
        issue.html_url = sample["html_url"]
        issue.created_at = datetime.now(timezone.utc) - timedelta(days=sample["created_days_ago"])
        issue.risk_level, issue.suggested_owner = _assess(sample["body"], sample["title"])
        if project_id is not None:
            issue.project_id = project_id
        count += 1
    db.commit()
    return count


def _assess(body: str, title: str) -> tuple[str, str]:
    text = f"{title} {body}".lower()
    if any(k in text for k in RISK_KEYWORDS["high"]):
        risk = "high"
    elif any(k in text for k in RISK_KEYWORDS["medium"]):
        risk = "medium"
    else:
        risk = "low"
    owner = "Unassigned"
    for key, team in OWNER_HINTS.items():
        if key in text:
            owner = team
            break
    return risk, owner


def _parse_github_date(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt
    except ValueError:
        return None
