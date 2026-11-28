@echo off
REM PRO305 one-time setup for Windows. Safe to run again.
cd /d "%~dp0"
echo == PRO305 setup ==
set PYCMD=python
where python >nul 2>nul || set PYCMD=py -3
if not exist .venv %PYCMD% -m venv .venv
if not exist .venv\Scripts\python.exe (echo Python 3 was not found. Install it from python.org and tick "Add Python to PATH", then run this again. & exit /b 1)
.venv\Scripts\python -m pip install -q paho-mqtt mysql-connector-python matplotlib && echo Python libraries installed
echo.
echo Now load the database. Enter your MySQL root password when asked.
set MYSQLCMD=mysql
where mysql >nul 2>nul || for /d %%D in ("C:\Program Files\MySQL\MySQL Server *") do set MYSQLCMD="%%D\bin\mysql.exe"
%MYSQLCMD% -u root -p < schema.sql && echo Database ready
if errorlevel 1 (
  echo Could not load the database here. Open "MySQL Command Line Client" from the Start menu and type:
  echo   source %~dp0schema.sql
)
echo Setup finished. From now on, run  start_windows.bat  each time.
