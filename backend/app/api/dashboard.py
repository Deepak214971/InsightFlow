from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_project_for_user
from app.database import get_db
from app.models.models import Project
from app.schemas.schemas import DashboardOut
from app.services.dashboard import action_center, decision_log, project_health

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/projects/{project_id}", response_model=DashboardOut)
def get_dashboard(
    project_id: int,
    project: Project = Depends(get_project_for_user),
    db: Session = Depends(get_db),
):
    health = project_health(db, project)
    return DashboardOut(
        health=health,
        action_center=action_center(db, project),
        decision_log=decision_log(db, project),
    )
