@echo off
rem Installs everything TrimTab needs and starts it. setup.ps1 explains the options.
title TrimTab setup
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup.ps1" %*
if errorlevel 1 (
  echo.
  echo The setup did not finish. The reason is above. You can run setup.bat again.
  pause
  exit /b 1
)
for %%a in (%*) do if /i "%%~a"=="-NoStart" exit /b 0
"%~dp0START.bat"
