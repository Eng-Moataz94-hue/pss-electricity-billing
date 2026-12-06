"""Parsing step: delegate to the configured adapter."""
from consumer.adapters import get_adapter
from consumer.messages import RawReading


def parse_reading_message(topic: str, payload: bytes, adapter_name: str = "acrel-json",
                          field_map: dict | None = None) -> RawReading:
    adapter = get_adapter(adapter_name, field_map)
    return adapter.parse(topic, payload)
