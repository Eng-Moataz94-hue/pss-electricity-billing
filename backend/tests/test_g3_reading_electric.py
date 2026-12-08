"""G3: حقول القياس الكهربائي في ReadingOut — موجودة تمر، غائبة تعود None (لا اختراع)."""
from decimal import Decimal
from types import SimpleNamespace

from app.schemas.reading import ReadingOut


def _base(**extra):
    return SimpleNamespace(
        reading_id="00000000-0000-0000-0000-000000000001",
        station_id="00000000-0000-0000-0000-000000000002",
        meter_id="00000000-0000-0000-0000-000000000003",
        period_id="00000000-0000-0000-0000-000000000004",
        entered_by_user_id=None,
        previous_reading_kwh=Decimal("10"),
        current_reading_kwh=Decimal("15"),
        ct_ratio_applied=Decimal("1"),
        consumed_kwh=Decimal("5"),
        reading_source="mqtt",
        is_blind_mode=False,
        is_exceptional=False,
        exception_reason=None,
        recorded_at=None,
        **extra,
    )


def test_missing_electric_fields_default_to_none():
    out = ReadingOut.model_validate(_base())
    assert out.voltage_ua is None
    assert out.current_ia is None
    assert out.power_factor is None


def test_present_electric_fields_pass_through():
    out = ReadingOut.model_validate(_base(
        voltage_ua=Decimal("230.5"), current_ia=Decimal("12.2"), power_factor=Decimal("0.92")))
    assert out.voltage_ua == Decimal("230.5")
    assert out.current_ia == Decimal("12.2")
    assert out.power_factor == Decimal("0.92")
