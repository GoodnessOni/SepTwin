# SepTwin evaluation results

All figures are simulated. No field data is claimed. Lead time is minutes before true water in oil exceeds 2% (an assumed off-spec limit for testing only). Instruments-only detection is the first time the water dump is at 95% of its 80 m3/h capacity, which is visible on FT-101W. Grab-sample detection is the first 2-hourly sample after the limit. Configuration B is the headline; configuration A cannot track the interface.

Seeds: 0, 1, 2, 3, 4, 5. Grab-sample interval: 2 h.

## Quiet running (configuration B)

- 6 runs, 144 simulated hours.
- Advisories raised: 0.
- False advisories per quiet hour: 0.0000.
- False advisories per 24 h: 0.000 (proposal target: at most one).

## Hidden-hazard detection (configuration B)

Scenarios: surge, stuck_dump_valve. 12 of 12 runs crossed the 2% water-in-oil limit.

| Method | Detection rate before the 2% limit | Median lead time (min) |
| --- | --- | --- |
| Twin ADV-102 | 100.0 % | 20.6 |
| Instruments only (dump at capacity) | 50.0 % | 24.8 |
| 2-hourly grab sample | 0.0 % | -14.5 |

A negative lead time means the method only saw the off-spec oil after the limit.

## Soft-sensor water-in-oil MAE (percentage points, configuration B)

- ML, all runs: 0.496
- Physics correlation, all runs: 2.707
- ML, hidden-hazard runs that crossed 2%: 0.399
- Physics, hidden-hazard runs that crossed 2%: 8.091

## Interface estimation error (configuration B)

- Quiet and hidden-hazard runs: mean RMS 0.048 m, worst max 0.138 m (proposal target: RMS at most 0.08 m, maximum at most 0.15 m).
- Foaming, LT drift and DP drift: mean RMS 0.437 m, worst max 0.608 m. On foaming and LT drift the twin marks low confidence; DP drift still looks like a water-cut rise (planned: slow-loop sample check).
- All config B runs in this campaign: mean RMS 0.175 m, worst max 0.608 m.

## Advisory raise counts by ISA-18.2 id (configuration B, all scenarios in this campaign)

| Id | Title | Raises |
| --- | --- | --- |
| ADV-101 | Estimated interface high | 24 |
| ADV-102 | Water carry-over predicted | 33 |
| ADV-103 | Water dump valve at limit or not responding | 25 |
| ADV-104 | Gas blow-by risk | 0 |
| ADV-105 | Inflow surge | 12 |
| ADV-106 | Twin estimates low confidence | 18 |

## Per-scenario detail (configuration B)

| Scenario | Runs | Crossed 2% | Twin detect-before-limit | Twin lead median (min) | Inst. lead median (min) | Grab lead median (min) | Interface RMS (m) | MAE ML (pp) | MAE physics (pp) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| quiet | 6 | 0 | n/a | n/a | n/a | n/a | 0.038 | 0.002 | 0.086 |
| surge | 6 | 6 | 100.0 % | 18.8 | 24.8 | -58.2 | 0.049 | 0.157 | 3.898 |
| stuck_dump_valve | 6 | 6 | 100.0 % | 21.8 | n/a | -14.5 | 0.057 | 0.641 | 12.284 |
| sluggish_dump_valve | 6 | 0 | n/a | n/a | n/a | n/a | 0.042 | 0.005 | 0.105 |
| foaming | 6 | 0 | n/a | n/a | n/a | n/a | 0.519 | 0.025 | 0.300 |
| slugging | 6 | 0 | n/a | n/a | n/a | n/a | 0.038 | 0.002 | 0.079 |
| level_drift | 6 | 0 | n/a | n/a | n/a | n/a | 0.460 | 0.206 | 0.082 |
| dp_drift | 6 | 0 | n/a | n/a | n/a | n/a | 0.331 | 3.421 | 7.441 |
| outage | 6 | 0 | n/a | n/a | n/a | n/a | 0.039 | 0.002 | 0.086 |

### Alarm raises per scenario (configuration B)

| Scenario | ADV-101 | ADV-102 | ADV-103 | ADV-104 | ADV-105 | ADV-106 | Total |
| --- | --- | --- | --- | --- | --- | --- | --- |
| quiet | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| surge | 6 | 6 | 6 | 0 | 6 | 0 | 24 |
| stuck_dump_valve | 6 | 6 | 6 | 0 | 0 | 0 | 18 |
| sluggish_dump_valve | 6 | 13 | 6 | 0 | 6 | 0 | 31 |
| foaming | 0 | 0 | 0 | 0 | 0 | 6 | 6 |
| slugging | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| level_drift | 0 | 0 | 0 | 0 | 0 | 6 | 6 |
| dp_drift | 6 | 8 | 7 | 0 | 0 | 0 | 21 |
| outage | 0 | 0 | 0 | 0 | 0 | 6 | 6 |

## Configuration A (no DP transmitter)

ADV-101 and ADV-102 are not available. Visible symptoms are ADV-103 (dump at limit or not responding) and ADV-105 (inflow surge).

| Scenario | Runs | Runs with ADV-103 or ADV-105 | ADV-103 raises | ADV-105 raises | ADV-102 raises |
| --- | --- | --- | --- | --- | --- |
| quiet | 6 | 0 | 0 | 0 | 0 |
| surge | 6 | 6 | 6 | 6 | 0 |
| stuck_dump_valve | 6 | 0 | 0 | 0 | 0 |

Per-run rows are in the CSV written next to this file (72 runs).
