import uuid
from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.payment import Payment, PaymentAllocation
from app.repositories.common import commit_or_conflict


class PaymentRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, payment_id: uuid.UUID) -> Payment | None:
        return self.db.get(Payment, payment_id)

    def last_hash_for_station(self, station_id: uuid.UUID) -> str | None:
        row = (
            self.db.query(Payment.tamper_chain_hash)
            .filter(Payment.station_id == station_id)
            .order_by(Payment.paid_at.desc().nullslast())
            .first()
        )
        return row[0] if row else None

    def paid_total_for_invoice(self, invoice_id: uuid.UUID) -> Decimal:
        total = (
            self.db.query(func.coalesce(func.sum(PaymentAllocation.allocated_amount), 0))
            .filter(PaymentAllocation.invoice_id == invoice_id)
            .scalar()
        )
        return Decimal(total)

    def list(self, skip: int, limit: int, station_id, scoped_ids):
        query = self.db.query(Payment)
        if station_id is not None:
            query = query.filter(Payment.station_id == station_id)
        elif scoped_ids is not None:
            if not scoped_ids:
                return [], 0
            query = query.filter(Payment.station_id.in_(scoped_ids))
        total = query.count()
        return query.order_by(Payment.paid_at.desc().nullslast()).offset(skip).limit(limit).all(), total

    def list_for_invoice_ids(self, invoice_ids) -> list:
        """دفعات مخصّصة لفواتير محددة (R4: خدمة المشترك — عبر تخصيصات الدفع)."""
        if not invoice_ids:
            return []
        return (
            self.db.query(Payment)
            .join(PaymentAllocation, PaymentAllocation.payment_id == Payment.payment_id)
            .filter(PaymentAllocation.invoice_id.in_(list(invoice_ids)))
            .order_by(Payment.paid_at.desc().nullslast())
            .all()
        )

    def commit(self) -> None:
        commit_or_conflict(self.db)

    def refresh(self, obj) -> None:
        self.db.refresh(obj)

    def create_with_allocation(self, values: dict, invoice_id: uuid.UUID, allocated: Decimal) -> Payment:
        payment = Payment(**values)
        self.db.add(payment)
        self.db.flush()
        self.db.add(PaymentAllocation(
            payment_id=payment.payment_id, invoice_id=invoice_id,
            allocated_amount=allocated, allocation_order=1,
        ))
        # P1-4: بلا commit هنا؛ الالتزام الواحد يتم في الخدمة مع تحديث حالة الفاتورة.
        self.db.flush()
        self.db.refresh(payment)
        return payment

    def allocation_for_payment(self, payment_id: uuid.UUID):
        return (
            self.db.query(PaymentAllocation)
            .filter(PaymentAllocation.payment_id == payment_id)
            .order_by(PaymentAllocation.allocation_order)
            .first()
        )
