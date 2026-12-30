#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python_bin="${ERTH_PYTHON:-.venv/bin/python}"
if [ ! -x "$python_bin" ]; then
  python3 -m venv .venv
  .venv/bin/python -m pip install -r requirements.txt
fi
exec "$python_bin" webapp.py "$@"
