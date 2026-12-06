"""MQTT client loop with reconnect. paho is imported lazily so the pipeline and
its tests run without the library installed."""
import logging
import time

from consumer.config import ConsumerConfig
from consumer.pipeline import process_message

logger = logging.getLogger("pss.consumer")


def _make_client(config: ConsumerConfig, on_message):
    import paho.mqtt.client as mqtt  # lazy: only needed for a live run

    try:
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1, client_id=config.client_id)  # paho 2.x
    except AttributeError:
        client = mqtt.Client(client_id=config.client_id)  # paho 1.x
    if config.username:
        client.username_pw_set(config.username, config.password or "")

    def handle_message(client, userdata, message):
        try:
            on_message(message.topic, message.payload)
        except Exception:  # رسالة واحدة سيئة لا توقف المستهلك
            logger.exception("unhandled error processing message on %s", message.topic)

    def handle_connect(client, userdata, flags, rc, properties=None):
        if rc == 0:
            logger.info("connected to broker, subscribing to %s", config.topic_pattern)
            client.subscribe(config.topic_pattern, qos=1)
        else:
            logger.error("broker connection failed with code %s", rc)

    client.on_message = handle_message
    client.on_connect = handle_connect
    return client


def run_consumer(config: ConsumerConfig, writer) -> None:
    """Blocking loop with exponential-backoff reconnect."""
    client = _make_client(
        config,
        lambda topic, payload: process_message(
            topic, payload, writer,
            adapter_name=config.adapter,
            field_map=config.field_map,
            future_tolerance_seconds=config.future_tolerance_seconds,
        ),
    )
    delay = config.reconnect_min_seconds
    while True:
        try:
            client.connect(config.broker_host, config.broker_port, keepalive=config.keepalive_seconds)
            client.loop_forever()
        except KeyboardInterrupt:
            logger.info("stopping consumer")
            try:
                client.disconnect()
            finally:
                return
        except Exception:  # broker down, DNS, socket errors: log and retry
            logger.exception("broker connection lost; retrying in %.0fs", delay)
            time.sleep(delay)
            delay = min(delay * 2, config.reconnect_max_seconds)
        else:
            delay = config.reconnect_min_seconds
