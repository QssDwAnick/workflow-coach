@echo off
cd /d "%~dp0.."
setlocal
chcp 65001 >nul
set "MANAGER=%~dp0scripts\manage.py"
set "LAUNCHER=python"
where.exe py.exe >nul 2>&1
if not errorlevel 1 set "LAUNCHER=py -3"
rem Leave the batch file before its installed copy is removed.
(goto) 2>nul & (
  %LAUNCHER% -I -B "%MANAGER%" uninstall
  if errorlevel 1 (
    echo Please check the message above. Python 3.10+ is required.
    pause
    exit /b 1
  )
  pause
  exit /b 0
)
