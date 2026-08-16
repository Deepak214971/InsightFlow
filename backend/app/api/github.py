from fastapi import APIRouter, Depends
from datetime import datetime
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_user_project_ids
from app.database import get_db
from app.models.models import GithubIssue, User
from app.schemas.schemas import GithubIssueOut
from app.services.github_integration import sync_github_issues

router = APIRouter(prefix="/github", tags=["github"])


@router.get("/issues", response_model=list[GithubIssueOut])
def list_issues(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Linked GitHub issues, refreshed from the connector and normalized.

    Tenant isolation (Phase 9): only issues linked to the caller's projects.
    """
    project_ids = get_user_project_ids(db, user.id)
    first_project = project_ids[0] if project_ids else None
    sync_github_issues(db, project_id=first_project)

    stmt = select(GithubIssue).order_by(
        GithubIssue.risk_level.desc(), GithubIssue.created_at.desc()
    )
    if project_ids:
        stmt = stmt.where(GithubIssue.project_id.in_(project_ids))
    rows = db.execute(stmt).scalars().all()
    return [
        GithubIssueOut(
            id=r.id,
            number=f"#{r.number}",
            title=r.title,
            risk_level=r.risk_level,
            age_days=max(0, (datetime.now() - r.created_at.replace(tzinfo=None)).days),
            suggested_owner=r.suggested_owner,
            discussion_id=r.discussion_id,
            url=r.html_url or None,
            state=r.state,
            repo=r.repo,
        )
        for r in rows
    ]
