# Stop the InfluxDB and Grafana processes started by start-grafana-stack.ps1.
param([string]$Tools = "C:\septwin-tools")
$f = Join-Path $Tools "septwin-data\pids.txt"
if (Test-Path $f) { Get-Content $f | ForEach-Object { Stop-Process -Id ([int]$_) -Force -ErrorAction SilentlyContinue } }
Get-Process influxd, grafana -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
Write-Host "Stopped."
