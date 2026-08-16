from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_user_project_ids
from app.database import get_db
from app.models.models import AuditLog, User

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("/logs", response_model=list[dict])
def list_logs(
    limit: int = Query(default=50, ge=1, le=200),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Audit trail scoped to the caller's tenants (Phase 9)."""
    project_ids = get_user_project_ids(db, user.id)
    stmt = select(AuditLog).where(
        (AuditLog.project_id.is_(None)) | (AuditLog.project_id.in_(project_ids))
    )
    rows = db.execute(stmt.order_by(AuditLog.created_at.desc()).limit(limit)).scalars().all()
    return [
        {
            "id": r.id,
            "user_id": r.user_id,
            "project_id": r.project_id,
            "action": r.action,
            "resource_type": r.resource_type,
            "resource_id": r.resource_id,
            "detail": r.detail,
            "request_id": r.request_id,
            "created_at": r.created_at,
        }
        for r in rows
    ]
