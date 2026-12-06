import secrets
from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy.orm import Session

from app.exceptions.api import ConflictError
from app.policies.rbac import AuthContext, ensure_station_access, scoped_station_ids
from app.repositories.invoice_repository import InvoiceRepository
from app.repositories.payment_repository import PaymentRepository
from app.repositories.receipt_book_repository import ReceiptBookRepository
from app.schemas.payment import CashPaymentCreate, InvoiceBalance, PaymentOut
from app.services.payment_provider import CashProvider, chain_hash


class PaymentService:
    def __init__(self, db: Session):
        self.repo = PaymentRepository(db)
        self.invoices = InvoiceRepository(db)
        self.books = ReceiptBookRepository(db)
        self.provider = CashProvider()

    def _out(self, payment) -> PaymentOut:
        out = PaymentOut.model_validate(payment)
        alloc = self.repo.allocation_for_payment(payment.payment_id)
        if alloc is not None:
            out.invoice_id = alloc.invoice_id
            out.allocated_amount = Decimal(alloc.allocated_amount)
        return out

    def list(self, skip, limit, station_id, context: AuthContext):
        if station_id is not None:
            ensure_station_access(context, station_id)
        items, total = self.repo.list(skip, limit, station_id, scoped_station_ids(context))
        return [self._out(i) for i in items], total

    def balance(self, invoice_id: UUID, context: AuthContext) -> InvoiceBalance:
        invoice = self.invoices.get_or_404(invoice_id)
        ensure_station_access(context, invoice.station_id)
        paid = self.repo.paid_total_for_invoice(invoice.invoice_id)
        total = Decimal(invoice.total_amount)
        return InvoiceBalance(
            invoice_id=invoice.invoice_id, total_amount=total, paid_amount=paid,
            remaining=max(total - paid, Decimal("0")), status=invoice.status,
        )

    def record_cash(self, payload: CashPaymentCreate, context: AuthContext) -> PaymentOut:
        invoice = self.invoices.get_or_404(payload.invoice_id)
        ensure_station_access(context, invoice.station_id)
        if invoice.status not in ("issued", "partially_paid", "overdue"):
            raise ConflictError()

        total = Decimal(invoice.total_amount)
        remaining = total - self.repo.paid_total_for_invoice(invoice.invoice_id)
        if remaining <= 0:
            raise ConflictError()
        allocated = min(payload.amount_paid, remaining)
        overpay = payload.amount_paid - allocated

        paid_at = datetime.now(tz=timezone.utc)
        receipt = payload.receipt_number
        if receipt is None:
            # G7b-3: رقم إيصال متسلسل من دفتر المحصل الفعّال (قفل صف داخل المعاملة).
            book = self.books.get_active_locked(invoice.station_id, context.user.user_id)
            if book is not None:
                next_no = book.last_used_no + 1
                if next_no > book.to_no:
                    raise ConflictError()
                book.last_used_no = next_no
                receipt = f"{book.series_code}-{next_no}"
            else:
                receipt = f"RC-{paid_at:%Y%m%d}-{secrets.token_hex(3).upper()}"
        digest = chain_hash(
            self.repo.last_hash_for_station(invoice.station_id), receipt,
            invoice.invoice_id, payload.amount_paid, paid_at.isoformat(),
        )
        values = {
            "station_id": invoice.station_id,
            "receipt_number": receipt,
            "recorded_by_user_id": context.user.user_id,
            "amount_paid": payload.amount_paid,
            "overpayment_credit": overpay if overpay > 0 else None,
            "sender_name": payload.sender_name,
            "tamper_chain_hash": digest,
            "paid_at": paid_at,
            **self.provider.build_record(payload.amount_paid),
        }
        payment = self.repo.create_with_allocation(values, invoice.invoice_id, allocated)
        new_status = "paid" if allocated >= remaining else "partially_paid"
        # P1-4: الدفع + التخصيص + حالة الفاتورة في معاملة واحدة (commit واحد).
        invoice.status = new_status
        self.repo.commit()
        self.repo.refresh(invoice)
        return self._out(payment)
