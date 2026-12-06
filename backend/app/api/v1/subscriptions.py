from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.api.v1.deps import get_subscription_service
from app.policies.rbac import AuthContext, require_permission
from app.schemas.subscription import SubscriptionCreate, SubscriptionOut, SubscriptionUpdate
from app.services.subscription_service import SubscriptionService

router = APIRouter(prefix="/api/v1/subscriptions", tags=["subscriptions"])


@router.get("/", response_model=list[SubscriptionOut])
def list_subscriptions(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    search: str | None = None,
    station_id: UUID | None = None,
    subscriber_id: UUID | None = None,
    context: AuthContext = Depends(require_permission("subscribers.view")),
    service: SubscriptionService = Depends(get_subscription_service),
):
    items, _ = service.list(skip, limit, search, station_id, subscriber_id, context)
    return items


@router.post("/", response_model=SubscriptionOut, status_code=201)
def create_subscription(
    payload: SubscriptionCreate,
    context: AuthContext = Depends(require_permission("subscribers.create")),
    service: SubscriptionService = Depends(get_subscription_service),
):
    return service.create(payload, context)


@router.get("/{subscription_id}", response_model=SubscriptionOut)
def get_subscription(
    subscription_id: UUID,
    context: AuthContext = Depends(require_permission("subscribers.view")),
    service: SubscriptionService = Depends(get_subscription_service),
):
    return service.get(subscription_id, context)


@router.patch("/{subscription_id}", response_model=SubscriptionOut)
def update_subscription(
    subscription_id: UUID,
    payload: SubscriptionUpdate,
    context: AuthContext = Depends(require_permission("subscribers.update")),
    service: SubscriptionService = Depends(get_subscription_service),
):
    return service.update(subscription_id, payload, context)
