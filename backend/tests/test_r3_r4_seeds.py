"""وثائقية R3/R4: محتوى ملفات البذور كما تتطلب المواصفة (اختبارات قراءة ملفات)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SEEDS = ROOT / "database" / "seeds"


def test_r3_mapping_grants_meters_manage_to_company_employee():
    text = (SEEDS / "phase_roles_mapping.sql").read_text(encoding="utf-8")
    start = text.index("company_employee")
    end = text.index("technician", start)  # كتلة company_employee قبل technician
    block = text[start:end]
    assert "'meters.manage'" in block, "meters.manage غير مُضاف لـ company_employee"


def test_r3_one_time_grant_file_exists_and_is_idempotent():
    path = SEEDS / "one_time_meters_manage_company_employee.sql"
    assert path.exists(), "ملف المنحة اللمرة الواحدة مفقود"
    text = path.read_text(encoding="utf-8")
    assert "PROPOSED, NOT APPLIED" in text  # لا يُطبَّق بلا موافقة
    assert "'company_employee'" in text and "'meters.manage'" in text
    assert "ON CONFLICT DO NOTHING" in text  # إعادة التشغيل آمنة
    assert text.rstrip().endswith(";")


def test_r4_subscriber_self_seed_grants_subscriber_role_only():
    text = (SEEDS / "phase9_subscriber_self.sql").read_text(encoding="utf-8")
    assert "PROPOSED, NOT APPLIED" in text
    assert "'subscriber.self'" in text
    # المنحة لدور subscriber فقط — لا أي دور آخر في هذا الملف
    assert "role_code = 'subscriber'" in text
    assert "role_code = 'company" not in text and "system_admin" not in text
    assert "ON CONFLICT DO NOTHING" in text
