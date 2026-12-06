@echo off
taskkill /F /IM mosquitto.exe >nul 2>&1
taskkill /F /FI "WINDOWTITLE eq PSS backend*" >nul 2>&1
taskkill /F /FI "WINDOWTITLE eq PSS dashboard*" >nul 2>&1
taskkill /F /FI "WINDOWTITLE eq PSS consumer*" >nul 2>&1
taskkill /F /FI "WINDOWTITLE eq PSS broker*" >nul 2>&1
echo stopped
