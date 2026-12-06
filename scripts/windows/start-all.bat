@echo off
rem يشغّل الوسيط ثم الباكند ثم اللوحة ثم المستهلك، كلٌّ في نافذة.
start "broker" cmd /k "%~dp0start-broker.bat"
timeout /t 2 >nul
start "backend" cmd /k "%~dp0start-backend.bat"
start "dashboard" cmd /k "%~dp0start-dashboard.bat"
timeout /t 4 >nul
start "consumer" cmd /k "%~dp0start-consumer.bat"
echo Open http://127.0.0.1:5173
