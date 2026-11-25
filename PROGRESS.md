# SepTwin build progress

All numbers are simulated. Run tests with `.venv/bin/python -m pytest` from this folder
(the venv holds numpy, scipy, scikit-learn, pytest; system pip is locked by PEP 668).

## Step 1: physics plant and local controllers (done 23 Nov 2026)
- Files: septwin/params.py, septwin/physics.py, septwin/field/{plant,controllers,inflow,station}.py
- Tests: tests/test_step1_plant.py, 16 passed.
- Key simulated numbers: quiet run holds setpoints exactly (noise free); balance closure
  error below 1e-9 m3; proposal surge (100 to 150 m3/h, WC 0.40 to 0.60 at 1.5 h for 1.5 h)
  crosses 2% water in oil at 2.03 h, peak about 14.3%.

## Step 2: instruments and injected faults (done 23 Nov 2026)
- Files: septwin/field/{instruments,faults}.py, septwin/scenarios.py (declared scenario set)
- Tests: tests/test_step2_instruments.py, 10 passed. Published tags are only PT, TT, LT,
  three flows, two DCS loop outputs, plus DPT (config B) or a 4-hourly sight glass (config A).
- Faults: LT/DP drift, stuck and sluggish dump valve, foaming (LT reads +0.15 m, carry-over up,
  liquid to gas), slugging, comms freeze (stale stamps; local loops keep running).

## Step 3: EKF, residuals, ML layer (done 23 Nov 2026)
- Files: septwin/twin/{model,ekf,residuals,engine,ml}.py, septwin/runner.py, septwin/training.py,
  scripts/train_ml.py, models/carryover_hgb.joblib + carryover_meta.json
- Tests: tests/test_step3_twin.py, 9 passed (twin imports nothing from septwin.field; read-only).
- Simulated numbers, config B with water density deliberately 1010 vs 1020:
  surge interface RMS 0.049 m, max 0.134 m (seed 2); quiet RMS 0.038 m; stuck valve RMS 0.059 m.
  Config A RMS about 0.6 m on the surge (cannot track, as in the proposal), interface marked unavailable.
- Residuals (15 min EWMA of normalised innovations): quiet below 0.05; LT drift above 10
  (low confidence about 70 min after drift start); foaming low confidence within 15 min; outage within 1 s.
- Known limit: a DP drift moves residuals (about 7x quiet) but stays below the health limit, because
  with these instruments it looks like a real water-cut rise. Gas-consistency residual is logged but
  not used for alarms (it is biased by the water-cut overshoot near carry-over). Planned: slow-loop
  sample check.
- ML (HistGradientBoosting, 40 train + 12 validation simulated runs): water in oil MAE 0.16 pct points
  vs physics 0.78; selected. Oil in water also selected (physics is poor when foam pins the estimate).
  Retrain: .venv/bin/python scripts/train_ml.py (about 85 s).

## Step 4: advisory alarm logic (done 23 Nov 2026)
- Files: septwin/twin/alarms.py (rationalisation table, ISA-18.2 states, ack/hold/dismiss,
  designed suppression on low confidence), engine adds time-to-limit at dump capacity.
- Tests: tests/test_step4_alarms.py, 12 passed (about 2.7 min; runs 24 h quiet twice).
- Simulated numbers (scripts/quick_metrics.py, 6 seeds, config B, ML on):
  quiet 0 advisories in 144 h; surge ADV-102 lead median 18.8 min (14.1 to 29.9);
  stuck valve lead median 21.8 min (17.5 to 35.2); slugging 0 advisories; no repeats.
- Tuning history: inflow advisory chattered on every slug, fixed with a 10 min boxcar average;
  stuck-valve diagnosis toggled on the interface plateau, fixed with a latched deadband;
  sluggish-valve stiction swing triggered the trend rule, fixed by keeping the 0.75 m base
  threshold and lowering it (0.66 m, 60 min look-ahead) only when the dump valve has no authority.
- Tip: set OMP_NUM_THREADS=1 when running many sims in parallel (oversubscription hit load 67).


## Step 5: local demo screens (done 23 Nov 2026)
- Files: septwin/demo/{app,session}.py, septwin/demo/static/index.html, scripts/run_demo.sh,
  tests/test_step5_demo.py. The page is a single offline HTML file (no CDNs) that follows
  the approved ISA-101 mockup in design/.
- Tests: tests/test_step5_demo.py covers scenario start, alarm acknowledge (plant unchanged),
  and a what-if fork that is read only. Existing step 1 to 4 tests still pass.
- Run: scripts/run_demo.sh (http://127.0.0.1:8000). Default config B, ML on, inflow surge,
  paused. Speed 1x, 10x or 60x. Acknowledge, Hold and Dismiss go to AlarmEngine only.
- What-if forks a copy of the plant (do nothing, choke inflow 20%, lower interface setpoint
  to 0.45 m) and labels the results as simulated. The live station is not written.
- Live screenshots at ADV-102 on the surge (seed 2) are in design/live/.

## Step 6: evaluation harness (done 24 Nov 2026)
- Files: septwin/evaluate.py, scripts/evaluate.py, tests/test_step6_evaluate.py,
  results/evaluation.csv, results/evaluation.json, results/evaluation.md,
  results/evaluation.png.
- Tests: tests/test_step6_evaluate.py, 5 passed. Metrics are computed from RunLogs;
  the tests use synthetic logs with known times so a number cannot be invented.
- Run: OMP_NUM_THREADS=1 .venv/bin/python scripts/evaluate.py (about 4 min on 4 cores).
  Campaign: 72 runs, seeds 0 to 5, configuration B on the full declared set, configuration A
  on quiet, surge and stuck_dump_valve. All figures simulated.
- Headline simulated numbers (configuration B):
  quiet: 0 advisories in 144 h (0.000 per 24 h); proposal target at most one per 24 h.
  hidden hazards (surge, stuck dump valve): 12 of 12 runs crossed 2% water in oil;
  twin ADV-102 detection rate before the limit 100%, median lead 20.6 min
  (surge 18.8, stuck valve 21.8).
  instruments only (dump at 95% capacity, visible on FT-101W): 50% before the limit
  (all 6 surge runs, median lead 24.8 min; none of the 6 stuck-valve runs, because the
  stuck valve never reaches capacity).
  2-hourly grab sample: 0% before the limit, median lead -14.5 min (detects after).
  water-in-oil MAE: ML 0.496 pp vs physics 2.707 pp on all config B runs;
  0.399 vs 8.091 pp on the crossed hidden-hazard runs.
  interface error, quiet and hidden-hazard runs: mean RMS 0.048 m, worst max 0.138 m
  (proposal target RMS 0.08 m, max 0.15 m). Foaming, LT drift and DP drift are larger
  (mean RMS 0.437 m); foaming and LT drift mark low confidence.
- Configuration A: ADV-102 never raised. The surge is visible (ADV-103 and ADV-105 on
  all 6 runs). The stuck dump valve is not visible (0 of 6), because the stuck diagnosis
  needs the interface estimate.
- Advisory raises (config B, whole campaign): ADV-101 24, ADV-102 33, ADV-103 25,
  ADV-104 0, ADV-105 12, ADV-106 18.

## Step 7: trust-drift, stale-data outage, ML fallback (done 24 Nov 2026)
- Files: septwin/scenarios.py (trust_drift), septwin/field/faults.py (optional
  SensorDrift.duration_s), septwin/twin/engine.py (ML falls back to physics when
  confidence is low), septwin/demo/session.py and static/index.html (existing
  screens, no redesign), tests/test_step7_trust.py.
- Tests: tests/test_step7_trust.py, 8 passed. The full suite is 66 passed
  (OMP_NUM_THREADS=1 .venv/bin/python -m pytest).
- Trust-drift (seed 2, simulated): three short inflow spikes raise false ADV-105
  advisories while water in oil stays below 2%. Confidence is normal again before
  the real surge at 2.5 h. ADV-102 then raises at least 10 min before the 2% limit
  and is still explained. The operator can dismiss a false ADV-105; the later
  ADV-102 still fires. The new scenario is in the existing dropdown as
  "Trust drift then surge".
- Outage: already in the dropdown as "Comms freeze". Tags go stale, confidence
  goes low, ADV-106 is the only advisory raised, and model-based advisories are
  withheld. After the freeze, confidence returns. The diagnostics screen shows
  tag ages, stale status, and "Physics correlation (ML degraded)".
- ML fallback: when confidence is low the selected water-in-oil index equals the
  physics correlation; the ML value is still logged. When confidence is normal,
  the selected ML regressor is used as before.
- DP drift detection gap: not fixed. A test confirms residuals move (more than
  3 times a quiet run) but stay below the health limit, so the twin does not mark
  low confidence. A slow-loop sample check remains planned. "DP drift" is in the
  dropdown so the case can be shown if a judge asks.

## Step 8: rehearsal script and recorded fallback (done 24 Nov 2026)
- Files: demo/REHEARSAL.md, demo/septwin-fallback.mp4, scripts/record_fallback.py.
- Rehearsal: a timed 3 to 5 minute run order (what to click and say) for the
  3 December live slot, plus pre-show setup (advance to 01:20:00 on inflow surge,
  seed 2) and a short comms-freeze close if time remains.
- Recorded fallback: demo/septwin-fallback.mp4, 1920x1080, 3 min 43 s, 4.2 MB.
  It is the live screens on inflow surge seed 2 (paused at 01:20, 60x through the
  hidden hazard, ADV-102, Acknowledge, Trends, the what-if comparison from
  01:39:43, then a comms-freeze diagnostics close). All values on screen are
  simulated. Regenerate with OMP_NUM_THREADS=1 .venv/bin/python scripts/record_fallback.py.
- Still needed from Goodness and David: two clean timed run-throughs on the demo
  laptop, offline, before 3 December, following demo/REHEARSAL.md.
