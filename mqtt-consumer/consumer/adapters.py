"""Adapters turn a raw MQTT payload into a RawReading.

The real Acrel message layout is not confirmed with the supplier yet, so the
adapter is swappable and its field keys are configurable (see config.field_map).
Register new model adapters in ADAPTERS instead of editing the pipeline.
"""
import json
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

from consumer.messages import ParseError, RawReading

# Default key names inside the JSON payload; every one can be overridden
# through the field_map passed to the adapter.
DEFAULT_FIELD_MAP = {
    "device_key": "device_id",
    "energy_kwh": "energy_kwh",
    "recorded_at": "ts",
    "voltage": "voltage",
    "current": "current",
    "power_factor": "power_factor",
    "rssi": "rssi",
    "prestate_word": "prestate",
}


def _decimal(value, field_name: str) -> Decimal | None:
    if value is None:
        return None
    try:
        parsed = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ParseError(f"field {field_name} is not numeric") from exc
    if not parsed.is_finite():
        raise ParseError(f"field {field_name} must be finite")
    return parsed


def _timestamp(value) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        # epoch seconds; malformed/extreme values must be rejected as payload errors.
        try:
            return datetime.fromtimestamp(value, tz=timezone.utc)
        except (OverflowError, OSError, ValueError) as exc:
            raise ParseError("field recorded_at is outside the supported timestamp range") from exc
    if isinstance(value, str):
        text = value.strip()
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        try:
            parsed = datetime.fromisoformat(text)
        except ValueError as exc:
            raise ParseError("field recorded_at is not a valid timestamp") from exc
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed
    raise ParseError("field recorded_at has an unsupported type")


class AcrelJSONAdapter:
    """Default adapter: JSON object with configurable keys (Acrel layout pending)."""

    name = "acrel-json"

    def __init__(self, field_map: dict | None = None):
        self.map = dict(DEFAULT_FIELD_MAP)
        if field_map:
            self.map.update(field_map)

    def parse(self, topic: str, payload: bytes) -> RawReading:
        try:
            data = json.loads(payload.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ParseError("payload is not valid JSON") from exc
        if not isinstance(data, dict):
            raise ParseError("payload must be a JSON object")

        device_key = data.get(self.map["device_key"])
        if not device_key or not isinstance(device_key, str):
            raise ParseError("missing device id")

        energy = _decimal(data.get(self.map["energy_kwh"]), "energy_kwh")
        if energy is None:
            raise ParseError("missing energy_kwh")

        rssi_raw = data.get(self.map["rssi"])
        rssi = None
        if rssi_raw is not None:
            try:
                rssi = int(rssi_raw)
            except (TypeError, ValueError) as exc:
                raise ParseError("field rssi is not an integer") from exc

        known = set(self.map.values())
        extra = {key: value for key, value in data.items() if key not in known}
        return RawReading(
            device_key=device_key,
            energy_kwh=energy,
            recorded_at=_timestamp(data.get(self.map["recorded_at"])),
            voltage=_decimal(data.get(self.map["voltage"]), "voltage"),
            current=_decimal(data.get(self.map["current"]), "current"),
            power_factor=_decimal(data.get(self.map["power_factor"]), "power_factor"),
            rssi=rssi,
            prestate_word=data.get(self.map["prestate_word"]),
            extra=extra,
        )


ADAPTERS = {AcrelJSONAdapter.name: AcrelJSONAdapter}


def get_adapter(name: str, field_map: dict | None = None):
    try:
        return ADAPTERS[name](field_map)
    except KeyError as exc:
        raise ParseError(f"unknown adapter: {name}") from exc
