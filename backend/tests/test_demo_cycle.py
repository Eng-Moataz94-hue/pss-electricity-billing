"""اختبارات وحدية لسكربت دورة العرض scripts/demo_cycle.py (الدوال النقية فقط).

تُختبر هنا: اختيار الفترات، خطة القراءات التراكملية، وترتيب/ضوابط ملف SQL
النظيف — بلا أي اتصال شبكة أو كتابة في قاعدة حية.
"""
import random
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

import demo_cycle  # noqa: E402

TODAY = date(2026, 12, 7)


def _period(pid, code, start, end, status="open"):
    return {
        "period_id": pid,
        "period_code": code,
        "start_date": start,
        "end_date": end,
        "status": status,
    }


def test_choose_periods_uses_recent_open_and_skips_closed_future():
    periods = [
        _period("p-old", "2026-09", "2026-09-01", "2026-09-30", status="closed"),
        _period("p-nov", "2026-11", "2026-11-01", "2026-11-30"),
        _period("p-dec", "2026-12", "2026-12-01", "2026-12-31"),
        _period("p-fut", "2027-01", "2027-01-01", "2027-01-31"),
    ]
    chosen, to_create = demo_cycle.choose_periods(periods, TODAY)
    codes = [p["period_code"] for p in chosen]
    assert codes == ["2026-12", "2026-11"]  # الأحدث أولًا، بلا مغلقة ولا مستقبلية
    assert to_create == []
    # اكتمال العدد (2 فقط + إنشاء حتى الهدف 3) — لا يُنشأ شيء طالما المتاح ≥ 2
    assert len(chosen) >= 2


def test_choose_periods_creates_non_overlapping_demo_periods_when_short():
    periods = [
        _period("p-dec", "2026-12", "2026-12-01", "2026-12-31"),  # الفترة الوحيدة
        _period("p-oct-closed", "2026-10", "2026-10-01", "2026-10-31", status="closed"),
    ]
    chosen, to_create = demo_cycle.choose_periods(periods, TODAY)
    assert [p["period_id"] for p in chosen] == ["p-dec"]
    assert len(to_create) == 2  # حتى يصبح المجموع 3
    # كل فترة مُنشأة: بادئة DEMO- ولا تداخل مع أي فترة موجودة (حتى المغلقة)
    existing = [("2026-12-01", "2026-12-31"), ("2026-10-01", "2026-10-31")]
    for spec in to_create:
        assert spec["period_code"].startswith("DEMO-")
        start, end = spec["start_date"], spec["end_date"]
        assert start <= TODAY
        for ex_s, ex_e in existing:
            e_s, e_e = date.fromisoformat(ex_s), date.fromisoformat(ex_e)
            assert end < e_s or start > e_e, "تداخل فترة مُنشأة مع موجودة"
        existing.append((start.isoformat(), end.isoformat()))


def test_choose_periods_creates_three_when_none_usable():
    chosen, to_create = demo_cycle.choose_periods([], TODAY)
    assert chosen == []
    assert len(to_create) == 3
    assert all(s["period_code"].startswith("DEMO-") for s in to_create)
    # الترتيب زمني متناقص بدون تداخل
    ranges = [(s["start_date"], s["end_date"]) for s in to_create]
    for i in range(len(ranges) - 1):
        assert ranges[i][0] > ranges[i + 1][1]


def test_plan_readings_cumulative_and_inside_periods():
    periods = [
        _period("p-new", "2026-12", "2026-12-01", "2026-12-31"),
        _period("p-old", "2026-11", "2026-11-01", "2026-11-30"),
    ]  # الأحدث أولًا كما يعيده choose_periods
    rng = random.Random(42)
    plan = demo_cycle.plan_meter_readings(Decimal("1500"), periods, TODAY, rng)
    assert len(plan) == 2
    values = [step["value"] for step in plan]
    assert all(values[i] < values[i + 1] for i in range(len(values) - 1)), "تراكم غير متسق"
    # الفترة الماضية تُسجَّل في نهايتها، والجارية في اليوم نفسه
    assert plan[0]["recorded_day"] == date(2026, 11, 30)
    assert plan[1]["recorded_day"] == TODAY
    # كل قيمة داخل نطاق الاستهلاك الواقعي 60–280 لكل فترة
    for step in plan:
        assert Decimal("60") <= step["consumed"] <= Decimal("280")
    assert plan[0]["value"] == Decimal("1500") + plan[0]["consumed"]
    assert plan[1]["value"] == plan[0]["value"] + plan[1]["consumed"]


def test_reset_sql_deletes_only_recorded_ids_in_fk_order():
    state = {
        "created": {
            "areas": ["aaaaaaa1-0000-0000-0000-000000000001"],
            "boxes": ["bbbbbbb1-0000-0000-0000-000000000001"],
            "subscribers": ["ccccccc1-0000-0000-0000-000000000001"],
            "subscriptions": ["ddddddd1-0000-0000-0000-000000000001"],
            "meters": ["eeeeeee1-0000-0000-0000-000000000001"],
            "periods": [],
            "readings": ["fffffff1-0000-0000-0000-000000000001"],
            "invoices": ["11111111-0000-0000-0000-000000000001"],
            "payments": ["22222222-0000-0000-0000-000000000001"],
            "complaints": ["33333333-0000-0000-0000-000000000001"],
            "technical_issues": ["44444444-0000-0000-0000-000000000001"],
            "maintenance": ["55555555-0000-0000-0000-000000000001"],
            "users": [],
        }
    }
    sql = demo_cycle.build_reset_sql(state)
    body = sql.split("BEGIN;")[1]
    # ترتيب FK: التخصيصات قبل الدفعات، الفواتير قبل القراءات/العدادات/الاشتراكات
    assert body.index("payment_allocations") < body.index("payments")
    assert body.index("invoices") < body.index("meter_readings")
    assert body.index("meter_readings") < body.index("meters")
    assert body.index("meters") < body.index("subscriptions")
    assert body.index("subscriptions") < body.index("subscribers")
    assert body.index("distribution_boxes") < body.index("areas")
    # كل حذف مقيّد بمعرّفات صريحة (لا حذف بلا WHERE)
    deletes = [ln for ln in body.splitlines() if ln.startswith("DELETE FROM")]
    assert deletes, "يجب أن يتضمن الملف أوامر حذف"
    for line in deletes:
        assert " WHERE " in line and " IN (" in line, line
        assert line.rstrip().endswith(");")
    # لا يحذف المستخدمين أبدًا ولا أي جدول خارج اللقطة
    assert "DELETE FROM users" not in sql
    # كل معرّف في الملف من اللقطة فقط
    for ids in state["created"].values():
        for uid in ids:
            assert f"'{uid}'" in sql


def test_reset_sql_skips_empty_tables_and_keeps_header():
    state = {"created": {"invoices": ["11111111-0000-0000-0000-000000000001"], "areas": []}}
    sql = demo_cycle.build_reset_sql(state)
    assert "DELETE FROM invoices" in sql
    assert "DELETE FROM areas" not in sql
    assert "demo_reset.sql" in sql.splitlines()[1]
    assert sql.rstrip().endswith("COMMIT;")


def test_reset_sql_empty_state_has_no_deletes():
    sql = demo_cycle.build_reset_sql({"created": {}})
    assert "DELETE FROM" not in sql
    assert "لا توجد صفوف مسجلة" in sql


def test_count_tables_labels_cover_all_tables():
    names = [name for name, _ in demo_cycle.COUNT_TABLES]
    assert len(names) == len(set(names))
    assert set(names) <= set(demo_cycle.TABLE_LABELS)
    # كل مسارات العدّ تبدأ بالمسار الأساسي الصحيح
    for _, path in demo_cycle.COUNT_TABLES:
        assert path.startswith("/api/v1/")
