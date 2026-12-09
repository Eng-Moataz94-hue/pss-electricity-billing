"""G5: إضافات التقارير — نسبة التحصيل %، الاستهلاك حسب صندوق التوزيع، ملخص التنبيهات.

المُختبر هنا الدوال النقية + ترتيب استعلامات build() (بلا قاعدة حية):
- نسبة التحصيل نص عشري Decimal، وNone عند عدم وجود مستحق (لا قسمة على صفر).
- ملخص التنبيهات يجمع حسب النوع والحالة open/resolved.
- الاستهلاك حسب الصندوق يظهر ضمن المخرجات، والعداد بلا صندوق يبقى ظاهرًا.
"""
from decimal import Decimal as D

from app.services.report_service import (
    DetailedReports,
    alert_summary,
    collection_rate,
    revenue_summary,
)
from tests.test_overdue_derivation import CaptureDB
from tests.test_phase5_core import make_context

CTX = make_context(is_super_admin=True)


def test_collection_rate_is_exact_decimal_string():
    assert collection_rate(D("1000"), D("750")) == "75.00"
    assert collection_rate(D("300"), D("100")) == "33.33"
    assert collection_rate(D("3"), D("1")) == "33.33"


def test_collection_rate_handles_zero_and_overachievement():
    assert collection_rate(D("0"), D("0")) is None
    assert collection_rate(None, D("10")) is None
    # تحصيل أكبر من المستحق ممكن (سداد سابق) — لا نقتطع الرقم؛ العرض يوضح ذلك.
    assert collection_rate(D("100"), D("150")) == "150.00"


def test_collection_rate_feeds_from_revenue_summary():
    revenue = revenue_summary(D("1000"), D("400"))
    assert revenue == {"due": "1000", "collected": "400", "outstanding": "600"}
    assert collection_rate(revenue["due"], revenue["collected"]) == "40.00"


def test_alert_summary_groups_by_type_and_state():
    rows = [
        ("meter_silent", False, 2),
        ("meter_silent", True, 1),
        ("reading_regression", False, 3),
        ("consumption_spike", True, 4),
    ]
    summary = alert_summary(rows)
    assert summary["by_type"]["meter_silent"] == {"open": 2, "resolved": 1}
    assert summary["by_type"]["reading_regression"] == {"open": 3, "resolved": 0}
    assert summary["totals"] == {"open": 5, "resolved": 5}


def test_alert_summary_empty():
    assert alert_summary([]) == {"by_type": {}, "totals": {"open": 0, "resolved": 0}}


def test_details_build_includes_g5_sections():
    db = CaptureDB([
        [("2026-12-07", D("12"))],             # consumption_by_day
        [("2026-12", D("12"))],                # consumption_by_period
        [(D("1000"),)],                        # due
        [(D("250"),)],                         # collected
        [],                                    # overdue rows (ترتيبه ثابت في build)
        [("BOX-01", "حي", D("40")), ("—", None, D("5"))],  # G5: consumption_by_box
        [("meter_silent", False, 2)],          # G5: alerts_summary
        [("open", 1)],                         # complaints
        [("open", 2)],                         # issues
        [],                                    # top consumers
    ])
    out = DetailedReports(db).build(None, None, CTX)
    assert out["collection_rate"] == "25.00"
    assert out["consumption_by_box"][0] == {"box_code": "BOX-01", "neighborhood": "حي", "kwh": "40"}
    assert out["alerts_summary"]["totals"] == {"open": 2, "resolved": 0}
    # الاستعلامان الجديدان يستخدمان انضمام الصناديق وجدول التنبيهات، بلا كتابة.
    box_sql = next(sql for sql in db.sqls if "distribution_boxes" in sql)
    assert "LEFT JOIN" in box_sql
    alerts_sql = next(sql for sql in db.sqls if "FROM alerts" in sql)
    assert "is_resolved" in alerts_sql


def test_details_sql_is_read_only():
    db = CaptureDB([[], [], [(D("0"),)], [(D("0"),)], [], [], [], [], [], []])  # عشرة استعلامات بالترتيب الحالي
    DetailedReports(db).build(None, None, CTX)
    for sql in db.sqls:
        upper = sql.upper()
        assert not any(word in upper for word in ("INSERT ", "UPDATE ", "DELETE ", "ALTER ", "CREATE "))
