from fastapi import APIRouter

router = APIRouter(prefix="/api/v1/stations", tags=["stations"])


@router.get("/")
def list_stations():
    return []
