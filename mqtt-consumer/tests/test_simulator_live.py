"""اختبارات وضع --live في المحاكي: منحنى مضاعفات الساعة والزيادة التراكمية.

لا شبكة ولا قاعدة: دوال نقية فقط (hour_multiplier / live_delta_kwh).
"""
import random
import sys
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from simulator.simulator import HOUR_MULTIPLIERS, hour_multiplier, live_delta_kwh  # noqa: E402


def test_hour_multiplier_curve_required_by_spec():
    """المتطلب: mult(20:00) > mult(10:00) > mult(03:00)."""
    assert hour_multiplier(20) > hour_multiplier(10) > hour_multiplier(3)


def test_hour_multiplier_table_shape_and_regions():
    assert len(HOUR_MULTIPLIERS) == 24
    # الظهر (12) = الوسيط1.0
    assert hour_multiplier(12) == 1.0
    # الواد01–05 أقل من الظهيرة
    for hour in (1, 2, 3, 4, 5):
        assert hour_multiplier(hour) < hour_multiplier(12)
    # قمة المساء18–22 هي الأعلى في اليوم كله
    peak = max(hour_multiplier(h) for h in (18, 19, 20, 21, 22))
    assert all(hour_multiplier(h) <= peak for h in range(24))
    assert hour_multiplier(20) == peak
    # كل القيم موجبة ومعقولة
    assert all(0 < m < 3 for m in HOUR_MULTIPLIERS)


def test_hourly_shares_sum_to_full_day():
    """حصص الساعات الـ24 (ساعة لكل حصة) تعادل الاستهلاك اليومي بالكامل."""
    daily = Decimal("10")
    total = sum(
        live_delta_kwh(daily, hour, 3600, jitter=Decimal("1"))
        for hour in range(24)
    )
    assert abs(total - daily) < Decimal("0.01")


def test_live_delta_scales_with_elapsed_time():
    """مضاعف الزمن ×2 يضاعف الزيادة عند التشويش نفسه والساعة نفسها."""
    first = live_delta_kwh(Decimal("10"), 20, 3600, jitter=Decimal("1"))
    second = live_delta_kwh(Decimal("10"), 20, 7200, jitter=Decimal("1"))
    assert second == first * 2


def test_live_delta_peak_hour_exceeds_midday_and_night():
    """في الساعة نفسها من الزمن: قمة المساء > الظهيرة > الوادٍ (بذرة تشويش واحدة)."""
    def delta(hour):
        return live_delta_kwh(Decimal("10"), hour, 3600, rng=random.Random(7))

    assert delta(20) > delta(10) > delta(3)


def test_live_delta_jitter_within_20_percent():
    """التشويش داخل ±20% من القيمة المحسوبة بلا تشويش."""
    base = live_delta_kwh(Decimal("10"), 12, 3600, jitter=Decimal("1"))
    rng = random.Random(3)
    for _ in range(30):
        value = live_delta_kwh(Decimal("10"), 12, 3600, rng=rng)
        assert base * Decimal("0.8") <= value <= base * Decimal("1.2")
