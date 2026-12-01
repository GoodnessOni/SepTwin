# One-time setup of the optional additions on Windows (run from the repo folder, with internet).
#   powershell -ExecutionPolicy Bypass -File addons\windows\setup-additions.ps1
$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent (Split-Path -Parent $PSScriptRoot))
if (-not (Test-Path ".venv\Scripts\python.exe")) {
    py -3 -m venv .venv
    .venv\Scripts\python.exe -m pip install -r requirements.txt
}
.venv\Scripts\python.exe -m pip install -r requirements-additions.txt
Write-Host "Additions installed. Plain demo is unchanged."
