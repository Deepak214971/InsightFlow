"""Audit logging for production readiness."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.middleware import request_id_var
from app.models.models import AuditLog


def log_action(
    db: Session,
    user_id: int | None,
    action: str,
    resource_type: str = "",
    resource_id: str = "",
    detail: str = "",
    request_id: str = "",
    project_id: int | None = None,
) -> None:
    try:
        db.add(
            AuditLog(
                user_id=user_id,
                project_id=project_id,
                action=action,
                resource_type=resource_type,
                resource_id=resource_id,
                detail=detail,
                request_id=request_id or request_id_var.get(),
            )
        )
        db.commit()
    except Exception:
        db.rollback()
