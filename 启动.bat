@echo off
cd /d "%~dp0"
title HNUST Study Hub
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start.ps1"
if errorlevel 1 pause
