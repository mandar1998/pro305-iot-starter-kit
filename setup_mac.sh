#!/bin/bash
# PRO305 one-time setup for Mac. Safe to run again if anything goes wrong.
cd "$(dirname "$0")"
echo "== PRO305 setup =="
if ! command -v brew >/dev/null 2>&1; then
  echo "Homebrew is needed first. Open https://brew.sh, copy the install line into Terminal, then run this again."; exit 1
fi
brew list mysql >/dev/null 2>&1 || brew install mysql
brew services start mysql
echo "Waiting for MySQL to start..."; sleep 5
mysql -u root < schema.sql && echo "✓ Database ready" || echo "✗ Could not load the database (see the message above)"
[ -d .venv ] || python3 -m venv .venv
.venv/bin/python -m pip install -q --upgrade pip
.venv/bin/python -m pip install -q paho-mqtt mysql-connector-python matplotlib && echo "✓ Python libraries installed"
echo "Setup finished. From now on, run  bash start_mac.sh  each time."
