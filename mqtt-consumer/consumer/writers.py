"""Storage step: write accepted readings to the live-shaped tables.

Uses parameterized SQL only. The DBWriter expects a SQLAlchemy session/connection
and commits one transaction per reading (insert + meter touch). Tests inject a
fake writer instead of a database.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import text

from consumer.validators import MeterInfo


class PeriodNotFound(Exception):
    """No billing period covers the reading time; the reading cannot be stored yet."""


@dataclass
class ReadingRecord:
    station_id: object
    meter_id: object
    period_id: object
    previous_reading_kwh: Decimal | None
    current_reading_kwh: Decimal
    ct_ratio_applied: Decimal
    consumed_kwh: Decimal
    reading_source: str
    is_exceptional: bool
    exception_reason: str | None
    voltage_ua: Decimal | None
    current_ia: Decimal | None
    power_factor: Decimal | None
    prestate_word: str | None
    recorded_at: datetime
    batch_code: str | None = None
    serial: str | None = None


class DBWriter:
    def __init__(self, db):
        self.db = db

    def find_meter(self, device_key: str) -> MeterInfo | None:
        row = self.db.execute(
            text(
                "SELECT meter_id, station_id, ct_ratio, COALESCE(is_feeder_meter, FALSE) AS is_feeder_meter, "
                "COALESCE(initial_reading_kwh, 0) AS initial_reading_kwh "
                "FROM meters WHERE meter_serial = :key OR iot_device_name = :key"
            ),
            {"key": device_key},
        ).mappings().first()
        if row is None:
            return None
        return MeterInfo(
            meter_id=row["meter_id"],
            station_id=row["station_id"],
            ct_ratio=Decimal(str(row["ct_ratio"])),
            is_feeder_meter=bool(row["is_feeder_meter"]),
            initial_reading_kwh=Decimal(str(row["initial_reading_kwh"])),
        )

    def last_reading(self, meter_id) -> tuple[Decimal, datetime] | None:
        row = self.db.execute(
            text(
                "SELECT current_reading_kwh, recorded_at FROM meter_readings "
                "WHERE meter_id = :meter_id ORDER BY recorded_at DESC LIMIT 1"
            ),
            {"meter_id": meter_id},
        ).first()
        if row is None:
            return None
        return Decimal(str(row[0])), row[1]

    def current_period_id(self, station_id, at: datetime):
        # Period status vocabulary is unconfirmed; match by date range and
        # exclude an explicitly closed period (see 04_OPEN_ISSUES.md).
        row = self.db.execute(
            text(
                "SELECT period_id FROM billing_periods "
                "WHERE station_id = :station_id AND start_date <= :day AND end_date >= :day "
                "AND (status IS NULL OR status <> 'closed') "
                "ORDER BY start_date DESC LIMIT 1"
            ),
            {"station_id": station_id, "day": at.date()},
        ).first()
        return row[0] if row else None

    def write_reading(self, record: ReadingRecord, rssi: int | None):
        row = self.db.execute(
            text(
                "INSERT INTO meter_readings ("
                " station_id, meter_id, period_id, previous_reading_kwh, current_reading_kwh,"
                " ct_ratio_applied, consumed_kwh, reading_source, is_exceptional, exception_reason,"
                " voltage_ua, current_ia, power_factor, prestate_word, recorded_at, batch_code"
                ") VALUES ("
                " :station_id, :meter_id, :period_id, :previous_reading_kwh, :current_reading_kwh,"
                " :ct_ratio_applied, :consumed_kwh, :reading_source, :is_exceptional, :exception_reason,"
                " :voltage_ua, :current_ia, :power_factor,             :prestate_word, :recorded_at, :batch_code) RETURNING reading_id"
            ),
            {
                "station_id": record.station_id,
                "meter_id": record.meter_id,
                "period_id": record.period_id,
                "previous_reading_kwh": record.previous_reading_kwh,
                "current_reading_kwh": record.current_reading_kwh,
                "ct_ratio_applied": record.ct_ratio_applied,
                "consumed_kwh": record.consumed_kwh,
                "reading_source": record.reading_source,
                "is_exceptional": record.is_exceptional,
                "exception_reason": record.exception_reason,
                "voltage_ua": record.voltage_ua,
                "current_ia": record.current_ia,
                "power_factor": record.power_factor,
                "prestate_word": record.prestate_word,
                "recorded_at": record.recorded_at,
                "batch_code": record.batch_code,
            },
        )
        reading_id = row.first()[0]
        self.db.execute(
            text("UPDATE meters SET last_seen_at = :seen_at, rssi = COALESCE(:rssi, rssi) WHERE meter_id = :meter_id"),
            {"seen_at": datetime.now(tz=timezone.utc), "rssi": rssi, "meter_id": record.meter_id},
        )
        self.db.commit()
        return reading_id
