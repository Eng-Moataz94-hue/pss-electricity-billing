@echo off
rem ينظّف صفوف العرض DEMO (سكربت scripts\demo_cycle.py reset):
rem يُلغي الفواتير عبر API، ويعطّل مستخدمي DEMO، ويولّد scripts\demo_reset.sql
rem لتطبيقه من المالك بعد الموافقة «موافق» — ثم شغّل verify للتأكد.
setlocal
set "ROOT=%~dp0..\.."
cd /d "%ROOT%"
set "PY=%ROOT%\.venv\Scripts\python.exe"
"%PY%" scripts\demo_cycle.py reset %*
