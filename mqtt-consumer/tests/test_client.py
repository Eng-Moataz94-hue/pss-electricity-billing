import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from consumer.client import _make_client
from consumer.config import ConsumerConfig


def test_mqtt_subscription_requests_qos_one(monkeypatch):
    class FakeClient:
        def __init__(self, *args, **kwargs):
            self.subscribe_call = None
            self.on_connect = None

        def subscribe(self, topic, qos=0):
            self.subscribe_call = (topic, qos)

        def username_pw_set(self, username, password):
            pass

    paho = types.ModuleType("paho")
    paho.__path__ = []
    mqtt_package = types.ModuleType("paho.mqtt")
    mqtt_package.__path__ = []
    client_module = types.ModuleType("paho.mqtt.client")
    client_module.CallbackAPIVersion = types.SimpleNamespace(VERSION1=1)
    client_module.Client = FakeClient
    paho.mqtt = mqtt_package
    mqtt_package.client = client_module

    monkeypatch.setitem(sys.modules, "paho", paho)
    monkeypatch.setitem(sys.modules, "paho.mqtt", mqtt_package)
    monkeypatch.setitem(sys.modules, "paho.mqtt.client", client_module)

    config = ConsumerConfig(topic_pattern="meters/+/readings")
    client = _make_client(config, lambda topic, payload: None)
    client.on_connect(client, None, {}, 0)

    assert client.subscribe_call == ("meters/+/readings", 1)
