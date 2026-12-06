from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.api.v1.deps import (
    get_alert_service, get_complaint_service, get_issue_service,
    get_maintenance_service, get_notification_service,
)
from app.policies.rbac import AuthContext, get_auth_context, require_permission
from app.schemas.ops import (
    AlertCreate, AlertOut, AlertResolve, ComplaintCreate, ComplaintOut, IssueCreate, IssueOut,
    MaintenanceCreate, MaintenanceOut, NotificationOut, StatusChange,
)
from app.services.ops_service import (
    AlertService, ComplaintService, IssueService, MaintenanceService, NotificationService,
)

complaints_router = APIRouter(prefix="/api/v1/complaints", tags=["complaints"])
issues_router = APIRouter(prefix="/api/v1/technical-issues", tags=["technical-issues"])
maintenance_router = APIRouter(prefix="/api/v1/maintenance", tags=["maintenance"])
alerts_router = APIRouter(prefix="/api/v1/alerts", tags=["alerts"])
notifications_router = APIRouter(prefix="/api/v1/notifications", tags=["notifications"])

Page = dict(skip=Query(default=0, ge=0), limit=Query(default=50, ge=1, le=200))


@complaints_router.get("/", response_model=list[ComplaintOut])
def list_complaints(skip: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=200),
                    station_id: UUID | None = None, status: str | None = None,
                    context: AuthContext = Depends(require_permission("complaints.view")),
                    service: ComplaintService = Depends(get_complaint_service)):
    return service.list(skip, limit, station_id, status, context)[0]


@complaints_router.post("/", response_model=ComplaintOut, status_code=201)
def create_complaint(payload: ComplaintCreate,
                     context: AuthContext = Depends(require_permission("complaints.manage")),
                     service: ComplaintService = Depends(get_complaint_service)):
    return service.create(payload, context)


@complaints_router.get("/{complaint_id}", response_model=ComplaintOut)
def get_complaint(complaint_id: UUID,
                  context: AuthContext = Depends(require_permission("complaints.view")),
                  service: ComplaintService = Depends(get_complaint_service)):
    return service.get(complaint_id, context)


@complaints_router.post("/{complaint_id}/status", response_model=ComplaintOut)
def change_complaint_status(complaint_id: UUID, payload: StatusChange,
                            context: AuthContext = Depends(require_permission("complaints.manage")),
                            service: ComplaintService = Depends(get_complaint_service)):
    return service.change_status(complaint_id, payload, context)


@issues_router.get("/", response_model=list[IssueOut])
def list_issues(skip: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=200),
                station_id: UUID | None = None, status: str | None = None,
                context: AuthContext = Depends(require_permission("issues.view")),
                service: IssueService = Depends(get_issue_service)):
    return service.list(skip, limit, station_id, status, context)[0]


@issues_router.post("/", response_model=IssueOut, status_code=201)
def create_issue(payload: IssueCreate,
                 context: AuthContext = Depends(require_permission("issues.manage")),
                 service: IssueService = Depends(get_issue_service)):
    return service.create(payload, context)


@issues_router.get("/{issue_id}", response_model=IssueOut)
def get_issue(issue_id: UUID,
              context: AuthContext = Depends(require_permission("issues.view")),
              service: IssueService = Depends(get_issue_service)):
    return service.get(issue_id, context)


@issues_router.post("/{issue_id}/status", response_model=IssueOut)
def change_issue_status(issue_id: UUID, payload: StatusChange,
                        context: AuthContext = Depends(require_permission("issues.manage")),
                        service: IssueService = Depends(get_issue_service)):
    return service.change_status(issue_id, payload, context)


@maintenance_router.get("/", response_model=list[MaintenanceOut])
def list_maintenance(skip: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=200),
                     station_id: UUID | None = None, meter_id: UUID | None = None,
                     context: AuthContext = Depends(require_permission("maintenance.view")),
                     service: MaintenanceService = Depends(get_maintenance_service)):
    return service.list(skip, limit, station_id, meter_id, context)[0]


@maintenance_router.post("/", response_model=MaintenanceOut, status_code=201)
def create_maintenance(payload: MaintenanceCreate,
                       context: AuthContext = Depends(require_permission("maintenance.manage")),
                       service: MaintenanceService = Depends(get_maintenance_service)):
    return service.create(payload, context)


@alerts_router.get("/", response_model=list[AlertOut])
def list_alerts(skip: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=200),
                station_id: UUID | None = None, is_resolved: bool | None = None,
                context: AuthContext = Depends(require_permission("alerts.view")),
                service: AlertService = Depends(get_alert_service)):
    return service.list(skip, limit, station_id, is_resolved, context)[0]


@alerts_router.post("/", response_model=AlertOut, status_code=201)
def create_alert(payload: AlertCreate,
                 context: AuthContext = Depends(require_permission("alerts.manage")),
                 service: AlertService = Depends(get_alert_service)):
    return service.create(payload, context)


@alerts_router.post("/{alert_id}/resolve", response_model=AlertOut)
def resolve_alert(alert_id: UUID, payload: AlertResolve,
                  context: AuthContext = Depends(require_permission("alerts.manage")),
                  service: AlertService = Depends(get_alert_service)):
    return service.resolve(alert_id, payload, context)


@notifications_router.get("/me", response_model=list[NotificationOut])
def my_notifications(skip: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=200),
                     unread_only: bool = False,
                     context: AuthContext = Depends(get_auth_context),
                     service: NotificationService = Depends(get_notification_service)):
    return service.list_mine(skip, limit, unread_only, context)[0]


@notifications_router.post("/{notification_id}/read", response_model=NotificationOut)
def mark_notification_read(notification_id: UUID,
                           context: AuthContext = Depends(get_auth_context),
                           service: NotificationService = Depends(get_notification_service)):
    return service.mark_read(notification_id, context)
