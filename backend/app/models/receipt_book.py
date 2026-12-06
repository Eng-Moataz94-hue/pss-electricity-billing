import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import Base


class ReceiptBook(Base):
    __tablename__ = "receipt_books"

    book_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    station_id = Column(UUID(as_uuid=True), ForeignKey("stations.station_id"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False)
    series_code = Column(String, nullable=False)
    from_no = Column(Integer, nullable=False)
    to_no = Column(Integer, nullable=False)
    last_used_no = Column(Integer, nullable=False)
    status = Column(String, nullable=False, default="active")
    issued_by_user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False)
    issued_at = Column(DateTime(timezone=True), default=lambda: datetime.now(tz=timezone.utc))
