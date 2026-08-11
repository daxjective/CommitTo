@echo off
rem CommiTomato — 더블클릭 진입점. %~dp0 기준 self-locating.
cd /d "%~dp0"
where pythonw >nul 2>nul && (start "" pythonw -m commitomato.launcher) || (start "" python -m commitomato.launcher)
