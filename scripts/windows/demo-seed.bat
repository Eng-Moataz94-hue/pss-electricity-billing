@echo off
rem يشغّل بذر بيانات العرض الحي عبر API (سكربت scripts\demo_cycle.py seed).
rem يتطلب موافقة المالك مسبقًا على قائمة البذر («موافق») — لا يُشغَّل بدونها.
setlocal
set "ROOT=%~dp0..\.."
cd /d "%ROOT%"
set "PY=%ROOT%\.venv\Scripts\python.exe"
"%PY%" scripts\demo_cycle.py seed %*
