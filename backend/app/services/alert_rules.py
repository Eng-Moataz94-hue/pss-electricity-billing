"""طبقة الإنذارات التلقائية (5-D) والإشعارات الداخلية (5-E).

الدوال الخالصة (rule_*) بلا قاعدة بيانات وتُختبر وحدةً. AlertEngine ينفذ SQL معلَّمًا
على اتصال/جلسة SQLAlchemy ويُستدعى من خط معالجة المستهلك بعد كل قراءة محفوظة،
ومن مهمة العدادات الصامتة. الحدود من ALERT_* في البيئة لا من ثوابت متناثرة.
"""
import hashlib
import json
import os
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import text

ALERT_REGRESSION = "reading_regression"
ALERT_SPIKE = "consumption_spike"
ALERT_SILENT = "meter_silent"


@dataclass
class AlertConfig:
    spike_factor: Decimal = Decimal("5")        # ALERT_SPIKE_FACTOR
    spike_min_history: int = 3                  # ALERT_SPIKE_MIN_HISTORY
    spike_enabled: bool = True                  # ALERT_SPIKE_ENABLED
    silent_minutes: int = 15                    # ALERT_SILENT_MINUTES

    @staticmethod
    def from_env(env=None) -> "AlertConfig":
        env = os.environ if env is None else env
        return AlertConfig(
            spike_factor=Decimal(env.get("ALERT_SPIKE_FACTOR", "5")),
            spike_min_history=int(env.get("ALERT_SPIKE_MIN_HISTORY", "3")),
            spike_enabled=env.get("ALERT_SPIKE_ENABLED", "true").lower() != "false",
            silent_minutes=int(env.get("ALERT_SILENT_MINUTES", "15")),
        )


def rule_reading_regression(previous: Decimal | None, current: Decimal) -> bool:
    """القراءة الحالية أقل من السابقة (مشتبه تلاعب أو استبدال عداد)."""
    return previous is not None and current < previous


def rule_consumption_spike(consumed: Decimal, history: list, factor: Decimal, min_history: int) -> bool:
    """الاستهلاك أكبر من factor أضعاف متوسط السجل. لا حكم دون سجل كافٍ أو متوسط صفري."""
    if len(history) < min_history:
        return False
    avg = sum(history, Decimal("0")) / Decimal(len(history))
    if avg <= 0:
        return False
    return consumed > avg * factor


def rule_meter_silent(last_seen_at: datetime | None, now: datetime, minutes: int) -> bool:
    """صامت فقط إن سبق أن أرسل ثم انقطع. عداد لم يُرسل أبدًا لا يُنذَر (غير متصل بعد)."""
    if last_seen_at is None:
        return False
    if last_seen_at.tzinfo is None:
        last_seen_at = last_seen_at.replace(tzinfo=timezone.utc)
    return now - last_seen_at > timedelta(minutes=minutes)


class AlertEngine:
    def __init__(self, db, config: AlertConfig | None = None, dry_run: bool = False):
        self.db = db
        self.config = config or AlertConfig.from_env()
        self.dry_run = dry_run

    # ---- تقييم قراءة محفوظة ----
    def on_reading(self, *, meter_id, station_id, reading_id, previous, current, consumed, serial: str) -> list:
        created = []
        if rule_reading_regression(previous, current):
            msg = f"تراجع في قراءة العداد {serial}: من {previous} إلى {current} kWh (مشتبه تلاعب أو استبدال عداد)"
            a = self._create(meter_id, station_id, reading_id, ALERT_REGRESSION, "high", msg)
            if a:
                created.append(a)
        elif self.config.spike_enabled:
            history = self._history(meter_id, reading_id)
            if rule_consumption_spike(Decimal(str(consumed)), history, self.config.spike_factor, self.config.spike_min_history):
                msg = (f"قفزة استهلاك في العداد {serial}: {consumed} kWh أكبر من {self.config.spike_factor} "
                       f"أضعاف المتوسط ({sum(history, Decimal('0')) / len(history):.2f})")
                a = self._create(meter_id, station_id, reading_id, ALERT_SPIKE, "medium", msg)
                if a:
                    created.append(a)
        return created

    def _history(self, meter_id, exclude_reading_id) -> list:
        rows = self.db.execute(text(
            "SELECT consumed_kwh FROM meter_readings WHERE meter_id = :m AND COALESCE(is_exceptional, FALSE) = FALSE "
            "AND reading_id <> :r AND consumed_kwh > 0 ORDER BY recorded_at DESC LIMIT 20"),
            {"m": meter_id, "r": exclude_reading_id}).all()
        return [Decimal(str(r[0])) for r in rows]

    # ---- العدادات الصامتة ----
    def check_silent(self, now: datetime | None = None) -> list:
        now = now or datetime.now(tz=timezone.utc)
        created = []
        rows = self.db.execute(text(
            "SELECT meter_id, station_id, meter_serial, last_seen_at FROM meters "
            "WHERE last_seen_at IS NOT NULL AND COALESCE(is_feeder_meter, FALSE) = FALSE")).mappings().all()
        for r in rows:
            if rule_meter_silent(r["last_seen_at"], now, self.config.silent_minutes):
                msg = f"العداد {r['meter_serial']} صامت: لا رسائل منذ أكثر من {self.config.silent_minutes} دقيقة"
                a = self._create(r["meter_id"], r["station_id"], None, ALERT_SILENT, "medium", msg)
                if a:
                    created.append(a)
        return created

    # ---- إنشاء مع منع التكرار + إشعارات ----
    def _create(self, meter_id, station_id, reading_id, alert_type, severity, message):
        open_exists = self.db.execute(text(
            "SELECT 1 FROM alerts WHERE meter_id = :m AND alert_type = :t AND COALESCE(is_resolved, FALSE) = FALSE LIMIT 1"),
            {"m": meter_id, "t": alert_type}).first()
        if open_exists:
            return None  # 5-D2: لا إنذار مفتوح ثانٍ لنفس العداد والنوع
        if self.dry_run:
            return {"alert_type": alert_type, "severity": severity, "message": message, "dry_run": True}
        row = self.db.execute(text(
            "INSERT INTO alerts (station_id, meter_id, reading_id, alert_type, severity, message, is_resolved, created_at) "
            "VALUES (:s, :m, :r, :t, :sev, :msg, FALSE, :now) RETURNING alert_id"),
            {"s": station_id, "m": meter_id, "r": reading_id, "t": alert_type, "sev": severity,
             "msg": message, "now": datetime.now(tz=timezone.utc)}).first()
        alert_id = row[0]
        if alert_type == ALERT_REGRESSION:
            # G7b-4: سجل التلاعب — صف دفتر بسلسلة هاش ضمن نفس معاملة الإنذار.
            prev = self.db.execute(text(
                "SELECT current_hash FROM tamper_audit_ledger WHERE station_id = :s "
                "ORDER BY ledger_id DESC LIMIT 1"), {"s": station_id}).first()
            previous_hash = prev[0] if prev else "0" * 64  # العمود إلزامي: بصمة التكوين للصف الأول
            snapshot = json.dumps({
                "alert_id": str(alert_id), "alert_type": alert_type, "meter_id": str(meter_id),
                "reading_id": str(reading_id) if reading_id else None, "message": message,
                "at": datetime.now(tz=timezone.utc).isoformat(),
            }, ensure_ascii=False)
            current_hash = hashlib.sha256(
                ((previous_hash or "") + "|" + snapshot).encode("utf-8")).hexdigest()
            # actor/checker إلزاميان حيًا: صفوف التنبيه تُسجَّل بفاعل النظام (أول مدير نظام).
            sys_actor = self.db.execute(text(
                "SELECT user_id FROM users WHERE is_super_admin = TRUE "
                "AND COALESCE(status, 'active') = 'active' ORDER BY created_at NULLS LAST LIMIT 1")).first()
            actor_id = sys_actor[0] if sys_actor else None
            self.db.execute(text(
                "INSERT INTO tamper_audit_ledger (station_id, actor_user_id, checker_user_id, "
                "entity_name, entity_id, action_type, payload_snapshot, previous_hash, current_hash, created_at) "
                "VALUES (:s, :a, :a, 'alert', :e, 'tamper_alert', CAST(:p AS jsonb), :ph, :ch, :now)"),
                {"s": station_id, "a": actor_id, "e": alert_id, "p": snapshot, "ph": previous_hash,
                 "ch": current_hash, "now": datetime.now(tz=timezone.utc)})
        self.notify_station_managers(station_id, alert_id, f"إنذار جديد: {alert_type}", message)
        self.db.commit()
        return {"alert_id": alert_id, "alert_type": alert_type, "severity": severity, "message": message}

    def manager_user_ids(self, station_id) -> list:
        """مستخدمو المحطة (user_stations) الذين يملكون alerts.manage؛ وإن لم يوجد أحد فمديرو النظام."""
        rows = self.db.execute(text(
            "SELECT DISTINCT us.user_id FROM user_stations us "
            "JOIN user_roles ur ON ur.user_id = us.user_id "
            "JOIN role_permissions rp ON rp.role_id = ur.role_id "
            "JOIN permissions p ON p.permission_id = rp.permission_id "
            "WHERE us.station_id = :s AND us.can_access = TRUE AND p.permission_code = 'alerts.manage'"),
            {"s": station_id}).all()
        ids = [r[0] for r in rows]
        if not ids:
            ids = [r[0] for r in self.db.execute(text(
                "SELECT user_id FROM users WHERE is_super_admin = TRUE AND COALESCE(status, 'active') = 'active'")).all()]
        return ids

    def notify_station_managers(self, station_id, alert_id, title, body) -> int:
        n = 0
        for uid in self.manager_user_ids(station_id):
            if self.notify(uid, station_id, title, body, "alert", alert_id):
                n += 1
        return n

    def notify(self, user_id, station_id, title, body, reference_type, reference_id) -> bool:
        """5-E4: لا إشعار مكرر لنفس (المستخدم، النوع، المرجع)."""
        dup = self.db.execute(text(
            "SELECT 1 FROM notifications WHERE user_id = :u AND reference_type = :rt AND reference_id = :ri LIMIT 1"),
            {"u": user_id, "rt": reference_type, "ri": reference_id}).first()
        if dup:
            return False
        self.db.execute(text(
            "INSERT INTO notifications (station_id, user_id, channel, title, body, reference_type, reference_id, is_read, sent_at) "
            "VALUES (:s, :u, 'in_app', :t, :b, :rt, :ri, FALSE, :now)"),
            {"s": station_id, "u": user_id, "t": title, "b": body, "rt": reference_type, "ri": reference_id,
             "now": datetime.now(tz=timezone.utc)})
        return True
