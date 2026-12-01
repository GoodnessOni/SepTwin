# SepTwin additions runbook (OPC UA link, Grafana dashboard, DWSIM cross-check)

Written 1 Dec 2026 for the ISA final on Thursday 3 Dec 2026. **All values are simulated.**

The three additions are optional. They are off unless you start them with their own command.
The plain demo, its tests and `scripts/run_demo.sh` are unchanged. If anything goes wrong on
stage, go back to the plain demo (see "Fall back in seconds" below).

## 1. What each addition adds, in plain words

### OPC UA link (read only)
- **What it is.** OPC UA is the standard way plant systems publish their readings to other
  software. In a real flow station, the RTU or DCS would run an OPC UA server.
- **What we built.** A pretend flow-station OPC UA server publishes V-101's tags: PT-101, TT-101,
  LT-101, DPT-101, FT-101G, FT-101O, FT-101W, LIC-101.OP, PIC-101.OP, LIC-102.OP, LG-101 and
  WELL-SEL. SepTwin reads every tag over a real OPC UA network connection (`opc.tcp`) and shows
  the same dashboard as before.
- **Why it matters.** It answers "how would this connect to a real plant?" with a working
  answer, not a diagram, and it fits the theme "Connected Industry".
- **Read only, three ways.** (1) SepTwin's reader has no write code at all. (2) Every tag on the
  server is marked read-only. (3) The server refuses every write, method call and add or delete
  request from any client with "BadUserAccessDenied". The tests check all three.
- **Proof it changes nothing.** The tests show that every value, timestamp and quality flag
  arrives bit for bit, and that the twin's estimates, advisories and what-if results are
  identical to the direct path. Each read round trip takes about 1 ms.

### Grafana dashboard
- **What it is.** Grafana is the dashboard tool many control rooms and data teams already use.
  InfluxDB is the time-series database behind it.
- **What we built.** SepTwin copies its tags, estimates and advisories into InfluxDB every 10 s
  of plant time. Grafana then shows them on a ready-made dashboard:
  - the measured level, and the estimated interface with its uncertainty band;
  - the predicted water in oil against the 2% test limit;
  - the flows and controller outputs;
  - a strip that shows when each advisory was active, plus the advisory log.
  The time axis reads plant time, so 00:00 is the start of the run.
- **Why it matters.** It shows that SepTwin's outputs can go into the tools a plant already uses.
  If InfluxDB is not running, SepTwin carries on and simply counts the dropped points.
- **Screenshot from the build computer:** `results/grafana_dashboard.png`.

### DWSIM cross-check (target T4)
- **What it is.** DWSIM is a free process simulator, similar in purpose to Aspen HYSYS.
- **What we did.** We ran the real DWSIM 9.0.5 on the build computer. It worked out how the well
  fluid splits into gas, oil and water at V-101's conditions, and we compared that with
  SepTwin's fixed numbers.
- **Result.** Target T4 is met. The what-if peak interface agrees within 0.014 m against a 0.10 m
  target.
- **What it found.** In the vessel, the oil is 828 kg/m3, not 850, and about 40 of the 50 Sm3/m3
  of gas comes off in the separator. If the twin is not calibrated for these, the warning comes
  2.5 minutes later on the rehearsal run (seed 2), and on the worst of 12 hazard runs only
  8.4 minutes before the limit instead of at least 15. That is a concrete pilot step.
- **Calibration option (off by default).** `septwin/addons/calibration.py` holds a profile that
  sets the twin's oil density to 828 kg/m3 and separator gas-oil ratio to 39.7 Sm3/m3 (optionally
  brine 1018 kg/m3). Against the DWSIM fluid it brings the worst lead time back to 15.7 min and
  the interface error from 0.058 to 0.028 m RMS (0.014 m with brine). Against the design fluid
  it makes things worse, so it is a pilot step after a well test, never a default. Numbers and
  the well-test procedure: `results/calibration_eval.md`.
- **Deliberately left out:** DWSIM's own dynamic (moving-level) mode. The static cross-check is
  enough for T4 and the pitch.
- Full numbers and limits: `results/dwsim_crosscheck.md`. The flowsheet is
  `addons/dwsim/septwin_v101.dwxmz` (it opens in DWSIM's desktop app).

## 2. Before Thursday (needs internet once; then everything runs offline)

Open PowerShell in the repo folder (for example `C:\SepTwin`). The plain demo's `.venv` should
already exist.

1. Install the one extra Python package (asyncua):
   ```
   powershell -ExecutionPolicy Bypass -File addons\windows\setup-additions.ps1
   ```
2. Download the two portable zips and unpack both into `C:\septwin-tools` (no installer, no admin):
   - InfluxDB 1.8.10: https://dl.influxdata.com/influxdb/releases/influxdb-1.8.10_windows_amd64.zip
   - Grafana OSS 13.3.2: https://dl.grafana.com/oss/release/grafana-13.3.2.windows-amd64.zip
   (Both links returned HTTP 200 on 1 Dec 2026. The script finds `influxd.exe` and `grafana.exe`
   anywhere under `C:\septwin-tools`.)
3. Optional, only if you want to show the flowsheet: install DWSIM 9.0.5 for Windows
   (https://github.com/DanWBR/dwsim/releases/download/v9.0.5/DWSIM_v905_win64_setup.exe) and open
   `addons\dwsim\septwin_v101.dwxmz`. You do not need to re-run the cross-check; the results are
   in `results/`.
4. Run the additions tests once (about 2 minutes):
   ```
   .venv\Scripts\python -m pytest tests\test_additions_opcua.py tests\test_additions_grafana.py tests\test_additions_dwsim.py -q
   ```
5. If Windows Firewall asks about Python, InfluxDB or Grafana, choose **Cancel** or "Private
   networks" only. Everything listens on 127.0.0.1, so it works without a firewall opening.

Docker instead of the zips (only if Docker Desktop is installed; pull the images while online):
```
docker compose -f addons\grafana\docker-compose.yml pull
docker compose -f addons\grafana\docker-compose.yml up -d
```

## 3. Running them on the day

### Recommended layout: plain demo and additions side by side
Keep the rehearsed plain demo on port 8000, and run the additions on port 8001 in a second
window. Falling back is then just a switch of browser tab.

Window 1 (plain demo, exactly as rehearsed):
```
set SEPTWIN_SESSION_FALLBACK=1
.venv\Scripts\python -m uvicorn septwin.demo.app:app --host 127.0.0.1 --port 8000
```
(In PowerShell use `$env:SEPTWIN_SESSION_FALLBACK=1` instead of `set ...`.)

Window 2 (optional Grafana stack; wait about 20 s after starting):
```
powershell -ExecutionPolicy Bypass -File addons\windows\start-grafana-stack.ps1
```

Window 3 (SepTwin through OPC UA, also feeding Grafana):
```
addons\windows\run-additions.bat --opcua --grafana --port 8001
```
It prints the OPC UA endpoint (`opc.tcp://127.0.0.1:4840/septwin/`) and the Grafana address.
Use `--opcua` alone if you skip Grafana.

Open:
- http://127.0.0.1:8001 is the same SepTwin dashboard, now fed over OPC UA. The page
  http://127.0.0.1:8001/api/addons shows the OPC UA packet count and the round-trip time.
- http://127.0.0.1:3000 opens Grafana. The home page is "SepTwin V-101 (simulated)", and no
  login is needed to view it.

To jump plant time ahead on port 8001 (same as the rehearsal, different port):
```
curl.exe -s -X POST http://127.0.0.1:8001/api/session/step -H "content-type: application/json" -d "{\"seconds\": 4800}"
```
Over OPC UA, a 4800 s jump takes about 8 to 10 s, because each 1 s packet makes a real network
round trip. Run it before the judges sit down.

Optional: any OPC UA client (for example the free UaExpert) can connect to
`opc.tcp://127.0.0.1:4840/septwin/` with security "None" and "Anonymous" and browse
`Objects > FlowStation > V-101`. If you try to write a value, it is refused.

A free-running plant server on its own, with no SepTwin and no dashboard:
```
.venv\Scripts\python -m septwin.addons.opcua.server --scenario surge --seed 2 --speed 10
```

### Encrypted mode (to show, not needed for the demo)
```
$env:SEPTWIN_OPC_PASSWORD="choose-one"; addons\windows\run-additions.bat --opcua --security sign-encrypt --port 8001
```
This uses Basic256Sha256 Sign and Encrypt, self-signed certificates (created in
`addons\opcua\pki\`, not committed) and the username `septwin`. Anonymous logins are refused, and
there is no default password.

## 4. Fall back in seconds

- **Additions misbehave:** switch to the port 8000 tab. The plain demo is untouched and was never
  connected to the additions.
- **The plain demo misbehaves:** play `demo\septwin-fallback.mp4` (as rehearsed).
- **Grafana does not open:** skip it. SepTwin on port 8001 keeps working, and the dropped points
  are only counted.
- **Port 8001 or 4840 is busy:** add `--port 8002` or `--opc-endpoint opc.tcp://127.0.0.1:4841/septwin/`.
- To stop everything: press Ctrl+C in each window, then run
  `powershell -ExecutionPolicy Bypass -File addons\windows\stop-grafana-stack.ps1`.

## 5. Security notes (ISA/IEC 62443)

- **Zones and conduits.** The plant OPC UA server stands for the control zone, and SepTwin sits in
  an advisory zone. The link between them is a one-way-in-effect conduit: SepTwin can browse,
  read and subscribe, and nothing else. This maps to 62443-3-3 FR 5 (restricted data flow) and
  FR 3 (system integrity: no write path). With sign-encrypt mode, it also maps to FR 1
  (identification and authentication) and FR 4 (data confidentiality).
- **The demo default** (security "None", anonymous) is acceptable only because both ends are on
  one laptop, on 127.0.0.1, with simulated data. A real site would use sign-encrypt with managed
  certificates.
- **Honest limit.** In sign-encrypt mode, the demo trusts any client certificate (there is no
  managed trust list), and the password check is a simple local one. A real deployment needs a
  certificate trust list, user management from the site, and the asset owner's 62443 risk
  assessment. We claim the design direction, not 62443 certification.

## 6. One-line answers if a judge asks

- "Is this connected to a real plant?" No. It reads a simulated plant over real OPC UA, the
  protocol a real RTU or DCS gateway uses. The tests show it gives the same results as the
  direct path.
- "Can SepTwin change anything in the plant?" No. There is no write code, every tag is
  read-only, and the server refuses writes. All three are tested.
- "Did you validate against a process simulator?" Yes, against DWSIM 9 for the phase split and
  densities. T4 is met at 0.014 m. It also showed that oil density and the separator gas ratio
  must be calibrated from a well test at a pilot; uncalibrated, the worst warning drops to
  8.4 min, calibrated it is 15.7 min. We deliberately did not use DWSIM's dynamic mode; the
  dynamics are SepTwin's own.
- "Why Grafana?" Plants already use it. It shows our outputs can go into existing tools, and it
  runs offline on the laptop.

## 7. Files

| Path | What |
| --- | --- |
| `septwin/addons/run.py` | One command: `python -m septwin.addons.run --opcua [--grafana]` |
| `septwin/addons/session.py` | Session that reads through OPC UA and feeds the sink; built on the unchanged base demo |
| `septwin/addons/opcua/` | Tags, simulated plant server, read-only reader, lock-step link, security |
| `septwin/addons/grafana/influx_sink.py` | Background InfluxDB writer (standard library only) |
| `addons/grafana/` | Grafana config, provisioning, dashboard JSON (and its generator), docker-compose, Linux start script |
| `addons/windows/` | Windows setup, start and stop scripts |
| `addons/dwsim/` | `run_dwsim.py` (DWSIM side), `compare.py` (SepTwin side), `septwin_v101.dwxmz` |
| `results/dwsim_crosscheck.md`, `.json`, `results/dwsim_flash.json` | Cross-check results |
| `septwin/addons/calibration.py`, `addons/dwsim/calibration_eval.py` | Calibration profile (off by default) and its before/after run |
| `results/calibration_eval.md`, `.json` | Calibration before/after and the well-test procedure |
| `results/grafana_dashboard.png` | Dashboard rendered on the build computer |
| `tests/test_additions_*.py` | Tests for the additions (they skip the OPC UA part if asyncua is missing) |
