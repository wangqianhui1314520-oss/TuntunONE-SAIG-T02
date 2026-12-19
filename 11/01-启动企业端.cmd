@echo off
setlocal
chcp 65001 >nul
if exist "%~dp0TuntunONE.exe" (
  "%~dp0TuntunONE.exe" --page ops %*
) else (
  call "%~dp0源码\start.cmd" --demo --page ops %*
)
if errorlevel 1 pause
exit /b %errorlevel%
