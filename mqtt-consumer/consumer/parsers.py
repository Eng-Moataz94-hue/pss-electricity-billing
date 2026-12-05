def parse_reading_message(topic: str, payload: bytes) -> dict:
    return {"topic": topic, "payload": payload}
