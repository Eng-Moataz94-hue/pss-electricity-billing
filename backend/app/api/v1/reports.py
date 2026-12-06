from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.v1.deps import get_report_service
from app.policies.rbac import AuthContext, require_permission
from app.core.database import get_db
from app.services.report_service import DetailedReports, ReportService
from sqlalchemy.orm import Session

router = APIRouter(prefix="/api/v1/reports", tags=["reports"])


@router.get("/summary")
def summary(
    station_id: UUID | None = None,
    context: AuthContext = Depends(require_permission("reports.view")),
    service: ReportService = Depends(get_report_service),
):
    return service.summary(station_id, context)


@router.get("/details")
def details(
    station_id: UUID | None = None,
    period_id: UUID | None = None,
    context: AuthContext = Depends(require_permission("reports.view")),
    db: Session = Depends(get_db),
):
    return DetailedReports(db).build(station_id, period_id, context)
