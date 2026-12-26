@echo off
rem Starts TrimTab. The first time, it runs setup.bat, which installs what the app needs.
setlocal
cd /d "%~dp0"
if not defined XTAB_ENV set "XTAB_ENV=%USERPROFILE%\.venvs\explainable-tabpfn"
if exist "%XTAB_ENV%\ready.txt" if exist "frontend\dist\index.html" goto run
call "%~dp0setup.bat" -NoStart || exit /b 1

:run
title TrimTab
echo.
echo The app opens in your browser. Keep this window open while you use it.
echo.
cd backend
"%XTAB_ENV%\Scripts\python.exe" -m app
pause
