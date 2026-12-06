@echo off
title PSS consumer
call "%~dp0_env.bat"
cd /d "%ROOT%\mqtt-consumer"
rem أضف --dry-run للتجربة دون كتابة في القاعدة
"%PY%" -m consumer %*
