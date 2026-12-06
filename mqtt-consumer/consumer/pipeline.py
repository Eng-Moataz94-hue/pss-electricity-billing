"""The per-message pipeline: parse -> validate -> write.

One bad message must never stop the consumer: process_message catches parse
errors and validation rejections and returns an outcome instead of raising.
"""
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone

from consumer.messages import ParseError
from consumer.parsers import parse_reading_message
from consumer.validators import compute_consumed_kwh, validate_reading
from consumer.writers import PeriodNotFound, ReadingRecord

logger = logging.getLogger("pss.consumer")


def _batch_code(reading):
    """دفعات المحاكي فقط (وسم test + بادئة SIM-) تحمل batch_code؛ القراءات الحقيقية لا."""
    batch = reading.extra.get("batch") if isinstance(reading.extra, dict) else None
    if reading.extra.get("test") is True and isinstance(batch, str) and batch.startswith("SIM-"):
        return batch[:30]  # batch_code varchar(30) في القاعدة
    return None


@dataclass
class Outcome:
    status: str  # stored | skipped_duplicate | rejected | quarantined
    reasons: list = field(default_factory=list)


def process_message(topic: str, payload: bytes, writer, adapter_name: str = "acrel-json",
                    field_map: dict | None = None, future_tolerance_seconds: int = 300,
                    alert_hook=None) -> Outcome:
    try:
        reading = parse_reading_message(topic, payload, adapter_name, field_map)
    except ParseError as exc:
        logger.warning("rejected message on %s: %s", topic, exc)
        return Outcome(status="rejected", reasons=[str(exc)])

    meter = writer.find_meter(reading.device_key)
    last = writer.last_reading(meter.meter_id) if meter is not None else None
    previous_kwh = last[0] if last else (meter.initial_reading_kwh if meter is not None else None)
    previous_at = last[1] if last else None

    result = validate_reading(
        reading,
        meter,
        previous_kwh,
        previous_at,
        future_tolerance_seconds=future_tolerance_seconds,
    )
    if not result.accepted:
        logger.warning("rejected reading from %s: %s", reading.device_key, result.reasons)
        return Outcome(status="rejected", reasons=result.reasons)
    if result.duplicate:
        return Outcome(status="skipped_duplicate", reasons=result.reasons)

    recorded_at = reading.recorded_at or datetime.now(tz=timezone.utc)
    period_id = writer.current_period_id(meter.station_id, recorded_at)
    if period_id is None:
        # period_id is NOT NULL in the live schema; without an open period the
        # reading cannot be stored. Kept out of the DB until the quarantine
        # strategy is decided (04_OPEN_ISSUES.md).
        logger.error("no open billing period for station %s at %s; reading not stored",
                     meter.station_id, recorded_at)
        return Outcome(status="quarantined", reasons=["no_open_billing_period"])

    record = ReadingRecord(
        station_id=meter.station_id,
        meter_id=meter.meter_id,
        period_id=period_id,
        previous_reading_kwh=previous_kwh,
        current_reading_kwh=reading.energy_kwh,
        ct_ratio_applied=meter.ct_ratio,
        consumed_kwh=compute_consumed_kwh(reading.energy_kwh, previous_kwh, meter.ct_ratio),
        reading_source="mqtt",
        is_exceptional=result.is_exceptional,
        exception_reason=",".join(result.reasons) if result.reasons else None,
        voltage_ua=reading.voltage,
        current_ia=reading.current,
        power_factor=reading.power_factor,
        prestate_word=reading.prestate_word,
        recorded_at=recorded_at,
        batch_code=_batch_code(reading),
        serial=reading.device_key,
    )
    try:
        reading_id = writer.write_reading(record, reading.rssi)
    except PeriodNotFound:
        return Outcome(status="quarantined", reasons=["no_open_billing_period"])
    outcome = Outcome(status="stored")
    if alert_hook is not None:
        try:  # فشل الإنذار لا يُفقد القراءة المحفوظة
            alerts = alert_hook(meter=meter, reading_id=reading_id, previous=previous_kwh,
                                current=reading.energy_kwh, consumed=record.consumed_kwh, serial=reading.device_key)
            outcome.reasons = [f"alert:{a['alert_type']}" for a in (alerts or [])]
        except Exception:
            logger.exception("alert evaluation failed for %s", reading.device_key)
    return outcome
