#!/usr/bin/env python3
"""دورة العرض الحي: seed | reset | verify — كل الصفوف تُنشأ عبر API فقط (بلا SQL مباشر).

الاستخدام من جذر المشروع:
  python scripts/demo_cycle.py seed     بذر بيانات واقعية (كتابة حية — موافقة المالك مطلوبة)
  python scripts/demo_cycle.py reset    إلغاء فواتير DEMO عبر API + تعطيل مستخدمي DEMO + توليد SQL
  python scripts/demo_cycle.py verify   جدول عدد الصفوف قبل/بعد ومطابقة اللقطة

قواعد التشغيل (مشروع الدفاع):
  - seed/reset يكتبان في القاعدة الحية: شغّلهما فقط بعد موافقة المالك «موافق».
  - لا يطبع السكربت أي كلمة سر أو رمز؛ تُقرأ من متغيرات بيئة أو إدخال مخفي.
  - reset لا يحذف بأمر SQL أي صف لم ينشئه السكربت نفسه: كل حذف بمعرّفات صريحة
    من ملف اللقطة، والملف يُسلَّم لمالك ليطبقه بنفسه بعد الموافقة.
  - الفواتير غير المدفوعة تُلغى عبر API؛ المدفوعة/الجزئية لا تقبل الإلغاء
    (سلوك النظام) فتُحذفها جملة SQL مع دفعاتها — كلها صفوف أنشأها السكربت.

متغيرات بيئة (القيم لا تُطبع أبدًا):
  PSS_DEMO_BASE_URL            افتراضي http://127.0.0.1:8000
  PSS_DEMO_ADMIN_EMAIL         افتراضي test.admin@example.com
  PSS_DEMO_ADMIN_PASSWORD      يُطلب مخفيًا إن غاب
  PSS_DEMO_COLLECTOR_EMAIL     بريد حساب المحصل demo_employee (دفتر IBB1)
  PSS_DEMO_COLLECTOR_PASSWORD  يُطلب مخفيًا إن غاب

ملفات تشغيلية (غير مُدرجة في Git):
  scripts/demo_cycle_state.json   لقطة الأعداد قبل البذر + معرّفات الصفوف المنشأة
  scripts/demo_reset.sql          يُولَّد عند reset لتطبيقه من المالك بعد «موافق»
"""
from __future__ import annotations

import argparse
import getpass
import json
import os
import random
import sys
from calendar import monthrange
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, ROUND_DOWN
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_STATE = ROOT / "scripts" / "demo_cycle_state.json"
DEFAULT_SQL = ROOT / "scripts" / "demo_reset.sql"
DEFAULT_BASE = "http://127.0.0.1:8000"
STATION_CODE = "IBB-01"

# (اسم الجدول، مسار العدّ عبر API) — الجداول التي يمسها البذر ويجب أن ترجع للقطة.
COUNT_TABLES = [
    ("areas", "/api/v1/areas/"),
    ("boxes", "/api/v1/boxes/"),
    ("subscribers", "/api/v1/subscribers/"),
    ("subscriptions", "/api/v1/subscriptions/"),
    ("meters", "/api/v1/meters/"),
    ("billing_periods", "/api/v1/billing-periods/"),
    ("readings", "/api/v1/readings/"),
    ("invoices", "/api/v1/invoices/"),
    ("payments", "/api/v1/payments/"),
    ("complaints", "/api/v1/complaints/"),
    ("technical_issues", "/api/v1/technical-issues/"),
    ("maintenance", "/api/v1/maintenance/"),
]

TABLE_LABELS = {
    "areas": "مناطق",
    "boxes": "صناديق توزيع",
    "subscribers": "مشتركون",
    "subscriptions": "اشتراكات",
    "meters": "عدادات",
    "billing_periods": "فترات فوترة",
    "readings": "قراءات",
    "invoices": "فواتير",
    "payments": "دفعات",
    "complaints": "شكاوى",
    "technical_issues": "مشاكل تقنية",
    "maintenance": "صيانة",
}

# بيانات واقعية يمنية (أسماء وأحياء إب) — حقول الأكواد تحمل DEMO- لتمييز الصفوف.
SUBSCRIBERS = [
    ("أحمد محمد الصبري", "779100001"),
    ("فاطمة عبدالله القباطي", "779100002"),
    ("صالح ناصر الحداد", "779100003"),
    ("نورا عارف المطري", "779100004"),
    ("عبدالله قاسم الشرعبي", "779100005"),
    ("مريم سعيد الوجيه", "779100006"),
    ("ياسر حميد الأهدل", "779100007"),
    ("هدى فؤاد الزبيدي", "779100008"),
    ("طارق عدنان الحكيمي", "779100009"),
    ("سمية خالد العمري", "779100010"),
]

AREAS = [
    ("DEMO-AREA-01", "حي الشرفة"),
    ("DEMO-AREA-02", "حي الروضة"),
]

BOXES = [
    ("DEMO-BOX-01", 0, "الشرفة - شارع الستين", "شارع الستين العام", "منزل 12", "XLPE 4x25"),
    ("DEMO-BOX-02", 0, "الجامعة - جوار جامعة إب", "شارع حدة", "موقف الحافلات", "XLPE 4x35"),
    ("DEMO-BOX-03", 1, "الروضة - شارع الزراعة", "شارع الزراعة", "بجوار الصيدلية", "XLPE 4x25"),
    ("DEMO-BOX-04", 1, "الثورة - السوق القديم", "شارع السوق", "مدخل السوق", "XLPE 4x50"),
]

COMPLAINT_TYPES = [
    ("انقطاع تيار متكرر", "يشكو المشترك من انقطاع التيار مساءً بشكل متكرر خلال الأسبوع الماضي."),
    ("قراءة عداد غير دقيقة", "القراءة الظاهرة أعلى من الاستهلاك الفعلي المتوقع لهذا الشهر."),
    ("ملاحظة على فاتورة الشهر", "الفاتورة أعلى من الشهر السابق رغم الاستهلاك نفسه تقريبًا."),
]

ISSUE_CATEGORIES = [
    ("عطل قراءة العداد", "medium", 0),
    ("مؤشر تسرب تيار", "high", 1),
]


class DemoError(Exception):
    """خطأ تشغيلي يُعرض للمستخدم برسالة عربية واضحة."""


def say(msg: str) -> None:
    print(msg, flush=True)


def _d(value) -> date:
    """قبل قيمة تاريخ من JSON (نص) أو date نفسها."""
    return date.fromisoformat(value) if isinstance(value, str) else value


class Client:
    """عميل API بسيط — يرفع التوكن ولا يطبعه أبدًا حتى عند الخطأ."""

    def __init__(self, base: str, token: str | None = None):
        self.base = base.rstrip("/")
        self.token = token

    def request(self, method: str, path: str, *, json_body=None, params=None) -> dict | list:
        headers = {}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        try:
            resp = httpx.request(
                method, self.base + path, json=json_body, params=params,
                headers=headers, timeout=30,
            )
        except httpx.HTTPError as exc:
            raise DemoError(f"تعذّر الاتصال بالباكند ({self.base}): {exc.__class__.__name__}") from None
        if resp.status_code >= 400:
            detail = ""
            try:
                payload = resp.json()
                detail = payload.get("detail") or payload.get("message") or ""
                if isinstance(detail, (dict, list)):
                    detail = json.dumps(detail, ensure_ascii=False)
            except ValueError:
                detail = resp.text[:200]
            raise DemoError(f"{method} {path} → HTTP {resp.status_code}: {detail}")
        if resp.status_code == 204 or not resp.content:
            return {}
        return resp.json()

    def get(self, path: str, params=None) -> dict | list:
        return self.request("GET", path, params=params)

    def post(self, path: str, body) -> dict | list:
        return self.request("POST", path, json_body=body)

    def patch(self, path: str, body) -> dict | list:
        return self.request("PATCH", path, json_body=body)


def login(base: str, email: str, password: str, label: str) -> Client:
    client = Client(base)
    try:
        data = client.post("/api/v1/auth/login", {"email": email, "password": password})
    except DemoError as exc:
        raise DemoError(f"فشل تسجيل دخول {label}: {exc}") from None
    token = (data or {}).get("access_token")
    if not token:
        raise DemoError(f"فشل تسجيل دخول {label}: استجابة بدون access_token")
    say(f"✓ دخول {label}: {email}")
    return Client(base, token)


def get_secret(env_name: str, prompt: str) -> str:
    """قيمة سر من البيئة أو إدخال مخفي — لا تُطبع أبدًا."""
    value = os.environ.get(env_name)
    if value:
        return value
    return getpass.getpass(prompt)


def get_email(env_name: str, prompt: str, default: str | None = None) -> str:
    value = os.environ.get(env_name)
    if value:
        return value
    if default:
        typed = input(f"{prompt} [{default}]: ").strip()
        return typed or default
    typed = input(f"{prompt}: ").strip()
    if not typed:
        raise DemoError(f"البريد مطلوب: عرّف {env_name} أو أدخله عند الطلب")
    return typed


def confirm(word: str, yes: bool) -> None:
    if yes:
        return
    typed = input(f"هذه خطوة تكتب في القاعدة الحية. اكتب {word} للمتابعة: ").strip()
    if typed != word:
        raise DemoError("أُلغيت العملية (لم يُكتب الكلمة المطلوبة)")


def list_items(client: Client, path: str) -> list:
    data = client.get(path, params={"skip": 0, "limit": 200})
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("items", "data", "results"):
            if key in data and isinstance(data[key], list):
                return data[key]
    raise DemoError(f"استجابة غير متوقعة من {path}")


def count_tables(client: Client) -> dict:
    counts = {}
    for name, path in COUNT_TABLES:
        items = list_items(client, path)
        counts[name] = len(items)
        if len(items) >= 200:
            say(f"تحذير: {name} بلغ حد 200 صف — قد تكون اللقطة ناقصة")
    return counts


def print_counts(before: dict, after: dict | None = None) -> None:
    if after is None:
        say("\n| الجدول | العدد |")
        say("|---|---|")
        for name, _ in COUNT_TABLES:
            say(f"| {TABLE_LABELS[name]} | {before.get(name, '—')} |")
        return
    say("\n| الجدول | قبل | بعد | الحالة |")
    say("|---|---|---|---|")
    all_ok = True
    for name, _ in COUNT_TABLES:
        b = before.get(name)
        a = after.get(name)
        ok = b == a
        all_ok = all_ok and ok
        say(f"| {TABLE_LABELS[name]} | {b} | {a} | {'✓' if ok else '✗'} |")
    say("")
    say("✓ تطابقت الأعداد مع اللقطة" if all_ok else "✗ هناك أعداد لا تطابق اللقطة")


def load_state(path: Path) -> dict | None:
    if not path.exists():
        return None
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def save_state(path: Path, state: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(state, fh, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------------------
# دوال نقية (تُختبر وحدويًا بلا شبكة): الفترات، خطة القراءات، وملف SQL
# ---------------------------------------------------------------------------

def choose_periods(periods: list[dict], today: date, target: int = 3) -> tuple[list[dict], list[dict]]:
    """اختر الفترات غير المغلقة حتى 3 لقراءات/فواتير العرض، وأعد قائمة ما يجب إنشاؤه.

    - تُستبعد الفترات المغلقة (current_for لا يقبلها) والفترات المستقبلية.
    - إن أصبحت المتاحة أقل من فترتين، تُنشأ فترات DEMO- شهرية أقدم/خالية من
      أي تداخل مع أي فترة موجودة حتى لا تؤثر في منطق «الفترة الحالية».
    - القيمة المعادة: (المعتمدة الأحدث أولًا، [فترات للإنشاء]).
    """
    usable = [
        p for p in periods
        if _d(p["start_date"]) <= today and p.get("status") != "closed"
    ]
    usable.sort(key=lambda p: _d(p["start_date"]), reverse=True)
    chosen = usable[:target]
    if len(chosen) >= 2:
        return chosen, []
    need = target - len(chosen)
    ranges = [(_d(p["start_date"]), _d(p["end_date"])) for p in periods]
    created: list[dict] = []
    y, m = today.year, today.month
    while len(created) < need:
        start = date(y, m, 1)
        end = date(y, m, monthrange(y, m)[1])
        overlaps = any(not (end < s or start > e) for s, e in ranges)
        if not overlaps and start <= today:
            created.append({
                "period_code": f"DEMO-{y:04d}-{m:02d}",
                "period_name": f"شهر {m:02d} تجريبي",
                "fiscal_year": y,
                "period_number": m,
                "start_date": start,
                "end_date": end,
            })
            ranges.append((start, end))
        m -= 1
        if m == 0:
            y, m = y - 1, 12
        if y < today.year - 3:
            raise DemoError("تعذّر إنشاء فترات غير متداخلة — راجع الفترات الموجودة")
    return chosen, created


def plan_meter_readings(initial, periods_newest_first: list[dict], today: date, rng) -> list[dict]:
    """خطة قراءات تراكمية متسقة لعداد واحد عبر الفترات (الأقدم أولاً).

    كل قراءة = سابقة + استهلاك واقعي بين 60 و280 ك.و.س (يتراوح ±20% بين العدادات)،
    وتُسجَّل داخل نطاق الفترة: نهاية الفترة للماضية أو اليوم للفترة الجارية.
    """
    value = Decimal(str(initial))
    plan = []
    for period in reversed(periods_newest_first):
        consumed = Decimal(str(round(rng.uniform(60, 280), 1)))
        value += consumed
        start, end = _d(period["start_date"]), _d(period["end_date"])
        recorded_day = today if start <= today <= end else end
        plan.append({
            "period_id": period["period_id"],
            "recorded_day": recorded_day,
            "value": value,
            "consumed": consumed,
        })
    return plan


# ترتيب حذف آمن للـ FK (الأبناء قبل الآباء) — كل حذف بمعرّفات صريحة فقط.
SQL_DELETE_STEPS = [
    ("notifications", "reference_id", ["invoices", "complaints", "technical_issues"],
     "إشعارات مرجعية لصفوف DEMO (دفاعيًا)"),
    ("payment_allocations", "payment_id", ["payments"], "تخصيصات دفعات DEMO"),
    ("payments", "payment_id", ["payments"], "دفعات DEMO"),
    ("ticket_status_history", "ticket_id", ["complaints", "technical_issues"],
     "سجل حالات شكاوى/مشاكل DEMO"),
    ("complaints", "complaint_id", ["complaints"], "شكاوى DEMO"),
    ("maintenance_records", "maintenance_id", ["maintenance"], "سجلات صيانة DEMO"),
    ("technical_issues", "issue_id", ["technical_issues"], "مشاكل تقنية DEMO"),
    ("invoices", "invoice_id", ["invoices"], "فواتير DEMO (أُلغيت عبر API أولًا)"),
    ("meter_readings", "reading_id", ["readings"], "قراءات DEMO"),
    ("meters", "meter_id", ["meters"], "عدادات DEMO"),
    ("subscriptions", "subscription_id", ["subscriptions"], "اشتراكات DEMO"),
    ("subscribers", "subscriber_id", ["subscribers"], "مشتركون DEMO"),
    ("distribution_boxes", "box_id", ["boxes"], "صناديق DEMO"),
    ("areas", "area_id", ["areas"], "مناطق DEMO"),
    ("billing_periods", "period_id", ["periods"], "فترات أنشأها السكربت (إن وجدت)"),
]


def build_reset_sql(state: dict) -> str:
    """ولّد demo_reset.sql: حذف معرّفي مرتّب للصفوف التي أنشأها البذر فقط.

    لا يحذف هذا الملف أي صف لم يُذكر معرّفه في اللقطة، ولا يحذف مستخدمين
    (المستخدمون يُعطَّلون عبر API فقط).
    """
    created = state.get("created", {})
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "-- ============================================================",
        "-- demo_reset.sql — يُولَّد تلقائيًا بواسطة scripts/demo_cycle.py (reset)",
        f"-- تاريخ التوليد: {generated}",
        "-- يحذف فقط الصفوف التي أنشأها بذر DEMO (معرّفات صريحة من ملف اللقطة).",
        "-- طبّقه بعد موافقة المالك «موافق» — لا يحذف أي صف لم ينشئه السكربت.",
        "-- لا يحذف أي مستخدم (التعطيل يتم عبر API قبل توليد هذا الملف).",
        "-- ============================================================",
        "BEGIN;",
        "",
    ]
    skipped_empty = True
    for table, column, keys, comment in SQL_DELETE_STEPS:
        ids: list[str] = []
        for key in keys:
            ids.extend(created.get(key) or [])
        # إزالة التكرار مع الحفاظ على الترتيب
        ids = list(dict.fromkeys(ids))
        if not ids:
            continue
        skipped_empty = False
        values = ", ".join(f"'{i}'" for i in ids)
        lines.append(f"-- {comment}")
        lines.append(f"DELETE FROM {table} WHERE {column} IN ({values});")
        lines.append("")
    if skipped_empty:
        lines.append("-- لا توجد صفوف مسجلة في اللقطة.")
    else:
        lines.append("COMMIT;")
    lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# seed
# ---------------------------------------------------------------------------

def resolve_station(client: Client) -> str:
    stations = list_items(client, "/api/v1/stations/")
    for st in stations:
        if st.get("station_code") == STATION_CODE:
            return st["station_id"]
    raise DemoError(f"لم تُعثر على محطة {STATION_CODE} عبر API")


def pick_or_create_tariff(client: Client, station_id: str) -> str:
    """اختر تعرفة نشطة تغطي الاستهلاك (شرائح مفتوحة)، وإلا أنشئ تعرفة DEMO-."""
    tariffs = [t for t in list_items(client, "/api/v1/tariffs/")
               if t.get("is_active") and t.get("station_id") in (station_id, None)]
    for tariff in tariffs:
        slabs = list_items(client, f"/api/v1/tariffs/{tariff['tariff_id']}/slabs")
        coverage = Decimal("0")
        open_top = False
        for slab in slabs:
            to = slab.get("to_kwh")
            if to is None:
                open_top = True
                break
            coverage += Decimal(str(to)) - Decimal(str(slab.get("from_kwh", 0)))
        if open_top or coverage >= Decimal("280"):
            say(f"✓ التعرفة المستخدمة: {tariff['tariff_code']}")
            return tariff["tariff_id"]
    created = client.post("/api/v1/tariffs/", {
        "station_id": station_id,
        "tariff_code": "DEMO-HOME-1",
        "tariff_name": "تعرفة منزلية تجريبية",
        "pricing_type": "tiered",
        "fixed_fee_1phase": "500",
        "fixed_fee_3phase": "800",
        "is_active": True,
    })
    tariff_id = created["tariff_id"]
    for order, frm, to, price in ((1, "0", "300", "350"), (2, "300", "1000", "550"),
                                  (3, "1000", None, "800")):
        client.post(f"/api/v1/tariffs/{tariff_id}/slabs", {
            "slab_order": order, "from_kwh": frm, "to_kwh": to, "price_per_kwh": price,
        })
    say("✓ أُنشئت تعرفة DEMO-HOME-1 بشرائح مفتوحة")
    return tariff_id


def seed(args) -> int:
    say("=== seed: بذر بيانات عرض واقعية عبر API (كتابة حية) ===")
    confirm("SEED", args.yes)

    base = os.environ.get("PSS_DEMO_BASE_URL", args.base_url)
    admin_email = get_email("PSS_DEMO_ADMIN_EMAIL", "بريد الإدمن", "test.admin@example.com")
    admin_password = get_secret("PSS_DEMO_ADMIN_PASSWORD", "كلمة سر الإدمن (لا تُطبع): ")
    # دخول المحصل مطلوب قبل أي كتابة: دفعات العرض تسحب أرقام دفتر IBB1 باسمه.
    collector_email = get_email("PSS_DEMO_COLLECTOR_EMAIL", "بريد المحصل demo_employee")
    collector_password = get_secret("PSS_DEMO_COLLECTOR_PASSWORD", "كلمة سر المحصل (لا تُطبع): ")

    admin = login(base, admin_email, admin_password, "الإدمن")
    collector = login(base, collector_email, collector_password, "المحصل")

    state_path = Path(args.state)
    if state_path.exists():
        raise DemoError(
            f"يوجد ملف لقطة سابق ({state_path.name}) — نفّذ reset أولًا لتنظيف صفوف DEMO قبل إعادة البذر"
        )
    demo_leftovers = [
        s for s in list_items(admin, "/api/v1/subscribers/")
        if str(s.get("subscriber_code", "")).startswith("DEMO-")
    ]
    if demo_leftovers:
        raise DemoError(
            f"توجد {len(demo_leftovers)} صفوف مشتركين DEMO من قبل — نفّذ reset أولًا"
        )

    station_id = resolve_station(admin)
    say(f"✓ المحطة: {STATION_CODE} ({station_id})")

    counts_before = count_tables(admin)
    say("✓ لقطة الأعداد قبل البذر")

    tariff_id = pick_or_create_tariff(admin, station_id)

    created: dict[str, list] = {
        "areas": [], "boxes": [], "subscribers": [], "subscriptions": [], "meters": [],
        "periods": [], "readings": [], "invoices": [], "payments": [], "complaints": [],
        "technical_issues": [], "maintenance": [], "users": [],
    }

    # مناطق وصناديق
    area_ids = []
    for code, name in AREAS:
        row = admin.post("/api/v1/areas/", {
            "station_id": station_id, "area_code": code, "area_name": name,
        })
        area_ids.append(row["area_id"])
        created["areas"].append(row["area_id"])
    for code, area_idx, neighborhood, street, landmark, cable in BOXES:
        row = admin.post("/api/v1/boxes/", {
            "station_id": station_id,
            "area_id": area_ids[area_idx],
            "box_code": code,
            "area_name": AREAS[area_idx][1],
            "neighborhood": neighborhood,
            "street_address": f"{street} ({landmark})",
            "cable_type": cable,
        })
        created["boxes"].append(row["box_id"])
    say(f"✓ {len(created['areas'])} مناطق و{len(created['boxes'])} صناديق")

    # مشتركون + اشتراكات + عدادات
    meter_rows: list[dict] = []
    for idx, (full_name, mobile) in enumerate(SUBSCRIBERS, start=1):
        subscriber = admin.post("/api/v1/subscribers/", {
            "station_id": station_id,
            "subscriber_code": f"DEMO-SUB-{idx:03d}",
            "full_name": full_name,
            "national_id_or_cr": f"DEMO-NID-{idx:03d}",
            "primary_mobile": mobile,
            "occupancy_type": "resident",
            "address_details": f"إب - {AREAS[idx % 2][1]} - {BOXES[idx % 4][2]}",
        })
        created["subscribers"].append(subscriber["subscriber_id"])

        subscription = admin.post("/api/v1/subscriptions/", {
            "station_id": station_id,
            "account_number": f"DEMO-ACC-{idx:03d}",
            "subscriber_id": subscriber["subscriber_id"],
            "tariff_id": tariff_id,
            "route_sequence": 900 + idx,
            "phase_type": "single",
        })
        created["subscriptions"].append(subscription["subscription_id"])

        meter = admin.post("/api/v1/meters/", {
            "station_id": station_id,
            "box_id": created["boxes"][idx % len(created["boxes"])],
            "subscription_id": subscription["subscription_id"],
            "meter_serial": f"SIM-MTR-09{idx:02d}",
            "iot_device_name": f"SIM-MTR-09{idx:02d}",
            "meter_model": "ADL300-EYNK-WIFI",
            "ct_ratio": "1",
            "security_seal_no": f"DEMO-SEAL-{idx:03d}",
            "initial_reading_kwh": str(1200 + idx * 137),
        })
        created["meters"].append(meter["meter_id"])
        meter_rows.append(meter)
    say(f"✓ {len(created['subscribers'])} مشتركين و{len(created['meters'])} عدادات مربوطة")

    # فترات فوترة: المعتمدة الحالية + إنشاء DEMO- عند النقص
    rng = random.Random()  # قرارات استهلاك واقعية غير ثابتة (لا بيانات جامدة)
    periods = list_items(admin, "/api/v1/billing-periods/")
    today = date.today()
    chosen, to_create = choose_periods(periods, today)
    for spec in to_create:
        payload = dict(spec)
        payload["station_id"] = station_id
        row = admin.post("/api/v1/billing-periods/", payload)
        created["periods"].append(row["period_id"])
        chosen.append(row)
    if len(chosen) < 2:
        raise DemoError("أقل من فترتين متاحين للقراءات — تحقّق من الفترات الموجودة")
    chosen.sort(key=lambda p: _d(p["start_date"]), reverse=True)
    reading_periods = chosen[:3]
    latest_period = reading_periods[0]
    say(f"✓ فترات القراءات: {len(reading_periods)} (الأحدث {latest_period['period_code']})")

    # قراءات تراكمية لكل عداد عبر الفترات
    readings_by_meter: dict[str, list[dict]] = {}
    for meter in meter_rows:
        meter_id = meter["meter_id"]
        plan = plan_meter_readings(
            Decimal(str(meter.get("initial_reading_kwh") or 0)), reading_periods, today, rng,
        )
        meter_readings = []
        for step in plan:
            if step["recorded_day"] == today:
                recorded_at = datetime.now(timezone.utc).isoformat()
            else:
                recorded_at = datetime(step["recorded_day"].year, step["recorded_day"].month,
                                       step["recorded_day"].day, 12, 0,
                                       tzinfo=timezone.utc).isoformat()
            reading = admin.post("/api/v1/readings/manual", {
                "meter_id": meter_id,
                "current_reading_kwh": str(step["value"]),
                "recorded_at": recorded_at,
            })
            created["readings"].append(reading["reading_id"])
            meter_readings.append(reading)
        readings_by_meter[meter_id] = meter_readings
    say(f"✓ {len(created['readings'])} قراءات تراكمية متسقة")

    # فواتير للفترة الأخيرة فقط — جزء باستحقاق ماضٍ (لمحاكاة التأخر) وجزء مستقبلي
    invoices_meta = []
    for idx, subscription_id in enumerate(created["subscriptions"]):
        meter_id = created["meters"][idx]
        reading = next(
            (r for r in readings_by_meter[meter_id] if r["period_id"] == latest_period["period_id"]),
            None,
        )
        if reading is None:
            raise DemoError(f"قراءة الفترة الأحدث غير موجودة للعداد {meter_id}")
        # جزء الفواتير باستحقاق ماضٍ (لمحاكاة التأخر — تعديل M4) والباقي مستقبلي
        due_date = (today - timedelta(days=10)) if idx % 3 == 0 \
            else (today + timedelta(days=30))
        invoice = admin.post("/api/v1/invoices/issue", {
            "subscription_id": subscription_id,
            "period_id": latest_period["period_id"],
            "reading_id": reading["reading_id"],
            "due_date": due_date.isoformat(),
        })
        created["invoices"].append(invoice["invoice_id"])
        invoices_meta.append((invoice, SUBSCRIBERS[idx][0]))
    say(f"✓ {len(created['invoices'])} فواتير صادرة للفترة الأخيرة")

    # دفعات نقدية جزئية باسم المحصل — تسحب أرقام دفتر IBB1 تلقائيًا
    for idx, (invoice, sender) in enumerate(invoices_meta):
        if idx % 2 != 0:
            continue
        total = Decimal(str(invoice["total_amount"]))
        amount = (total * Decimal("0.40")).quantize(Decimal("1"), rounding=ROUND_DOWN)
        if amount <= 0 or amount >= total:
            continue
        payment = collector.post("/api/v1/payments/cash", {
            "invoice_id": invoice["invoice_id"],
            "amount_paid": str(amount),
            "sender_name": sender,
        })
        created["payments"].append(payment["payment_id"])
    say(f"✓ {len(created['payments'])} دفعات نقدية جزئية (دفتر IBB1) — تُنظَّف مع فواتيرها في reset")

    # شكاوى بحالات مختلفة
    complaint_statuses = ["open", "in_progress", "resolved"]
    for idx, (ctype, cdesc) in enumerate(COMPLAINT_TYPES):
        complaint = admin.post("/api/v1/complaints/", {
            "station_id": station_id,
            "complaint_type": ctype,
            "description": cdesc,
            "subscriber_id": created["subscribers"][idx],
            "subscription_id": created["subscriptions"][idx],
            "meter_id": created["meters"][idx],
            "applicant_name": SUBSCRIBERS[idx][0],
            "applicant_mobile": SUBSCRIBERS[idx][1],
        })
        created["complaints"].append(complaint["complaint_id"])
        status = complaint_statuses[idx]
        if status != "open":
            admin.post(f"/api/v1/complaints/{complaint['complaint_id']}/status",
                       {"new_status": "in_progress", "note": "استُلمت الشكوى ومعالجتها"})
        if status == "resolved":
            admin.post(f"/api/v1/complaints/{complaint['complaint_id']}/status",
                       {"new_status": "resolved", "note": "تم التحقق من العداد وإغلاق الشكوى"})
    say(f"✓ {len(created['complaints'])} شكاوى بحالات مفتوحة/قيد المعالجة/مغلقة")

    # مشكلتان تقنيتان + سجل صيانة واحد مرتبط
    first_issue_id = None
    for idx, (category, severity, meter_offset) in enumerate(ISSUE_CATEGORIES):
        issue = admin.post("/api/v1/technical-issues/", {
            "meter_id": created["meters"][meter_offset],
            "issue_category": category,
            "severity_level": severity,
            "estimated_loss_kwh": "45.5" if severity == "high" else None,
        })
        created["technical_issues"].append(issue["issue_id"])
        if idx == 0:
            first_issue_id = issue["issue_id"]
            admin.post(f"/api/v1/technical-issues/{issue['issue_id']}/status",
                       {"new_status": "in_progress", "note": "فُتحت للمتابعة"})
    maintenance = admin.post("/api/v1/maintenance/", {
        "meter_id": created["meters"][0],
        "issue_id": first_issue_id,
        "action_type": "صيانة وقائية",
        "notes": "فحص وتثبيت الوصلات وتنظيف محول القياس ضمن خطة الصيانة الدورية.",
    })
    created["maintenance"].append(maintenance["maintenance_id"])
    say(f"✓ {len(created['technical_issues'])} مشكلات تقنية و{len(created['maintenance'])} سجل صيانة")

    counts_after = count_tables(admin)
    save_state(state_path, {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "base_url": base,
        "station_id": station_id,
        "counts_before": counts_before,
        "created": created,
    })
    say(f"✓ حُفظت اللقطة في {state_path}")
    print_counts(counts_before, counts_after)
    say("\nاكتمل البذر. اضغط verify للتأكد، وشغّل demo-reset.bat عند انتهاء العرض.")
    return 0


# ---------------------------------------------------------------------------
# reset
# ---------------------------------------------------------------------------

def reset(args) -> int:
    say("=== reset: تنظيف صفوف العرض DEMO ===")
    confirm("RESET", args.yes)

    state_path = Path(args.state)
    state = load_state(state_path)
    if not state:
        raise DemoError(f"لا يوجد ملف لقطة ({state_path}) — لا يمكن الحذف بلا معرّفات الصفوف")

    base = os.environ.get("PSS_DEMO_BASE_URL", args.base_url)
    if state.get("base_url") and state["base_url"] != base:
        say(f"تحذير: اللقطة من {state['base_url']} والاتصال الحالي {base} — تأكد من القاعدة الصحيحة")
    admin_email = get_email("PSS_DEMO_ADMIN_EMAIL", "بريد الإدمن", "test.admin@example.com")
    admin_password = get_secret("PSS_DEMO_ADMIN_PASSWORD", "كلمة سر الإدمن (لا تُطبع): ")
    admin = login(base, admin_email, admin_password, "الإدمن")

    created = state.get("created", {})
    invoice_ids = created.get("invoices", [])

    # فحص مسبق: النظام لا يقبل إلغاء فاتورة مدفوعة أو جزئية — تُحذفها جملة SQL
    # (كلها صفوف أنشأها السكربت). غير المدفوعة (issued/overdue مشتق) تُلغى عبر API.
    paid_or_partial, voidable, already_void = [], [], []
    for inv_id in invoice_ids:
        inv = admin.get(f"/api/v1/invoices/{inv_id}")
        status = inv.get("status")
        if status in ("paid", "partially_paid"):
            paid_or_partial.append(f"{inv.get('invoice_number', inv_id)} ({status})")
        elif status == "void":
            already_void.append(inv_id)
        else:
            voidable.append(inv_id)

    for inv_id in voidable:
        admin.post(f"/api/v1/invoices/{inv_id}/void",
                   {"void_reason": "DEMO reset — تنظيف دورة العرض"})
    say(f"✓ أُلغيت {len(voidable)} فاتورة غير مدفوعة عبر API ({len(already_void)} كانت ملغاة مسبقًا)")
    if paid_or_partial:
        say(f"• {len(paid_or_partial)} فاتورة مدفوعة/جزئية لا تقبل الإلغاء عبر API — "
            "ستحذفها جملة demo_reset.sql مع دفعاتها (صفوف أنشأها السكربت):")
        for item in paid_or_partial:
            say(f"  - {item}")

    # تعطيل أي مستخدمين تحمل بادئة DEMO- (السكربت لا ينشئ مستخدمين حاليًا — فحص دفاعي)
    disabled = 0
    for user in list_items(admin, "/api/v1/users/"):
        username = str(user.get("username", ""))
        if username.startswith("DEMO-") and user.get("status") != "disabled":
            admin.patch(f"/api/v1/users/{user['user_id']}", {"status": "disabled"})
            disabled += 1
    say(f"✓ عُطّل {disabled} مستخدم بادئة DEMO- (لا حذف للمستخدمين أبدًا)")

    sql = build_reset_sql(state)
    sql_path = Path(args.sql_path)
    sql_path.write_text(sql, encoding="utf-8")
    say(f"✓ وُلّد {sql_path}")
    say("""
الخطوات المتبقية (بعد موافقة المالك «موافق» على القائمة):
  1) طبّق demo_reset.sql على القاعدة (psql أو محرر SQL) — يحذف صفوف DEMO فقط.
  2) شغّل: python scripts/demo_cycle.py verify
     ويجب أن ترجع الأعداد للّقطة (مثلًا: 4 عداد / 3 مشترك / 32 قراءة / 5 فواتير).
ملاحظة: أرقام دفتر الإيصالات IBB1 لا تُعاد إلى ما كانت عليه (استمرار التسلسل
أصح للتدقيق) — الدفتر يستمر من الرقم التالي بعد تنظيف الدفعات.""")
    return 0


# ---------------------------------------------------------------------------
# verify
# ---------------------------------------------------------------------------

def verify(args) -> int:
    say("=== verify: عدّ الصفوف قبل/بعد ===")
    base = os.environ.get("PSS_DEMO_BASE_URL", args.base_url)
    admin_email = get_email("PSS_DEMO_ADMIN_EMAIL", "بريد الإدمن", "test.admin@example.com")
    admin_password = get_secret("PSS_DEMO_ADMIN_PASSWORD", "كلمة سر الإدمن (لا تُطبع): ")
    admin = login(base, admin_email, admin_password, "الإدمن")

    current = count_tables(admin)
    state = load_state(Path(args.state))
    if not state:
        say("لا يوجد ملف لقطة — تُعرض الأعداد الحالية فقط:")
        print_counts(current)
        return 0

    before = state["counts_before"]
    print_counts(before, current)
    counts_ok = all(before.get(k) == current.get(k) for k, _ in COUNT_TABLES)

    # حالة فواتير DEMO: محذوفة (بعد SQL) أو ملغاة/مدفوعة (بانتظار SQL) أو خطأ
    invoice_ids = (state.get("created") or {}).get("invoices", [])
    missing = voided = pending_sql = non_void = 0
    for inv_id in invoice_ids:
        try:
            inv = admin.get(f"/api/v1/invoices/{inv_id}")
        except DemoError as exc:
            if "404" in str(exc):
                missing += 1
                continue
            raise
        status = inv.get("status")
        if status == "void":
            voided += 1
        elif status in ("paid", "partially_paid"):
            pending_sql += 1  # لا تقبل الإلغاء عبر API — حذفها من demo_reset.sql
        else:
            non_void += 1
    if invoice_ids:
        if non_void:
            say(f"✗ فواتير DEMO غير ملغاة: {non_void} — نفّذ reset (خطوة API) أولًا")
        elif missing == len(invoice_ids):
            say(f"✓ كل فواتير DEMO المحذوفة ({missing}) — التنظيف مكتمل")
        else:
            say(f"• فواتير DEMO: {voided} ملغاة عبر API · {pending_sql} مدفوعة/جزئية · "
                f"{missing} محذوفة — طبّق demo_reset.sql ثم أعد verify")

    ok = counts_ok and non_void == 0
    say("✓ verify ناجح" if ok else "✗ verify فشل")
    return 0 if ok else 1


# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="demo_cycle.py",
        description="دورة العرض الحي: seed | reset | verify (كتابة عبر API فقط)",
    )
    parser.add_argument("command", choices=["seed", "reset", "verify"])
    parser.add_argument("--base-url", default=DEFAULT_BASE,
                        help="عنوان الباكند (افتراضي %(default)s)")
    parser.add_argument("--state", default=str(DEFAULT_STATE),
                        help="مسار ملف اللقطة (افتراضي %(default)s)")
    parser.add_argument("--sql-path", default=str(DEFAULT_SQL),
                        help="مسار ملف SQL المولّد في reset (افتراضي %(default)s)")
    parser.add_argument("--yes", action="store_true",
                        help="تخطي سؤال التأكيد (استخدمه فقط بعد موافقة المالك)")
    args = parser.parse_args(argv)
    try:
        if args.command == "seed":
            return seed(args)
        if args.command == "reset":
            return reset(args)
        return verify(args)
    except DemoError as exc:
        say(f"\nخطأ: {exc}")
        return 2
    except KeyboardInterrupt:
        say("\nأُلغيت العملية")
        return 130


if __name__ == "__main__":
    sys.exit(main())
