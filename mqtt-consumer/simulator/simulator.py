"""محاكي العدادات: يرسل قراءات اختبار موسومة بوضوح (test:true، device SIM-*، batch SIM-*).

الأوامر (كل سيناريو بأمر واضح):
  python -m simulator.simulator normal      --dry-run     # قراءة عادية لأربعة عدادات
  python -m simulator.simulator duplicate                 # رسالة مكررة (نفس القيمة ونفس الوقت)
  python -m simulator.simulator late                      # رسالة متأخرة بتوقيت أقدم
  python -m simulator.simulator unknown                   # جهاز غير معروف
  python -m simulator.simulator corrupt                   # رسالة تالفة وناقصة
  python -m simulator.simulator regression --device SIM-MTR-0003   # قراءة أقل من السابقة
  python -m simulator.simulator silent                    # لا يرسل شيئًا (للتحقق من الصمت)
  python -m simulator.simulator stream --count 20 --interval 3     # بث متواصل للعرض
القيم التراكمية تُحفظ في sim_state.json وتتقدم فقط عند النشر الفعلي (لا --dry-run).
"""
import argparse
import json
import os
import random
import sys
import time
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

TEST_SERIAL_PREFIX = "SIM-"
DEVICES = ["SIM-MTR-0001", "SIM-MTR-0002", "SIM-MTR-0003", "SIM-MTR-FEED-01"]
# آخر قراءات معروفة في القاعدة بعد سيناريوهات G4 (MTR-0003 آخر قراءة 150 استثنائية).
DEFAULT_BASE = {"SIM-MTR-0001": "350", "SIM-MTR-0002": "450", "SIM-MTR-0003": "150", "SIM-MTR-FEED-01": "0"}
STATE_FILE = Path(os.getenv("SIM_STATE_FILE", Path(__file__).with_name("sim_state.json")))


def load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {"energy": dict(DEFAULT_BASE), "batch": "SIM-" + datetime.now(tz=timezone.utc).strftime("%Y%m%d-%H%M%S")}


def save_state(state: dict) -> None:
    STATE_FILE.write_text(json.dumps(state, indent=1), encoding="utf-8")


def build_test_reading(serial: str, energy_kwh: Decimal, rssi: int | None = None, batch: str = "SIM-UNIT", ts: datetime | None = None) -> dict:
    return {
        "device_id": serial,
        "energy_kwh": str(energy_kwh),
        "voltage": str(Decimal("230") + Decimal(random.randint(-50, 50)) / Decimal("10")),
        "current": str(Decimal(random.randint(10, 200)) / Decimal("10")),
        "power_factor": str(Decimal(random.randint(90, 99)) / Decimal("100")),
        "rssi": rssi if rssi is not None else -random.randint(40, 85),
        "ts": (ts or datetime.now(tz=timezone.utc)).isoformat(),
        "test": True,
        "batch": batch,
    }


def next_energy(previous: Decimal, max_step: Decimal = Decimal("5")) -> Decimal:
    return previous + (Decimal(random.randint(1, 100)) / Decimal("100")) * max_step / Decimal("5") + Decimal("0.5")


def topic_for(serial: str) -> str:
    pattern = os.getenv("MQTT_TOPIC_READINGS", "meters/+/readings")
    return pattern.replace("+", serial)


class Publisher:
    def __init__(self, dry_run: bool):
        self.dry_run = dry_run
        self.client = None
        if not dry_run:
            import paho.mqtt.client as mqtt
            try:
                self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1, client_id="pss-meter-simulator")
            except AttributeError:
                self.client = mqtt.Client(client_id="pss-meter-simulator")
            if os.getenv("MQTT_USERNAME"):
                self.client.username_pw_set(os.environ["MQTT_USERNAME"], os.getenv("MQTT_PASSWORD", ""))
            self.client.connect(os.getenv("MQTT_BROKER_HOST", "localhost"), int(os.getenv("MQTT_BROKER_PORT", "1883")), keepalive=60)
            self.client.loop_start()

    def send(self, topic: str, payload) -> None:
        body = payload if isinstance(payload, (bytes, str)) else json.dumps(payload)
        if self.dry_run:
            print(f"[dry-run] {topic} {body if isinstance(body, str) else body.decode('utf-8', 'replace')}")
        else:
            info = self.client.publish(topic, body, qos=1)
            info.wait_for_publish(timeout=5)
            print(f"published {topic}")

    def close(self) -> None:
        if self.client:
            self.client.loop_stop(); self.client.disconnect()


def run(args) -> None:
    state = load_state()
    pub = Publisher(args.dry_run)
    energy = {k: Decimal(v) for k, v in state["energy"].items()}
    batch = state["batch"]
    advance = not args.dry_run

    def step(serial: str) -> dict:
        energy[serial] = next_energy(energy[serial])
        return build_test_reading(serial, energy[serial].quantize(Decimal("0.01")), batch=batch)

    sc = args.scenario
    if sc == "normal":
        for d in DEVICES:
            p = step(d); pub.send(topic_for(d), p)
    elif sc == "duplicate":
        d = args.device
        p = step(d); pub.send(topic_for(d), p); pub.send(topic_for(d), p)
    elif sc == "late":
        d = args.device
        p = step(d); p["ts"] = (datetime.now(tz=timezone.utc) - timedelta(minutes=30)).isoformat()
        energy[d] -= Decimal("0")  # قيمة أكبر بتوقيت أقدم
        pub.send(topic_for(d), p)
    elif sc == "unknown":
        pub.send(topic_for("SIM-UNKNOWN-9999"), build_test_reading("SIM-UNKNOWN-9999", Decimal("10"), batch=batch))
    elif sc == "corrupt":
        d = args.device
        pub.send(topic_for(d), b"{not json")
        pub.send(topic_for(d), json.dumps({"device_id": d, "test": True, "batch": batch}))     # ناقصة: لا energy_kwh
        pub.send(topic_for(d), json.dumps({"energy_kwh": "5", "test": True, "batch": batch}))  # ناقصة: لا جهاز
    elif sc == "regression":
        d = args.device
        low = energy[d] - Decimal("10")
        pub.send(topic_for(d), build_test_reading(d, low.quantize(Decimal("0.01")), batch=batch))
        advance = False  # لا نخفض الأساس في الحالة المحفوظة
    elif sc == "silent":
        print("لا شيء يُرسل: العداد سيصبح صامتًا بعد ALERT_SILENT_MINUTES")
        advance = False
    elif sc == "stream":
        for i in range(args.count):
            d = DEVICES[i % len(DEVICES)]
            pub.send(topic_for(d), step(d)); time.sleep(args.interval)
    pub.close()
    if advance:
        state["energy"] = {k: str(v) for k, v in energy.items()}
        save_state(state)


def main() -> None:
    ap = argparse.ArgumentParser(description="PSS meter simulator (test readings only)")
    ap.add_argument("scenario", choices=["normal", "duplicate", "late", "unknown", "corrupt", "regression", "silent", "stream"])
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--device", default="SIM-MTR-0001")
    ap.add_argument("--count", type=int, default=20)
    ap.add_argument("--interval", type=float, default=3.0)
    run(ap.parse_args())


if __name__ == "__main__":
    main()
