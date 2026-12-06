import uuid
from collections.abc import Sequence

from sqlalchemy.orm import Session

from app.exceptions.api import NotFoundError
from app.models.invoice import Invoice
from app.repositories.common import commit_or_conflict


class InvoiceRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, invoice_id: uuid.UUID) -> Invoice | None:
        return self.db.get(Invoice, invoice_id)

    def get_or_404(self, invoice_id: uuid.UUID) -> Invoice:
        invoice = self.get(invoice_id)
        if invoice is None:
            raise NotFoundError()
        return invoice

    def find_by_reading(self, reading_id: uuid.UUID) -> Invoice | None:
        return (
            self.db.query(Invoice)
            .filter(Invoice.reading_id == reading_id)
            .first()
        )

    def list(
        self,
        skip: int,
        limit: int,
        station_id: uuid.UUID | None,
        subscription_id: uuid.UUID | None,
        period_id: uuid.UUID | None,
        scoped_ids: list[uuid.UUID] | None,
    ) -> tuple[Sequence[Invoice], int]:
        query = self.db.query(Invoice)
        if station_id is not None:
            query = query.filter(Invoice.station_id == station_id)
        elif scoped_ids is not None:
            if not scoped_ids:
                return [], 0
            query = query.filter(Invoice.station_id.in_(scoped_ids))
        if subscription_id is not None:
            query = query.filter(Invoice.subscription_id == subscription_id)
        if period_id is not None:
            query = query.filter(Invoice.period_id == period_id)
        total = query.count()
        items = query.order_by(Invoice.issue_date.desc().nullslast()).offset(skip).limit(limit).all()
        return items, total

    def create(self, values: dict) -> Invoice:
        invoice = Invoice(**values)
        self.db.add(invoice)
        commit_or_conflict(self.db)
        self.db.refresh(invoice)
        return invoice

    def update(self, invoice: Invoice, values: dict) -> Invoice:
        for key, value in values.items():
            setattr(invoice, key, value)
        commit_or_conflict(self.db)
        self.db.refresh(invoice)
        return invoice
