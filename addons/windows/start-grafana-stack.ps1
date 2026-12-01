# Start InfluxDB 1.8 and Grafana from their portable Windows zips (no Docker, no install, offline).
#   powershell -ExecutionPolicy Bypass -File addons\windows\start-grafana-stack.ps1 [-Tools C:\septwin-tools]
# Expects the two zips unpacked anywhere under -Tools (it finds influxd.exe and grafana.exe).
param([string]$Tools = "C:\septwin-tools")
$ErrorActionPreference = "Stop"
$Here = Split-Path -Parent $PSScriptRoot           # ...\addons
$G = Join-Path $Here "grafana"
$Data = Join-Path $Tools "septwin-data"
New-Item -ItemType Directory -Force -Path "$Data\influx", "$Data\grafana" | Out-Null
$influxd = Get-ChildItem -Path $Tools -Recurse -Filter influxd.exe -ErrorAction SilentlyContinue | Select-Object -First 1
$grafana = Get-ChildItem -Path $Tools -Recurse -Filter grafana.exe -ErrorAction SilentlyContinue |
    Where-Object { $_.Directory.Name -eq "bin" } | Select-Object -First 1
if (-not $influxd) { throw "influxd.exe not found under $Tools. Unpack influxdb-1.8.10_windows_amd64.zip there." }
if (-not $grafana) { throw "grafana.exe not found under $Tools. Unpack the Grafana OSS Windows zip there." }
$env:INFLUXDB_META_DIR = "$Data\influx\meta"
$env:INFLUXDB_DATA_DIR = "$Data\influx\data"
$env:INFLUXDB_DATA_WAL_DIR = "$Data\influx\wal"
$env:INFLUXDB_HTTP_BIND_ADDRESS = "127.0.0.1:8086"
$env:INFLUXDB_BIND_ADDRESS = "127.0.0.1:8088"
$env:INFLUXDB_REPORTING_DISABLED = "true"
$env:INFLUXDB_HTTP_LOG_ENABLED = "false"
$env:INFLUXDB_DATA_QUERY_LOG_ENABLED = "false"
$pi = Start-Process -FilePath $influxd.FullName -WindowStyle Minimized -PassThru `
    -RedirectStandardError "$Data\influxd.log" -RedirectStandardOutput "$Data\influxd.out"
$env:SEPTWIN_INFLUX_URL = "http://127.0.0.1:8086"
$env:SEPTWIN_GRAFANA_DASHBOARDS = (Join-Path $G "dashboards")
$env:GF_PATHS_PROVISIONING = (Join-Path $G "provisioning")
$env:GF_PATHS_DATA = "$Data\grafana"
$env:GF_PATHS_LOGS = "$Data\grafana"
$home_ = Split-Path -Parent $grafana.Directory.FullName
$pg = Start-Process -FilePath $grafana.FullName -WindowStyle Minimized -PassThru -WorkingDirectory $home_ `
    -ArgumentList @("server", "--homepath", "`"$home_`"", "--config", "`"$(Join-Path $G 'grafana.ini')`"") `
    -RedirectStandardError "$Data\grafana.log" -RedirectStandardOutput "$Data\grafana.out"
"$($pi.Id)`n$($pg.Id)" | Set-Content "$Data\pids.txt"
Write-Host "InfluxDB http://127.0.0.1:8086 (pid $($pi.Id))   Grafana http://127.0.0.1:3000 (pid $($pg.Id))"
Write-Host "Grafana takes about 20 s to start. Dashboard: SepTwin V-101 (simulated)."
