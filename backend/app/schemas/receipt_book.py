from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class ReceiptBookCreate(BaseModel):
    station_id: UUID
    user_id: UUID
    series_code: str = Field(min_length=1, max_length=20)
    from_no: int = Field(ge=0)
    to_no: int = Field(ge=1)


class ReceiptBookOut(BaseModel):
    model_config = {"from_attributes": True}

    book_id: UUID
    station_id: UUID
    user_id: UUID
    series_code: str
    from_no: int
    to_no: int
    last_used_no: int
    status: str
    issued_by_user_id: UUID
    issued_at: datetime | None
