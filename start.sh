#!/bin/bash
# PRO305: run  bash start.sh  every time you open your codespace.
cd "$(dirname "$0")"
[ -d .venv ] || { echo "Setup has not finished. Run:  bash .devcontainer/setup.sh"; exit 1; }
echo "Reminder: Wokwi must be playing (Serial Monitor shows [MQTT] OK - connected)."
pkill -f gateway.py 2>/dev/null
sudo service mariadb start >/dev/null 2>&1
sleep 1
.venv/bin/python toolkit.py
