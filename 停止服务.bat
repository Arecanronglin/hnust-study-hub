@echo off
cd /d "%~dp0"
title Stop HNUST Study Hub
set FOUND=0
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8792" ^| findstr "LISTENING"') do (
  set FOUND=1
  echo Stopping HNUST Study Hub ^(PID %%a^) ...
  taskkill /PID %%a /F >nul 2>nul
)
if "%FOUND%"=="0" echo HNUST Study Hub is not running.
timeout /t 2 >nul
