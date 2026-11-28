@echo off
REM PRO305: run this every time you work on the project.
cd /d "%~dp0"
if not exist .venv (echo Run setup_windows.bat first. & exit /b)
.venv\Scripts\python toolkit.py
