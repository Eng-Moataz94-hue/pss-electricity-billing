@echo off
title PSS backend
call "%~dp0_env.bat"
cd /d "%ROOT%\backend"
"%PY%" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
