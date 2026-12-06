import uuid

from sqlalchemy.orm import Session

from app.models.receipt_book import ReceiptBook
from app.repositories.common import commit_or_conflict


class ReceiptBookRepository:
    def __init__(self, db: Session):
        self.db = db

    def list(self, skip: int, limit: int, station_id, scoped_ids):
        query = self.db.query(ReceiptBook)
        if station_id is not None:
            query = query.filter(ReceiptBook.station_id == station_id)
        elif scoped_ids is not None:
            if not scoped_ids:
                return [], 0
            query = query.filter(ReceiptBook.station_id.in_(scoped_ids))
        total = query.count()
        return (query.order_by(ReceiptBook.issued_at.desc().nullslast())
                .offset(skip).limit(limit).all(), total)

    def create(self, values: dict) -> ReceiptBook:
        book = ReceiptBook(**values)
        self.db.add(book)
        commit_or_conflict(self.db)
        self.db.refresh(book)
        return book

    def get_active_locked(self, station_id: uuid.UUID, user_id: uuid.UUID) -> ReceiptBook | None:
        """دفتر فعّال للمحصل مع قفل صف (FOR UPDATE) لترقيم ذري ضمن معاملة الدفع."""
        return (self.db.query(ReceiptBook)
                .filter(ReceiptBook.station_id == station_id,
                        ReceiptBook.user_id == user_id,
                        ReceiptBook.status == "active")
                .order_by(ReceiptBook.issued_at.desc().nullslast())
                .with_for_update()
                .first())

    def flush(self) -> None:
        self.db.flush()
