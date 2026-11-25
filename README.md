# SepTwin

SepTwin is a read-only, advisory digital twin for a horizontal three-phase production
separator at an older onshore flow station. Such stations usually measure only vessel
pressure, temperature, total liquid level and the gas, oil and water flows. Nobody can see
the oil-water interface, the water cut or the water carried into the oil line until a grab
sample or a downstream tank shows the problem. SepTwin estimates those hidden variables from
the instruments the station already has, warns the operator early with a short reason, and
leaves every decision with the operator.

**Every number in this repository is simulated.** The plant is a physics model with assumed
parameters for a generic vessel (V-101). No field data, plant data or company partnership is
used or claimed.

## What the twin does

1. **Reads** the published tags once a second: PT-101, TT-101, LT-101, FT-101G, FT-101O,
   FT-101W, the LIC-101 and PIC-101 outputs and, in configuration B, one bottom-to-top DP
   transmitter (DPT-101).
2. **Estimates** total level, interface level, inlet flow and inlet water cut with an
   extended Kalman filter running the separator physics, plus an uncertainty band.
3. **Checks itself.** Residuals between the model and the measurements, and data-quality
   checks (old timestamps, frozen values), tell the twin when its own estimates should not be
   trusted.
4. **Predicts** water in the oil outlet (carry-over) and oil in the water outlet
   (carry-under) with a small regressor trained only on simulated data. The regressor is used
   only where it beat the physics correlation on held-out simulated runs. When confidence is
   low, the twin falls back to the physics correlation.
5. **Advises** through six rationalised advisories, each with cause, consequence, operator
   action, priority, maximum time to respond, on-delay and deadband.

The twin has no write path. It never writes to the plant, the PLC or the safety system.
Operator actions (Acknowledge, Hold, Dismiss) change only the twin's own advisory states and
are logged.

## Instrument configurations

| Configuration | Instruments | What the twin can do |
| --- | --- | --- |
| A | Existing instruments only (optional 4-hourly sight glass) | Inflow surge, dump valve at limit, blow-by risk, data health. The interface is marked not available because a water-cut change is invisible to these instruments. |
| B (default) | Existing instruments plus one DP transmitter | Everything in A, plus interface estimate, carry-over prediction and stuck-valve diagnosis. |

## Advisories (ISA-18.2 style)

| ID | Advisory | Priority | Fires when (simulated tuning) |
| --- | --- | --- | --- |
| ADV-101 | Estimated interface high | Medium | Interface estimate above 0.85 m (clears below 0.80 m), 60 s on-delay |
| ADV-102 | Water carry-over predicted | High | Interface rising and the 2% water-in-oil limit is projected within 35 min (looks further ahead when the dump valve has no authority left), or the predicted water in oil is above 1% |
| ADV-103 | Water dump valve at limit or not responding | Medium | Water flow at 95% of dump capacity, or the interface rises while the water flow does not respond |
| ADV-104 | Gas blow-by risk | High | Total level below 0.70 m (clears above 0.75 m) |
| ADV-105 | Inflow surge | Low | 10 min average estimated inflow above 125 m3/h |
| ADV-106 | Twin estimates low confidence | Low | Stale or frozen data, or model residuals beyond limits. While active, model-based advisories (ADV-101, ADV-102) are withheld instead of being shown as firm. |

The 2% water-in-oil limit is an assumed off-spec limit used for testing only.

## Results so far (simulated)

Headline numbers are from the evaluation campaign in `results/evaluation.md` (configuration B,
six seeds per scenario). The twin is given a water density of 1010 kg/m3 while the plant uses
1020 kg/m3 to test robustness.

- Quiet running: 0 advisories in 144 simulated hours (proposal target: at most one per 24 h).
- Hidden hazards (inflow surge and stuck dump valve): ADV-102 caught 12 of 12 runs that
  crossed the 2% water-in-oil limit, with a median lead time of 20.6 minutes.
- The same 12 runs, instruments only (water dump at 95% of capacity): detected 50% of them
  before the limit.
- The same 12 runs, a 2-hourly grab sample: detected 0% before the limit.
- Water-in-oil mean absolute error: 0.496 percentage points with the ML regressor, against
  2.707 for the physics correlation, across the campaign.
- Interface estimate: mean RMS error 0.048 m on quiet and hidden-hazard runs (proposal
  target: RMS at most 0.08 m, maximum at most 0.15 m). The worst maximum in those runs was
  0.138 m.

A level transmitter drifting, foaming and a comms freeze all raise ADV-106 (low confidence)
and no firm interface or carry-over advisory. In configuration A the interface estimate
fails during a water-cut rise, so the twin marks it not available. ADV-103 and ADV-105 still
fire on a surge.

Known limit: a slow DP transmitter drift looks like a real water-cut rise with these
instruments. Residuals move but stay below the low-confidence limit, and ADV-103 names
"dump valve stuck, or DPT-101 drifting" as the two possible causes. A sample-based slow-loop
check is planned.

## Layout

```
septwin/
  params.py          design basis and assumed values
  physics.py         vessel geometry, DP, carry-over, carry-under, blow-by correlations
  field/             the simulated plant: truth, local loops, instruments, faults
  twin/              the twin (never imports septwin.field)
    ekf.py           extended Kalman filter
    residuals.py     model health and data-quality checks
    ml.py            carry-over and carry-under regressors
    alarms.py        advisory rationalisation and ISA-18.2 state machine
    engine.py        one step per measurement packet
  scenarios.py       declared scenario set
  runner.py          scores twin output against plant truth
  training.py        simulated training and validation sets
  demo/              FastAPI app and the one offline HTML page
scripts/             train_ml.py, quick_metrics.py, evaluate.py, run_demo.sh,
                     record_fallback.py
results/             evaluation CSV, JSON, Markdown and chart (simulated)
demo/                rehearsal script and recorded fallback video
design/              screen mockup and live screenshots
models/              trained regressors and their validation record
tests/               one test file per build step
docs/                teammate briefing and a hosting plan (not deployed)
```

## Running it locally

Python 3.13 with the packages in `requirements.txt`, offline, on one machine. The dashboard
is a single page laid out for 1920x1080.

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/train_ml.py      # about 1.5 min, writes models/
.venv/bin/python -m pytest                # about 4 min; 72 tests
.venv/bin/python scripts/quick_metrics.py # about 1 min on 8 cores
OMP_NUM_THREADS=1 .venv/bin/python scripts/evaluate.py
                                          # about 4 min; writes results/evaluation.*
scripts/run_demo.sh                       # local screens at http://127.0.0.1:8000
OMP_NUM_THREADS=1 .venv/bin/python scripts/record_fallback.py
                                          # about 4 min; writes demo/septwin-fallback.mp4
```

The trained model in `models/` is already in the repository, so you can skip training and
go straight to the tests or the demo if you only want to look at the screens.

`scripts/run_demo.sh` starts the advisory screens (Overview, Separator, Trends,
Why it flagged, What-if, Diagnostics) against a sped-up simulated plant. The
default is configuration B with the ML layer on, paused on the inflow-surge
scenario. Pick a scenario, press Start, and choose 1x, 10x or 60x plant time.
Acknowledge, Hold and Dismiss change only the twin's advisory state. The what-if
panel forks a copy of the plant and does not write to the live station. All
values are simulated. There is no write path to the plant or the safety system.

Each visitor gets their own session (Start/Pause, scenario, what-if and
acknowledgements are isolated), with a cap of 20 live sessions and a 15-minute
idle expiry. On the laptop script, a cookie-less curl run after the page is
open still steps that same local board, so `demo/REHEARSAL.md` is unchanged.

The evaluation campaign writes a per-run CSV, a JSON and Markdown summary, and
`results/evaluation.png`. All figures are labelled simulated.

A recorded fallback of the live screens (inflow surge, seed 2, then a short
comms-freeze close) is `demo/septwin-fallback.mp4`. The rehearsal script is
`demo/REHEARSAL.md`.

## Planned (not built yet)

- A slow-loop sample check to mark low confidence on a slow DPT-101 drift, which
  currently still looks like a real water-cut rise with these instruments.
- Later pilot options from the proposal: read-only OPC UA, InfluxDB and Grafana, DWSIM
  cross-check.
- A public hosted demo. A Render Blueprint is prepared in `render.yaml` but has not
  been applied. Local use remains `scripts/run_demo.sh`. See `docs/HOSTING.md`.
