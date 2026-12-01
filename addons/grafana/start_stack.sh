#!/usr/bin/env bash
# Start InfluxDB 1.8 and Grafana from unpacked tarballs (Linux or macOS, no Docker).
#   GRAFANA_HOME=/path/to/grafana-13.3.2  INFLUXD=/path/to/influxd  addons/grafana/start_stack.sh
# Data goes to addons/grafana/data (git-ignored). Stop with: kill $(cat addons/grafana/data/*.pid)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
DATA="${SEPTWIN_TS_DATA:-$HERE/data}"
mkdir -p "$DATA/influx" "$DATA/grafana"
: "${GRAFANA_HOME:?set GRAFANA_HOME to the unpacked Grafana folder}"
: "${INFLUXD:?set INFLUXD to the influxd binary}"
INFLUXDB_META_DIR="$DATA/influx/meta" INFLUXDB_DATA_DIR="$DATA/influx/data" \
INFLUXDB_DATA_WAL_DIR="$DATA/influx/wal" INFLUXDB_HTTP_BIND_ADDRESS=127.0.0.1:8086 \
INFLUXDB_BIND_ADDRESS=127.0.0.1:8088 INFLUXDB_REPORTING_DISABLED=true \
INFLUXDB_HTTP_LOG_ENABLED=false INFLUXDB_DATA_QUERY_LOG_ENABLED=false \
  nohup "$INFLUXD" > "$DATA/influxd.log" 2>&1 &
echo $! > "$DATA/influxd.pid"
export SEPTWIN_INFLUX_URL="${SEPTWIN_INFLUX_URL:-http://127.0.0.1:8086}"
export SEPTWIN_GRAFANA_DASHBOARDS="$HERE/dashboards"
export GF_PATHS_PROVISIONING="$HERE/provisioning"
export GF_PATHS_DATA="$DATA/grafana"
export GF_PATHS_LOGS="$DATA/grafana"
nohup "$GRAFANA_HOME/bin/grafana" server --homepath "$GRAFANA_HOME" --config "$HERE/grafana.ini" \
  > "$DATA/grafana.log" 2>&1 &
echo $! > "$DATA/grafana.pid"
echo "InfluxDB http://127.0.0.1:8086  Grafana http://127.0.0.1:3000 (dashboard: SepTwin V-101)"
