import os

import paho.mqtt.client as mqtt

BROKER_HOST = os.getenv("MQTT_BROKER_HOST", "localhost")
BROKER_PORT = int(os.getenv("MQTT_BROKER_PORT", "1883"))
CLIENT_ID = "pss-mqtt-consumer"


client = mqtt.Client(client_id=CLIENT_ID)


def connect():
    client.connect(BROKER_HOST, BROKER_PORT, keepalive=60)
