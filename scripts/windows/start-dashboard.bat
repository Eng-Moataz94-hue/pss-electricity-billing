@echo off
title PSS dashboard
cd /d "%~dp0..\..\web-dashboard"
call npm run dev -- --host 127.0.0.1 --port 5173
