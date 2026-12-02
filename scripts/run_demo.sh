#!/usr/bin/env bash
# Start the SepTwin laptop demo (offline, one local web page).
set -euo pipefail
cd "$(dirname "$0")/.."
if [ ! -x .venv/bin/python ]; then
  echo "Create the venv first: python3 -m venv .venv && .venv/bin/pip install -r requirements.txt" >&2
  exit 1
fi
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-1}"
# Cookie-less local curl (after the page is open) should step the same board.
export SEPTWIN_SESSION_FALLBACK="${SEPTWIN_SESSION_FALLBACK:-1}"
# If InfluxDB is already up (pre-started Grafana stack), copy points into it.
export SEPTWIN_GRAFANA_AUTO="${SEPTWIN_GRAFANA_AUTO:-1}"
HOST="${SEPTWIN_HOST:-127.0.0.1}"
PORT="${SEPTWIN_PORT:-8000}"
echo "SepTwin demo at http://${HOST}:${PORT}  (all values simulated; the twin is read only)"
exec .venv/bin/python -m uvicorn septwin.demo.app:app --host "$HOST" --port "$PORT"
