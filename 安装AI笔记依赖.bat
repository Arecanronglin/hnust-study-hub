@echo off
cd /d "%~dp0"
title Install AI Notes deps
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install_ai_notes.ps1"
pause
