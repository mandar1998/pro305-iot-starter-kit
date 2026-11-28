#!/bin/bash
# PRO305: run  bash start_mac.sh  every time you work on the project.
cd "$(dirname "$0")"
[ -d .venv ] || { echo "Run  bash setup_mac.sh  first."; exit 1; }
pkill -f gateway.py 2>/dev/null
brew services start mysql >/dev/null 2>&1
sleep 2
.venv/bin/python toolkit.py
