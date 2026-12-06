"""Validation of a parsed reading against the known meter and its history.

Rules:
- Reject only what cannot be processed safely (unknown meter, negative value,
  timestamp too far in the future).
- A reading below the previous one (meter rollover/replacement) is stored but
  flagged is_exceptional with the reason, never silently dropped.
- Duplicates (same energy value and timestamp as the last stored reading) are skipped.
"""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal

from consumer.messages import RawReading


@dataclass
class MeterInfo:
    meter_id: object
    station_id: object
    ct_ratio: Decimal
    is_feeder_meter: bool = False
    initial_reading_kwh: Decimal = Decimal("0")


@dataclass
class ValidationResult:
    accepted: bool
    is_exceptional: bool = False
    duplicate: bool = False
    reasons: list = field(default_factory=list)


def validate_reading(
    reading: RawReading,
    meter: MeterInfo | None,
    previous_reading_kwh: Decimal | None,
    previous_recorded_at: datetime | None = None,
    future_tolerance_seconds: int = 300,
    now: datetime | None = None,
) -> ValidationResult:
    if meter is None:
        return ValidationResult(accepted=False, reasons=["unknown_meter"])
    if reading.energy_kwh < 0:
        return ValidationResult(accepted=False, reasons=["negative_reading"])

    if reading.recorded_at is not None:
        now = now or datetime.now(tz=timezone.utc)
        if (reading.recorded_at - now).total_seconds() > future_tolerance_seconds:
            return ValidationResult(accepted=False, reasons=["timestamp_in_future"])

    result = ValidationResult(accepted=True)

    if previous_reading_kwh is not None:
        if (reading.energy_kwh == previous_reading_kwh
                and previous_recorded_at is not None
                and reading.recorded_at == previous_recorded_at):
            result.duplicate = True
            result.reasons.append("duplicate")
        elif (previous_recorded_at is not None and reading.recorded_at is not None
                and reading.recorded_at < previous_recorded_at):
            # قرار تصميم (5-C4): رسالة متأخرة بتوقيت أقدم من آخر قراءة مخزنة تُرفض،
            # لأن سلسلة السابقة/الاستهلاك تعتمد على الترتيب الزمني ولا نعيد حسابها.
            return ValidationResult(accepted=False, reasons=["out_of_order"])
        elif reading.energy_kwh < previous_reading_kwh:
            result.is_exceptional = True
            result.reasons.append("reading_below_previous")

    return result


def compute_consumed_kwh(current: Decimal, previous: Decimal | None, ct_ratio: Decimal) -> Decimal:
    """Consumption for the interval. A rollover returns 0 and is flagged upstream."""
    if previous is None or current < previous:
        return Decimal("0")
    return (current - previous) * ct_ratio
