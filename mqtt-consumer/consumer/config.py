import os
from dataclasses import dataclass, field


@dataclass
class ConsumerConfig:
    broker_host: str = "localhost"
    broker_port: int = 1883
    client_id: str = "pss-mqtt-consumer"
    topic_pattern: str = "meters/+/readings"
    keepalive_seconds: int = 60
    reconnect_min_seconds: float = 1.0
    reconnect_max_seconds: float = 60.0
    # Maximum accepted clock skew for a reading timestamp.
    future_tolerance_seconds: int = 300
    # Adapter name and field mapping (the real Acrel message layout is unconfirmed,
    # so every field key is configurable instead of hard-coded).
    adapter: str = "acrel-json"
    field_map: dict = field(default_factory=dict)
    username: str | None = None
    password: str | None = None

    @staticmethod
    def from_env(env=None) -> "ConsumerConfig":
        env = os.environ if env is None else env
        field_map = {}
        map_file = env.get("MQTT_FIELD_MAP_FILE")
        if map_file:
            import json
            with open(map_file, encoding="utf-8") as fh:
                field_map = json.load(fh)
        return ConsumerConfig(
            field_map=field_map,
            broker_host=env.get("MQTT_BROKER_HOST", "localhost"),
            broker_port=int(env.get("MQTT_BROKER_PORT", "1883")),
            client_id=env.get("MQTT_CLIENT_ID", "pss-mqtt-consumer"),
            topic_pattern=env.get("MQTT_TOPIC_READINGS") or env.get("MQTT_TOPIC_PATTERN", "meters/+/readings"),
            username=env.get("MQTT_USERNAME") or None,
            password=env.get("MQTT_PASSWORD") or None,
            adapter=env.get("MQTT_ADAPTER", "acrel-json"),
        )
