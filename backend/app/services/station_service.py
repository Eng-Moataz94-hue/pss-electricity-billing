from sqlalchemy.orm import Session

from app.repositories.station_repository import StationRepository


class StationService:
    def __init__(self, db: Session):
        self.repo = StationRepository(db)

    def create(self, payload) -> int:
        return self.repo.create(payload)

    def list(self) -> list:
        return self.repo.list()
