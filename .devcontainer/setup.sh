#!/bin/bash
# Runs once, automatically, when the codespace is created. Safe to run again: bash .devcontainer/setup.sh
set -e
cd "$(dirname "$0")/.."
echo "== PRO305 setup: installing the database (MariaDB, a MySQL-compatible server) =="
sudo apt-get update -qq
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq mariadb-server mariadb-client >/dev/null
sudo service mariadb start
sudo mysql < schema.sql
sudo mysql < a3/schema_a3.sql   # extra tables for Assessment 3 (harmless for A2)
# the gateway connects over TCP, so allow the same least-privilege user from 127.0.0.1 too
sudo mysql -e "CREATE USER IF NOT EXISTS 'gateway'@'127.0.0.1' IDENTIFIED BY 'ChangeMe123!'; GRANT SELECT, INSERT, UPDATE ON greenhouse.* TO 'gateway'@'127.0.0.1'; FLUSH PRIVILEGES;"
[ -d .venv ] || python3 -m venv .venv
.venv/bin/python -m pip install -q --upgrade pip
.venv/bin/python -m pip install -q -r requirements.txt
echo "✓ Setup finished. Run  bash start.sh  to begin."
