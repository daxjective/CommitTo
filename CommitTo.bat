@echo off
rem CommitTo — 더블클릭 진입점. %~dp0 기준 self-locating.
cd /d "%~dp0"
where pythonw >nul 2>nul && (start "" pythonw -m committo.launcher) || (start "" python -m committo.launcher)
