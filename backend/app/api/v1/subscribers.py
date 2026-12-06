from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.api.v1.deps import get_subscriber_service
from app.policies.rbac import AuthContext, require_permission
from app.schemas.subscriber import SubscriberCreate, SubscriberOut, SubscriberUpdate
from app.services.subscriber_service import SubscriberService

router = APIRouter(prefix="/api/v1/subscribers", tags=["subscribers"])


@router.get("/", response_model=list[SubscriberOut])
def list_subscribers(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    search: str | None = None,
    station_id: UUID | None = None,
    context: AuthContext = Depends(require_permission("subscribers.view")),
    service: SubscriberService = Depends(get_subscriber_service),
):
    items, _ = service.list(skip, limit, search, station_id, context)
    return items


@router.post("/", response_model=SubscriberOut, status_code=201)
def create_subscriber(
    payload: SubscriberCreate,
    context: AuthContext = Depends(require_permission("subscribers.create")),
    service: SubscriberService = Depends(get_subscriber_service),
):
    return service.create(payload, context)


@router.get("/{subscriber_id}", response_model=SubscriberOut)
def get_subscriber(
    subscriber_id: UUID,
    context: AuthContext = Depends(require_permission("subscribers.view")),
    service: SubscriberService = Depends(get_subscriber_service),
):
    return service.get(subscriber_id, context)


@router.patch("/{subscriber_id}", response_model=SubscriberOut)
def update_subscriber(
    subscriber_id: UUID,
    payload: SubscriberUpdate,
    context: AuthContext = Depends(require_permission("subscribers.update")),
    service: SubscriberService = Depends(get_subscriber_service),
):
    return service.update(subscriber_id, payload, context)
