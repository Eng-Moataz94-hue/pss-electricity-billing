from sqlalchemy.orm import Session

from app.schemas.station import StationCreate, StationUpdate


class StationRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, payload: StationCreate) -> int:
        raise NotImplementedError("DB integration pending live Supabase verification")

    def list(self) -> list:
        return []
