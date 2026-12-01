# SepTwin evaluation results

All figures are simulated. No field data is claimed. Lead time is minutes before true water in oil exceeds 2% (an assumed off-spec limit for testing only). Instruments-only detection is the first time the water dump is at 95% of its 80 m3/h capacity, which is visible on FT-101W. Grab-sample detection is the first 2-hourly sample after the limit. Configuration B is the headline; configuration A cannot track the interface.

Seeds: 0, 1, 2, 3, 4, 5. Grab-sample interval: 2 h.

## Quiet running (configuration B)

- 6 runs, 144 simulated hours.
- Advisories raised: 1.
- False advisories per quiet hour: 0.0069.
- False advisories per 24 h: 0.167 (proposal target: at most one).

## Hidden-hazard detection (configuration B)

Scenarios: surge, stuck_dump_valve. 12 of 12 runs crossed the 2% water-in-oil limit.

| Method | Detection rate before the 2% limit | Median lead time (min) |
| --- | --- | --- |
| Twin ADV-102 | 100.0 % | 23.0 |
| Instruments only (dump at capacity) | 50.0 % | 24.7 |
| 2-hourly grab sample | 0.0 % | -14.5 |

A negative lead time means the method only saw the off-spec oil after the limit.

## Soft-sensor water-in-oil MAE (percentage points, configuration B)

- ML, all runs: 0.107
- Physics correlation, all runs: 0.162
- ML, hidden-hazard runs that crossed 2%: 0.575
- Physics, hidden-hazard runs that crossed 2%: 0.422

## Interface estimation error (configuration B)

- Quiet and hidden-hazard runs: mean RMS 0.039 m, worst max 0.102 m (proposal target: RMS at most 0.08 m, maximum at most 0.15 m).
- Foaming, LT drift and DP drift: mean RMS 0.272 m, worst max 0.591 m. On foaming the twin learns the LT-101 offset and raises ADV-107; on LT drift it marks low confidence; DP drift is only partly absorbed by the DPT-101 bias state and still looks like a water-cut change (planned: periodic zero check or sight-glass and grab-sample cross-check).
- All config B runs in this campaign: mean RMS 0.100 m, worst max 0.591 m.

## Advisory raise counts by ISA-18.2 id (configuration B, all scenarios in this campaign)

| Id | Title | Raises |
| --- | --- | --- |
| ADV-101 | Estimated interface high | 29 |
| ADV-102 | Water carry-over predicted | 49 |
| ADV-103 | Water dump valve at limit or not responding | 18 |
| ADV-104 | Gas blow-by risk | 0 |
| ADV-105 | Inflow surge | 12 |
| ADV-106 | Twin estimates low confidence | 12 |
| ADV-107 | LT-101 reading offset (foam or transmitter drift) | 12 |
| ADV-108 | Emulsion band suspected between oil and water | 6 |
| ADV-109 | Oil leaving with the produced water (carry-under) suspected | 10 |
| ADV-110 | Interface check requested (sight glass or try-cocks) | 60 |

## Per-scenario detail (configuration B)

| Scenario | Runs | Crossed 2% | Twin detect-before-limit | Twin lead median (min) | Inst. lead median (min) | Grab lead median (min) | Interface RMS (m) | MAE ML (pp) | MAE physics (pp) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| quiet | 6 | 0 | n/a | n/a | n/a | n/a | 0.056 | 0.002 | 0.086 |
| surge | 6 | 6 | 100.0 % | 24.3 | 24.7 | -58.2 | 0.031 | 0.194 | 0.237 |
| stuck_dump_valve | 6 | 6 | 100.0 % | 22.3 | n/a | -14.5 | 0.028 | 0.957 | 0.607 |
| sluggish_dump_valve | 6 | 0 | n/a | n/a | n/a | n/a | 0.035 | 0.012 | 0.096 |
| foaming | 6 | 0 | n/a | n/a | n/a | n/a | 0.105 | 0.069 | 0.300 |
| slugging | 6 | 0 | n/a | n/a | n/a | n/a | 0.070 | 0.004 | 0.079 |
| level_drift | 6 | 0 | n/a | n/a | n/a | n/a | 0.461 | 0.103 | 0.082 |
| dp_drift | 6 | 0 | n/a | n/a | n/a | n/a | 0.250 | 0.249 | 0.280 |
| outage | 6 | 0 | n/a | n/a | n/a | n/a | 0.051 | 0.002 | 0.086 |
| emulsion | 6 | 0 | n/a | n/a | n/a | n/a | 0.043 | 0.002 | 0.087 |
| emulsion_displacer | 6 | 0 | n/a | n/a | n/a | n/a | 0.057 | 0.031 | 0.097 |
| emulsion_thin | 6 | 0 | n/a | n/a | n/a | n/a | 0.049 | 0.002 | 0.086 |
| gor_step | 6 | 0 | n/a | n/a | n/a | n/a | 0.053 | 0.004 | 0.086 |
| gor_ramp | 6 | 0 | n/a | n/a | n/a | n/a | 0.058 | 0.008 | 0.086 |
| gor_step_down | 6 | 0 | n/a | n/a | n/a | n/a | 0.080 | 0.005 | 0.086 |
| well_switch | 6 | 0 | n/a | n/a | n/a | n/a | 0.062 | 0.002 | 0.103 |
| well_switch_silent | 6 | 0 | n/a | n/a | n/a | n/a | 0.089 | 0.005 | 0.103 |
| dp_drift_slow | 6 | 0 | n/a | n/a | n/a | n/a | 0.268 | 0.384 | 0.400 |
| dp_drift_with_checks | 6 | 0 | n/a | n/a | n/a | n/a | 0.061 | 0.002 | 0.086 |

### Alarm raises per scenario (configuration B)

| Scenario | ADV-101 | ADV-102 | ADV-103 | ADV-104 | ADV-105 | ADV-106 | ADV-107 | ADV-108 | ADV-109 | ADV-110 | Total |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| quiet | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| surge | 6 | 6 | 6 | 0 | 6 | 0 | 0 | 0 | 0 | 0 | 24 |
| stuck_dump_valve | 6 | 6 | 6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 18 |
| sluggish_dump_valve | 5 | 6 | 6 | 0 | 6 | 0 | 0 | 0 | 0 | 0 | 23 |
| foaming | 0 | 0 | 0 | 0 | 0 | 0 | 6 | 0 | 0 | 5 | 11 |
| slugging | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| level_drift | 0 | 0 | 0 | 0 | 0 | 6 | 6 | 0 | 0 | 6 | 18 |
| dp_drift | 6 | 9 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 6 | 21 |
| outage | 0 | 0 | 0 | 0 | 0 | 6 | 0 | 0 | 0 | 1 | 7 |
| emulsion | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 6 | 4 | 0 | 10 |
| emulsion_displacer | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 6 | 3 | 9 |
| emulsion_thin | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| gor_step | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| gor_ramp | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 3 | 3 |
| gor_step_down | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 3 | 3 |
| well_switch | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 2 |
| well_switch_silent | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 5 | 5 |
| dp_drift_slow | 6 | 22 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 6 | 34 |
| dp_drift_with_checks | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 19 | 19 |

### Chattering check (configuration B)

Each run holds one event, so an advisory should raise at most once per run. Repeat raises (second or later raise of the same advisory in a run): 32 in 114 runs. Fast re-raises (back within 10 min of its own clear): 13.

Gas-oil ratio change runs (real GOR step up, ramp, step down; not separator faults): 30 runs, advisories raised 13 (ADV-109 0, ADV-102 0).

## Configuration A (no DP transmitter)

ADV-101 and ADV-102 are not available. Visible symptoms are ADV-103 (dump at limit or not responding) and ADV-105 (inflow surge).

| Scenario | Runs | Runs with ADV-103 or ADV-105 | ADV-103 raises | ADV-105 raises | ADV-102 raises |
| --- | --- | --- | --- | --- | --- |
| quiet | 6 | 0 | 0 | 0 | 0 |
| surge | 6 | 6 | 6 | 6 | 0 |
| stuck_dump_valve | 6 | 6 | 6 | 0 | 0 |

## Emulsion band (configuration B, simulated)

Band grows from 1.0 h after demulsifier loss (first-order growth, assumed). 'emulsion': the local interface sensor reads the band top; 'emulsion_displacer': it is density weighted; 'emulsion_thin': a 4 cm band that should not alarm.

| Scenario | Runs | True band max (m) | Runs with ADV-108 | First ADV-108 (h, median) | Band at ADV-108 (m, median) | Band estimate error after 2.5 h (m) | True oil in water max (%) | Twin oil-in-water MAE (pp) | Runs with ADV-109 | First ADV-109 (h, median) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| emulsion | 6 | 0.35 | 6 | 1.59 | 0.21 | 0.075 | 5.6 | 1.65 | 4 | 1.42 |
| emulsion_displacer | 6 | 0.60 | 0 | n/a | n/a | 0.583 | 25.9 | 1.13 | 6 | 2.55 |
| emulsion_thin | 6 | 0.04 | 0 | n/a | n/a | 0.021 | 0.0 | 0.03 | 0 | n/a |

ADV-108 raises in the 96 non-emulsion runs: 0 (each one is a false emulsion advisory).
ADV-109 (oil carry-under) raises in the same 96 non-emulsion runs: 0.

Per-run rows are in the CSV written next to this file (132 runs).
