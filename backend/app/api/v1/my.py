"""خدمة المشترك الذاتية (R4): بيانات حسابه فقط — قراءة + إنشاء شكوى.

الحلقة الحاسمة: المشترك يُستخرج من subscribers.user_id المطابق للمستخدم
المصادق عليه — لا يُقبل subscriber_id من العميل أبدًا. كل المسارات خلف
صلاحية subscriber.self (دور subscriber فقط عبر بذرة phase9).
"""
import secrets
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.v1.deps import get_db
from app.exceptions.api import NotFoundError
from app.models.ops import Complaint
from app.policies.rbac import AuthContext, require_permission
from app.repositories.invoice_repository import InvoiceRepository
from app.repositories.meter_repository import MeterRepository
from app.repositories.ops_repository import OpsRepository
from app.repositories.payment_repository import PaymentRepository
from app.repositories.reading_repository import ReadingRepository
from app.repositories.subscriber_repository import SubscriberRepository
from app.repositories.subscription_repository import SubscriptionRepository
from app.schemas.invoice import InvoiceOut
from app.schemas.meter import MeterOut
from app.schemas.ops import ComplaintOut
from app.schemas.payment import PaymentOut
from app.schemas.reading import ReadingOut
from app.schemas.subscription import SubscriptionOut
from app.services.invoice_service import InvoiceService
from app.services.payment_service import PaymentService

router = APIRouter(prefix="/api/v1/my", tags=["my"])

GATE = Depends(require_permission("subscriber.self"))


class MyComplaintCreate(BaseModel):
    complaint_type: str = Field(min_length=1)
    description: str = Field(min_length=1)
    applicant_mobile: str | None = None
    photo_url: str | None = None
    gps_lat: float | None = None
    gps_lng: float | None = None


def _resolve_subscriber(db: Session, context: AuthContext):
    subscriber = SubscriberRepository(db).find_by_user_id(context.user.user_id)
    if subscriber is None:
        raise NotFoundError()  # لا حساب مشترك مرتبط — لا بيانات تُعرض
    return subscriber


def _my_subscription(db: Session, subscriber):
    items, _ = SubscriptionRepository(db).list(
        0, 10, None, None, subscriber.subscriber_id, None)
    return items[0] if items else None


def _my_meter(db: Session, subscription):
    if subscription is None:
        return None
    items, _ = MeterRepository(db).list(
        0, 10, None, None, None, subscription.subscription_id, None)
    return items[0] if items else None


@router.get("/subscription", response_model=SubscriptionOut)
def my_subscription(db: Session = Depends(get_db), context: AuthContext = GATE):
    subscriber = _resolve_subscriber(db, context)
    subscription = _my_subscription(db, subscriber)
    if subscription is None:
        raise NotFoundError()
    return subscription


@router.get("/meter")
def my_meter(db: Session = Depends(get_db), context: AuthContext = GATE):
    """العداد + آخر قراءة + حالة الربط بالاشتراك."""
    subscriber = _resolve_subscriber(db, context)
    subscription = _my_subscription(db, subscriber)
    meter = _my_meter(db, subscription)
    if meter is None:
        return {"meter": None, "linked": False, "last_reading": None}
    last = ReadingRepository(db).last_for_meter(meter.meter_id)
    return {
        "meter": MeterOut.model_validate(meter),
        "linked": meter.subscription_id is not None,
        "last_reading": ReadingOut.model_validate(last) if last is not None else None,
    }


@router.get("/readings", response_model=list[ReadingOut])
def my_readings(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    context: AuthContext = GATE,
):
    subscriber = _resolve_subscriber(db, context)
    meter = _my_meter(db, _my_subscription(db, subscriber))
    if meter is None:
        return []
    items, _ = ReadingRepository(db).list(skip, limit, meter.meter_id, None, None)
    return items


def _my_invoices(db: Session, context: AuthContext) -> list:
    subscriber = _resolve_subscriber(db, context)
    subscription = _my_subscription(db, subscriber)
    if subscription is None:
        return []
    items, _ = InvoiceRepository(db).list(
        0, 200, None, subscription.subscription_id, None, None)
    service = InvoiceService(db)
    return [service._out(row) for row in items]  # اشتقاق المتأخر كما في القوائم (M4)


@router.get("/invoices", response_model=list[InvoiceOut])
def my_invoices(db: Session = Depends(get_db), context: AuthContext = GATE):
    return _my_invoices(db, context)


@router.get("/payments", response_model=list[PaymentOut])
def my_payments(db: Session = Depends(get_db), context: AuthContext = GATE):
    invoice_ids = [inv.invoice_id for inv in _my_invoices(db, context)]
    rows = PaymentRepository(db).list_for_invoice_ids(invoice_ids)
    service = PaymentService(db)
    return [service._out(row) for row in rows]


@router.get("/complaints", response_model=list[ComplaintOut])
def my_complaints(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    context: AuthContext = GATE,
):
    subscriber = _resolve_subscriber(db, context)
    items, _ = OpsRepository(db, Complaint, "complaint_id", "created_at").list(
        skip, limit, None, None, {"subscriber_id": subscriber.subscriber_id})
    return items


@router.post("/complaints", response_model=ComplaintOut, status_code=201)
def create_my_complaint(
    payload: MyComplaintCreate,
    db: Session = Depends(get_db),
    context: AuthContext = GATE,
):
    """شكوى جديدة باسم المشترك — subscriber_id ومحطةه تُشتق من الحساب لا من الطلب."""
    subscriber = _resolve_subscriber(db, context)
    subscription = _my_subscription(db, subscriber)
    values = payload.model_dump()
    values.update(
        station_id=subscriber.station_id,
        subscriber_id=subscriber.subscriber_id,
        subscription_id=subscription.subscription_id if subscription else None,
        applicant_name=subscriber.full_name,
        applicant_mobile=payload.applicant_mobile or subscriber.primary_mobile,
        ticket_number=f"CMP-{datetime.now(tz=timezone.utc):%Y%m%d}-{secrets.token_hex(3).upper()}",
        status="open",
    )
    row = OpsRepository(db, Complaint, "complaint_id", "created_at").create(values)
    return ComplaintOut.model_validate(row)
