@echo off
rem يحمّل متغيرات MQTT للنافذة الحالية. كلمة المرور من .local-secrets ولا تُطبع.
set "ROOT=%~dp0..\.."
set MQTT_BROKER_HOST=127.0.0.1
set MQTT_BROKER_PORT=1883
set MQTT_USERNAME=pss_mqtt
set MQTT_TOPIC_READINGS=meters/+/readings
set MQTT_FIELD_MAP_FILE=%ROOT%\mqtt-consumer\config\adapter.json
set /p MQTT_PASSWORD=<"%ROOT%\.local-secrets\mqtt-password.txt"
set ALERT_SILENT_MINUTES=2
set "PY=%ROOT%\.venv\Scripts\python.exe"
