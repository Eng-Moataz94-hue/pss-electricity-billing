"""G5: مفاتيح التقارير الجديدة — نسبة التحصيل، الاستهلاك حسب الصندوق، ملخص التنبيهات."""
import uuid
from decimal import Decimal

from app.services.report_service import DetailedReports, collection_rate_percent
from tests.test_overdue_derivation import CaptureDB
from tests.test_phase5_core import make_context

D = Decimal
# مستخدم بنطاق محطة (ليس super-admin) ليظهر فلتر النطاق في SQL المُختبَر.
SCOPED = make_context(is_super_admin=False, station_ids=[uuid.uuid4()])


def test_collection_rate_math():
    assert collection_rate_percent(0, 10) == D("0.00")          # قسمة على صفر
    assert collection_rate_percent(200, 50) == D("25.00")
    assert collection_rate_percent(3, 1) == D("33.33")          # تقريب منزلتين
    assert collection_rate_percent(None, None) == D("0.00")


def test_build_includes_new_keys_and_keeps_existing():
    db = CaptureDB([
        [],                                     # consumption_by_day
        [],                                     # consumption_by_period
        [(D("200"),)],                          # due (غير ملغى للفترة)
        [(D("50"),)],                           # collected
        [],                                     # overdue rows
        [("open", 2)],                          # complaints
        [],                                     # issues
        [],                                     # top consumers
        [("IBB-01-B01", D("40")), (None, D("10"))],                 # by_box (تنازلي)
        [("meter_silent", 3, 1), ("reading_regression", 0, 2)],     # alerts_summary
    ])
    out = DetailedReports(db).build(None, None, SCOPED)
    # الجديد
    assert out["collection_rate"] == "25.00"
    assert out["consumption_by_box"] == [
        {"box_code": "IBB-01-B01", "kwh": "40"},
        {"box_code": None, "kwh": "10"},
    ]
    assert out["alerts_summary"] == [
        {"alert_type": "meter_silent", "open": 3, "resolved": 1},
        {"alert_type": "reading_regression", "open": 0, "resolved": 2},
    ]
    # القديم باقٍ كما هو (لا تغيير مفاتيح /reports/details الحالية)
    for key in ("consumption_by_day", "consumption_by_period", "revenue",
                "overdue_invoices", "complaints_by_status", "issues_by_status",
                "top_consumers"):
        assert key in out
    # نطاق المحطة يُطبَّق على استعلامي التنبيهات والصندوق عبر نفس مساعد النطاق
    box_sql = next(s for s in db.sqls if "distribution_boxes" in s)
    alerts_sql = next(s for s in db.sqls if "FROM alerts a WHERE" in s)
    assert "station_id" in box_sql and "station_id" in alerts_sql
