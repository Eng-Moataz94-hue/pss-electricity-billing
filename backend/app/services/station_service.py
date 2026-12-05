from sqlalchemy.orm import Session

from app.policies.rbac import AuthContext, scoped_station_ids
from app.repositories.station_repository import StationRepository


class StationService:
    def __init__(self, db: Session):
        self.repo = StationRepository(db)

    def list(self, context: AuthContext, skip: int, limit: int):
        return self.repo.list(scoped_station_ids(context), skip, limit)
