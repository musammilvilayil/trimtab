@echo off
rem Gives someone a new password. Only needed when no admin can sign in to TrimTab any more.
setlocal
cd /d "%~dp0backend"
if not defined XTAB_ENV set "XTAB_ENV=%USERPROFILE%\.venvs\explainable-tabpfn"
"%XTAB_ENV%\Scripts\python.exe" -m app.password
pause
