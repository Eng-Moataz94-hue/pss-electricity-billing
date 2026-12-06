@echo off
rem الاستخدام: run-sim.bat normal | duplicate | late | unknown | corrupt | regression [--device SIM-MTR-0003] | silent | stream --count 20 --interval 3
call "%~dp0_env.bat"
cd /d "%ROOT%\mqtt-consumer"
"%PY%" -m simulator.simulator %*
