from pydantic import BaseModel


class StationCreate(BaseModel):
    code: str
    name: str
    area_id: int


class StationUpdate(BaseModel):
    code: str | None = None
    name: str | None = None
    area_id: int | None = None
