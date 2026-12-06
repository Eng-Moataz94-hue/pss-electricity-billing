"""Meter reading message model shared by the pipeline steps."""
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal


@dataclass
class RawReading:
    device_key: str
    energy_kwh: Decimal
    recorded_at: datetime | None
    voltage: Decimal | None = None
    current: Decimal | None = None
    power_factor: Decimal | None = None
    rssi: int | None = None
    prestate_word: str | None = None
    extra: dict = field(default_factory=dict)


class ParseError(Exception):
    """The payload cannot be turned into a reading at all."""
