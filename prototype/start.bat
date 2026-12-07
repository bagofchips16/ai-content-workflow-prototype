@echo off
title AI Content Generation Workflow Prototype
echo ============================================================
echo   Starting AI Content Generation Workflow Prototype...
echo   Browser will open automatically at http://127.0.0.1:8000
echo ============================================================
cd /d "%~dp0"
start "" "http://127.0.0.1:8000"
python server.py
pause
