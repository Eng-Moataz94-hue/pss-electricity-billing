"""تشغيل المستهلك: python -m consumer [--dry-run] [--max-messages N] [--no-silent-check]

--dry-run: يستقبل ويتحقق ويقرأ من القاعدة (SELECT فقط) ثم يطبع ما كان سيكتبه دون كتابة.
المتغيرات من البيئة (أو ملف .env في جذر المشروع، دون طباعة أي قيمة):
DATABASE_URL, MQTT_BROKER_HOST/PORT, MQTT_USERNAME/PASSWORD, MQTT_TOPIC_READINGS, MQTT_FIELD_MAP_FILE.
"""
import argparse
import json
import logging
import os
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))  # لاستخدام app.services.alert_rules

from consumer.config import ConsumerConfig  # noqa: E402
from consumer.pipeline import process_message  # noqa: E402
from consumer.writers import DBWriter  # noqa: E402

logger = logging.getLogger("pss.consumer")
REJECT_LOG = Path(os.getenv("CONSUMER_REJECT_LOG", str(ROOT / "mqtt-consumer" / "logs" / "consumer-events.jsonl")))


def load_env_file(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


class DryRunWriter(DBWriter):
    """يقرأ من القاعدة ولا يكتب. يحتفظ بذاكرة محلية للقراءات المعلنة ليُظهر منطق التكرار والتراجع."""

    def __init__(self, db):
        super().__init__(db)
        self.shadow = {}
        self.would_write = []

    def last_reading(self, meter_id):
        return self.shadow.get(meter_id) or super().last_reading(meter_id)

    def write_reading(self, record, rssi):
        self.shadow[record.meter_id] = (record.current_reading_kwh, record.recorded_at)
        self.would_write.append(record)
        print(f"[dry-run] WOULD WRITE meter_readings: {record.serial} prev={record.previous_reading_kwh} "
              f"cur={record.current_reading_kwh} consumed={record.consumed_kwh} exceptional={record.is_exceptional} "
              f"batch={record.batch_code} at={record.recorded_at.isoformat()}")
        return None


def log_event(topic: str, outcome, payload: bytes) -> None:
    REJECT_LOG.parent.mkdir(parents=True, exist_ok=True)
    try:
        text = payload.decode("utf-8")[:500]
    except UnicodeDecodeError:
        text = "<binary>"
    rec = {"at": datetime.now(tz=timezone.utc).isoformat(), "topic": topic, "status": outcome.status,
           "reasons": outcome.reasons, "payload": text}
    with REJECT_LOG.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--max-messages", type=int, default=0)
    ap.add_argument("--no-silent-check", action="store_true")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    load_env_file(ROOT / ".env")
    if not os.getenv("DATABASE_URL"):
        print("DATABASE_URL غير مضبوط"); return 2
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    engine = create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True)
    Session = sessionmaker(bind=engine)
    session = Session()
    writer = DryRunWriter(session) if args.dry_run else DBWriter(session)
    from app.services.alert_rules import AlertConfig, AlertEngine
    alerts = AlertEngine(session, AlertConfig.from_env(), dry_run=args.dry_run)
    config = ConsumerConfig.from_env()

    def hook(*, meter, reading_id, previous, current, consumed, serial):
        out = alerts.on_reading(meter_id=meter.meter_id, station_id=meter.station_id, reading_id=reading_id,
                                previous=previous, current=current, consumed=consumed, serial=serial)
        for a in out:
            print(f"[alert{' (dry-run)' if args.dry_run else ''}] {a['severity']} {a['alert_type']}: {a['message']}")
        return out

    counter = {"n": 0}
    stop = threading.Event()

    def on_message(topic, payload):
        try:
            outcome = process_message(topic, payload, writer, adapter_name=config.adapter, field_map=config.field_map,
                                      future_tolerance_seconds=config.future_tolerance_seconds, alert_hook=hook)
        except Exception:
            session.rollback()  # رسالة فاشلة لا تسمّم المعاملات اللاحقة
            raise
        print(f"[{outcome.status}] {topic} {outcome.reasons}")
        if outcome.status != "stored":
            log_event(topic, outcome, payload)
        counter["n"] += 1
        if args.max_messages and counter["n"] >= args.max_messages:
            stop.set()

    if not args.no_silent_check and not args.dry_run:
        def silent_loop():
            silent_session = Session()  # جلسة مستقلة: الجلسات غير آمنة بين الخيوط
            silent_alerts = AlertEngine(silent_session, AlertConfig.from_env())
            while not stop.is_set():
                try:
                    for a in silent_alerts.check_silent():
                        print(f"[alert] {a['severity']} {a['alert_type']}: {a['message']}")
                except Exception:
                    logger.exception("silent check failed")
                    silent_session.rollback()
                stop.wait(60)
        threading.Thread(target=silent_loop, daemon=True).start()

    import paho.mqtt.client as mqtt
    from consumer.client import _make_client
    client = _make_client(config, on_message)
    client.connect(config.broker_host, config.broker_port, keepalive=config.keepalive_seconds)
    client.loop_start()
    try:
        while not stop.is_set():
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    client.loop_stop(); client.disconnect()
    print(f"stopped after {counter['n']} messages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
