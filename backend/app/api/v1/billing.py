from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.api.v1.deps import get_billing_period_service, get_invoice_service, get_meter_account_service, get_payment_service, get_reading_service
from app.schemas.payment import CashPaymentCreate, InvoiceBalance, PaymentOut
from app.services.payment_service import PaymentService
from app.policies.rbac import AuthContext, require_permission
from app.schemas.billing_period import BillingPeriodCreate, BillingPeriodOut, BillingPeriodUpdate
from app.schemas.invoice import InvoiceBatchIssue, InvoiceBatchResult, InvoiceIssue, InvoiceOut, InvoiceVoid
from app.schemas.reading import ManualReadingCreate, MeterAccountOut, ReadingOut
from app.services.billing_period_service import BillingPeriodService
from app.services.invoice_service import InvoiceService
from app.services.meter_account_service import MeterAccountService
from app.services.reading_service import ReadingService

periods_router = APIRouter(prefix="/api/v1/billing-periods", tags=["billing-periods"])
readings_router = APIRouter(prefix="/api/v1/readings", tags=["readings"])
invoices_router = APIRouter(prefix="/api/v1/invoices", tags=["invoices"])


@periods_router.get("/", response_model=list[BillingPeriodOut])
def list_periods(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    station_id: UUID | None = None,
    context: AuthContext = Depends(require_permission("billing.view")),
    service: BillingPeriodService = Depends(get_billing_period_service),
):
    items, _ = service.list(skip, limit, station_id, context)
    return items


@periods_router.post("/", response_model=BillingPeriodOut, status_code=201)
def create_period(
    payload: BillingPeriodCreate,
    context: AuthContext = Depends(require_permission("billing.manage")),
    service: BillingPeriodService = Depends(get_billing_period_service),
):
    return service.create(payload, context)


@periods_router.get("/{period_id}", response_model=BillingPeriodOut)
def get_period(
    period_id: UUID,
    context: AuthContext = Depends(require_permission("billing.view")),
    service: BillingPeriodService = Depends(get_billing_period_service),
):
    return service.get(period_id, context)


@periods_router.patch("/{period_id}", response_model=BillingPeriodOut)
def update_period(
    period_id: UUID,
    payload: BillingPeriodUpdate,
    context: AuthContext = Depends(require_permission("billing.manage")),
    service: BillingPeriodService = Depends(get_billing_period_service),
):
    return service.update(period_id, payload, context)


@readings_router.get("/", response_model=list[ReadingOut])
def list_readings(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    meter_id: UUID | None = None,
    station_id: UUID | None = None,
    context: AuthContext = Depends(require_permission("readings.view")),
    service: ReadingService = Depends(get_reading_service),
):
    items, _ = service.list(skip, limit, meter_id, station_id, context)
    return items


@readings_router.post("/manual", response_model=ReadingOut, status_code=201)
def manual_reading(
    payload: ManualReadingCreate,
    context: AuthContext = Depends(require_permission("readings.manual_entry")),
    service: ReadingService = Depends(get_reading_service),
):
    return service.manual_entry(payload, context)


@readings_router.get("/{reading_id}", response_model=ReadingOut)
def get_reading(
    reading_id: UUID,
    context: AuthContext = Depends(require_permission("readings.view")),
    service: ReadingService = Depends(get_reading_service),
):
    return service.get(reading_id, context)


@invoices_router.get("/", response_model=list[InvoiceOut])
def list_invoices(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    station_id: UUID | None = None,
    subscription_id: UUID | None = None,
    period_id: UUID | None = None,
    context: AuthContext = Depends(require_permission("invoices.view")),
    service: InvoiceService = Depends(get_invoice_service),
):
    items, _ = service.list(skip, limit, station_id, subscription_id, period_id, context)
    return items


@invoices_router.get("/meter-accounts", response_model=list[MeterAccountOut])
def meter_accounts(
    station_id: UUID | None = None,
    account_number: str | None = None,
    only_unbilled: bool = False,
    context: AuthContext = Depends(require_permission("invoices.view")),
    service: MeterAccountService = Depends(get_meter_account_service),
):
    """G4: تبويب «حسابات العدادات» — استهلاك غير مفوتر + تقدير + متأخرات/مسدد/مطلوب.

    قراءة فقط: لا يصدر فواتير ولا يكتب شيئًا. الإصدار عبر /invoices/issue الموجود.
    """
    return service.build(station_id, context, account_number, only_unbilled)


@invoices_router.post("/issue", response_model=InvoiceOut, status_code=201)
def issue_invoice(
    payload: InvoiceIssue,
    context: AuthContext = Depends(require_permission("invoices.issue")),
    service: InvoiceService = Depends(get_invoice_service),
):
    return service.issue(payload, context)


@invoices_router.post("/issue-batch", response_model=InvoiceBatchResult, status_code=201)
def issue_invoices_batch(
    payload: InvoiceBatchIssue,
    context: AuthContext = Depends(require_permission("invoices.issue")),
    service: InvoiceService = Depends(get_invoice_service),
):
    """إصدار جماعي لفترة واحدة (M3): {issued_count, skipped, errors}."""
    return service.issue_batch(payload, context)


@invoices_router.get("/{invoice_id}", response_model=InvoiceOut)
def get_invoice(
    invoice_id: UUID,
    context: AuthContext = Depends(require_permission("invoices.view")),
    service: InvoiceService = Depends(get_invoice_service),
):
    return service.get(invoice_id, context)


@invoices_router.post("/{invoice_id}/void", response_model=InvoiceOut)
def void_invoice(
    invoice_id: UUID,
    payload: InvoiceVoid,
    context: AuthContext = Depends(require_permission("invoices.void")),
    service: InvoiceService = Depends(get_invoice_service),
):
    return service.void(invoice_id, payload, context)


payments_router = APIRouter(prefix="/api/v1/payments", tags=["payments"])


@payments_router.get("/", response_model=list[PaymentOut])
def list_payments(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    station_id: UUID | None = None,
    context: AuthContext = Depends(require_permission("payments.view")),
    service: PaymentService = Depends(get_payment_service),
):
    items, _ = service.list(skip, limit, station_id, context)
    return items


@payments_router.post("/cash", response_model=PaymentOut, status_code=201)
def record_cash_payment(
    payload: CashPaymentCreate,
    context: AuthContext = Depends(require_permission("payments.record")),
    service: PaymentService = Depends(get_payment_service),
):
    return service.record_cash(payload, context)


@payments_router.get("/invoice/{invoice_id}/balance", response_model=InvoiceBalance)
def invoice_balance(
    invoice_id: UUID,
    context: AuthContext = Depends(require_permission("payments.view")),
    service: PaymentService = Depends(get_payment_service),
):
    return service.balance(invoice_id, context)
