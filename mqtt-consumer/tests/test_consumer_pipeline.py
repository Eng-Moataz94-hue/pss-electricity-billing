import json
import sys
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from consumer.messages import ParseError  # noqa: E402
from consumer.parsers import parse_reading_message  # noqa: E402
from consumer.pipeline import process_message  # noqa: E402
from consumer.validators import MeterInfo, compute_consumed_kwh, validate_reading  # noqa: E402
from simulator.simulator import build_test_reading  # noqa: E402

STATION_ID = uuid.uuid4()
METER_ID = uuid.uuid4()
PERIOD_ID = uuid.uuid4()
NOW = datetime.now(tz=timezone.utc)


class FakeWriter:
    def __init__(self, meter=None, last=None, period_id=PERIOD_ID):
        self.meter = meter
        self.last = last
        self.period_id = period_id
        self.written = []

    def find_meter(self, device_key):
        return self.meter

    def last_reading(self, meter_id):
        return self.last

    def current_period_id(self, station_id, at):
        return self.period_id

    def write_reading(self, record, rssi):
        self.written.append((record, rssi))


def make_meter(ct_ratio="1"):
    return MeterInfo(meter_id=METER_ID, station_id=STATION_ID,
                     ct_ratio=Decimal(ct_ratio), is_feeder_meter=False)


def payload(**overrides):
    data = {
        "device_id": "MTR-1001",
        "energy_kwh": "1200.5",
        "voltage": "230.4",
        "current": "12.5",
        "power_factor": "0.97",
        "rssi": -61,
        "ts": NOW.isoformat(),
    }
    data.update(overrides)
    return json.dumps(data).encode("utf-8")


def test_parse_valid_payload():
    reading = parse_reading_message("pss/meters/MTR-1001/reading", payload())
    assert reading.device_key == "MTR-1001"
    assert reading.energy_kwh == Decimal("1200.5")
    assert reading.rssi == -61
    assert reading.recorded_at is not None


def test_parse_rejects_bad_json():
    with pytest.raises(ParseError):
        parse_reading_message("t", b"not json")


def test_parse_rejects_missing_device():
    with pytest.raises(ParseError):
        parse_reading_message("t", json.dumps({"energy_kwh": "10"}).encode())


def test_parse_rejects_non_numeric_energy():
    with pytest.raises(ParseError):
        parse_reading_message("t", payload(energy_kwh="abc"))


def test_parse_field_map_override():
    body = json.dumps({"dev": "MTR-9", "kwh": "55", "ts": NOW.isoformat()}).encode()
    reading = parse_reading_message("t", body, field_map={"device_key": "dev", "energy_kwh": "kwh"})
    assert reading.device_key == "MTR-9"
    assert reading.energy_kwh == Decimal("55")


def test_pipeline_stores_valid_reading():
    writer = FakeWriter(meter=make_meter(), last=(Decimal("1100"), NOW - timedelta(minutes=2)))
    outcome = process_message("t", payload(), writer)
    assert outcome.status == "stored"
    record, rssi = writer.written[0]
    assert record.previous_reading_kwh == Decimal("1100")
    assert record.consumed_kwh == Decimal("1200.5") - Decimal("1100")
    assert record.reading_source == "mqtt"
    assert record.is_exceptional is False
    assert rssi == -61


def test_pipeline_consumed_respects_ct_ratio():
    writer = FakeWriter(meter=make_meter(ct_ratio="40"), last=(Decimal("1100"), NOW - timedelta(minutes=2)))
    outcome = process_message("t", payload(), writer)
    assert outcome.status == "stored"
    record, _ = writer.written[0]
    assert record.consumed_kwh == (Decimal("1200.5") - Decimal("1100")) * Decimal("40")


def test_pipeline_rejects_unknown_meter():
    writer = FakeWriter(meter=None)
    outcome = process_message("t", payload(), writer)
    assert outcome.status == "rejected"
    assert "unknown_meter" in outcome.reasons
    assert writer.written == []


def test_pipeline_rejects_negative():
    writer = FakeWriter(meter=make_meter())
    outcome = process_message("t", payload(energy_kwh="-5"), writer)
    assert outcome.status == "rejected"
    assert "negative_reading" in outcome.reasons


def test_pipeline_flags_reading_below_previous_as_exceptional():
    writer = FakeWriter(meter=make_meter(), last=(Decimal("5000"), NOW - timedelta(minutes=2)))
    outcome = process_message("t", payload(energy_kwh="1200.5"), writer)
    assert outcome.status == "stored"
    record, _ = writer.written[0]
    assert record.is_exceptional is True
    assert "reading_below_previous" in record.exception_reason
    assert record.consumed_kwh == Decimal("0")


def test_pipeline_skips_duplicate():
    previous_at = NOW
    writer = FakeWriter(meter=make_meter(), last=(Decimal("1200.5"), previous_at))
    outcome = process_message("t", payload(ts=previous_at.isoformat()), writer)
    assert outcome.status == "skipped_duplicate"
    assert writer.written == []


def test_pipeline_quarantines_when_no_open_period():
    writer = FakeWriter(meter=make_meter(), period_id=None)
    outcome = process_message("t", payload(), writer)
    assert outcome.status == "quarantined"
    assert "no_open_billing_period" in outcome.reasons
    assert writer.written == []


def test_pipeline_rejects_future_timestamp():
    future = (NOW + timedelta(hours=2)).isoformat()
    writer = FakeWriter(meter=make_meter())
    outcome = process_message("t", payload(ts=future), writer)
    assert outcome.status == "rejected"
    assert "timestamp_in_future" in outcome.reasons


def test_pipeline_rejects_malformed_message_without_raising():
    writer = FakeWriter(meter=make_meter())
    outcome = process_message("t", b"\x00\xff garbage", writer)
    assert outcome.status == "rejected"


def test_first_reading_uses_initial_reading_as_baseline():
    # The live schema has previous_reading_kwh NOT NULL; a first-ever reading
    # falls back to the meter's initial_reading_kwh (live run 2026-12-06).
    writer = FakeWriter(meter=make_meter(), last=None)
    outcome = process_message("t", payload(), writer)
    assert outcome.status == "stored"
    record, _ = writer.written[0]
    assert record.previous_reading_kwh == Decimal("0")
    assert record.consumed_kwh == Decimal("1200.5")
    assert record.is_exceptional is False


def test_validator_duplicate_requires_same_timestamp():
    reading = parse_reading_message("t", payload())
    result = validate_reading(reading, make_meter(), Decimal("1200.5"), NOW - timedelta(minutes=5))
    assert result.accepted and not result.duplicate


def test_compute_consumed_rollover_returns_zero():
    assert compute_consumed_kwh(Decimal("10"), Decimal("999"), Decimal("1")) == Decimal("0")


def test_simulator_payload_is_parseable_and_labelled():
    body = build_test_reading("SIM-0001", Decimal("1000"))
    assert body["test"] is True
    assert body["device_id"].startswith("SIM-")
    reading = parse_reading_message("t", json.dumps(body).encode())
    assert reading.device_key == "SIM-0001"
    assert reading.energy_kwh == Decimal("1000")


# ---- اليوم 5: التأخر، دفعات المحاكي، وخطاف الإنذارات ----
def test_out_of_order_message_rejected():
    last = (Decimal("100"), NOW)
    older = (NOW - timedelta(minutes=30)).isoformat()
    w = FakeWriter(meter=make_meter(), last=last)
    out = process_message("t", payload(energy_kwh="105", ts=older), w)
    assert out.status == "rejected" and out.reasons == ["out_of_order"] and w.written == []


def test_simulator_batch_code_only_for_sim_batches():
    w = FakeWriter(meter=make_meter(), last=(Decimal("100"), NOW - timedelta(minutes=5)))
    assert process_message("t", payload(energy_kwh="105", test=True, batch="SIM-X1"), w).status == "stored"
    assert w.written[0][0].batch_code == "SIM-X1"
    w2 = FakeWriter(meter=make_meter(), last=(Decimal("100"), NOW - timedelta(minutes=5)))
    process_message("t", payload(energy_kwh="105", batch="SIM-X1"), w2)  # بلا test:true
    assert w2.written[0][0].batch_code is None
    w3 = FakeWriter(meter=make_meter(), last=(Decimal("100"), NOW - timedelta(minutes=5)))
    process_message("t", payload(energy_kwh="105", test=True, batch="REAL-1"), w3)  # بلا بادئة SIM-
    assert w3.written[0][0].batch_code is None


def test_alert_hook_called_after_store_and_failure_does_not_lose_reading():
    calls = []
    w = FakeWriter(meter=make_meter(), last=(Decimal("200"), NOW - timedelta(minutes=5)))
    def hook(**kw):
        calls.append(kw); return [{"alert_type": "reading_regression"}]
    out = process_message("t", payload(energy_kwh="150"), w, alert_hook=hook)
    assert out.status == "stored" and out.reasons == ["alert:reading_regression"]
    assert calls[0]["previous"] == Decimal("200") and calls[0]["current"] == Decimal("150")
    w2 = FakeWriter(meter=make_meter(), last=(Decimal("200"), NOW - timedelta(minutes=5)))
    def boom(**kw): raise RuntimeError("x")
    assert process_message("t", payload(energy_kwh="150"), w2, alert_hook=boom).status == "stored"
    assert len(w2.written) == 1


def test_config_reads_mqtt_credentials_and_topic_from_env():
    from consumer.config import ConsumerConfig
    c = ConsumerConfig.from_env({"MQTT_USERNAME": "u", "MQTT_PASSWORD": "p", "MQTT_TOPIC_READINGS": "meters/+/readings"})
    assert (c.username, c.password, c.topic_pattern) == ("u", "p", "meters/+/readings")



@pytest.mark.parametrize("value", ["NaN", "Infinity", "-Infinity"])
def test_parser_rejects_non_finite_energy(value):
    with pytest.raises(ParseError):
        parse_reading_message("t", payload(energy_kwh=value))


@pytest.mark.parametrize("timestamp", [float("inf"), 1e100])
def test_parser_rejects_out_of_range_epoch_timestamp(timestamp):
    with pytest.raises(ParseError):
        parse_reading_message("t", payload(ts=timestamp))
