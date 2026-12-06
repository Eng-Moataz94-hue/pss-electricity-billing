from datetime import datetime, timezone

from app.exceptions.api import ConflictError
from app.policies.rbac import AuthContext, ensure_station_access, scoped_station_ids
from app.repositories.receipt_book_repository import ReceiptBookRepository
from app.schemas.receipt_book import ReceiptBookCreate, ReceiptBookOut


class ReceiptBookService:
    def __init__(self, db):
        self.repo = ReceiptBookRepository(db)

    def list(self, skip, limit, station_id, context: AuthContext):
        if station_id is not None:
            ensure_station_access(context, station_id)
        items, total = self.repo.list(skip, limit, station_id, scoped_station_ids(context))
        return [ReceiptBookOut.model_validate(b) for b in items], total

    def create(self, payload: ReceiptBookCreate, context: AuthContext) -> ReceiptBookOut:
        ensure_station_access(context, payload.station_id)
        if payload.to_no <= payload.from_no:
            raise ConflictError()
        book = self.repo.create({
            "station_id": payload.station_id,
            "user_id": payload.user_id,
            "series_code": payload.series_code,
            "from_no": payload.from_no,
            "to_no": payload.to_no,
            "last_used_no": payload.from_no - 1,
            "status": "active",
            "issued_by_user_id": context.user.user_id,
            "issued_at": datetime.now(tz=timezone.utc),
        })
        return ReceiptBookOut.model_validate(book)
