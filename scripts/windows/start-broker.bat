@echo off
title PSS broker
"C:\Program Files\mosquitto\mosquitto.exe" -c "%~dp0..\..\.local-secrets\mosquitto.conf" -v
