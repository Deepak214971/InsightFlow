from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_project_for_user
from app.database import get_db
from app.models.models import Project
from app.schemas.schemas import Alert, AlertsOut
from app.services.alerts import compute_alerts

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("/projects/{project_id}", response_model=AlertsOut)
def get_alerts(
    project_id: int,
    project: Project = Depends(get_project_for_user),
    db: Session = Depends(get_db),
):
    return AlertsOut(alerts=[Alert(**a) for a in compute_alerts(db, project)])
