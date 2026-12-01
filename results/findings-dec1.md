# SepTwin findings, 1 Dec 2026 (work in progress notes)

All sim numbers are SIMULATED (our own model, assumed parameters). "Verified" = read on the cited page.

## 6a Foam fix (sim)
Cause found: foam makes LT-101 read +0.15 m high (sim fault model). DPT-101 is right. Old EKF trusted LT-101,
so it put the level 0.15 m too high; to keep DP consistent it pushed the interface down by about
850/170 x 0.15 = 0.75 m (oil/water density leverage) until it hit the 0.02 m clip.
Fix (septwin/twin/ekf.py, engine.py): LT-101 bias state + foam detector (LT-101 sample-to-sample jitter)
that opens bias learning for 20 min, then holds it; DPT-101 bias state; FT-101G gas meter used as a
measurement of GOR x Qin x (1-WC) with 5% 1-sigma (assumption: GOR known to 5%). New ADV-107 advisory
"LT-101 reading offset". ML regressor retrained on the new twin (simulated data only).

Full campaign, config B, 6 seeds (before = 24 Nov build, after = 1 Dec):
| Scenario | Interface RMS before | after |
| quiet | 0.038 | 0.034 |
| surge | 0.049 | 0.024 |
| stuck_dump_valve | 0.057 | 0.028 |
| sluggish_dump_valve | 0.042 | 0.034 |
| foaming | 0.519 | 0.046 |
| slugging | 0.038 | 0.060 (worse) |
| level_drift | 0.460 | 0.061 |
| dp_drift (300 Pa/h) | 0.331 | 0.093 |
| outage | 0.039 | 0.051 (worse) |
False advisories quiet: 0 in 144 h before and after. ADV-102 detection before 2% limit: 12/12 both.
Median lead: 20.6 min before, 23.4 min after. ML water-in-oil MAE all runs 0.496 -> 0.123 pp.
Side effects: dp_drift now raises ADV-107 (wrong attribution: blames LT-101) in 6/6 runs.
Foam detector checked on REAL Cranfield PRONTO separator level (air-water, no foam): jitter > 1.8x
baseline 13 to 42% of the time -> detector would false-trigger on real data; threshold untested on real data.

## 7 DP drift
Verified: Rosemount 3051C ranges 2-5 long-term stability +/-0.2% of URL for 10 years; 3051L ranges 2-3
+/-0.1% of URL for 1 year; range 2 URL 250 inH2O (621.6 mbar = 62.16 kPa). Source:
https://www.emerson.com/is/content/emerson/en/measurement-instrumentation/technical/products/pressure/documents/doc-rosemount-3051-00813-0105-4001.pdf
Our calc: 0.2% x 62.16 kPa = 124 Pa -> interface error 124/(9.81 x 170) = 0.074 m (10-yr limit, 3051C).
3051L 0.1% = 62 Pa/yr -> 0.037 m per year. Sim dp_drift (300 Pa/h) is thousands of times faster than spec.

## 5 Data (downloaded to data/)
- data/cranfield_pronto: PRONTO (Cranfield 3-phase rig, but air-water only), process CSVs 1 Hz, CC BY 4.0, https://zenodo.org/records/1341583
- data/petrobras_3w: 3 real severe-slugging well files, 3W v2.0.0, data CC BY 4.0, https://github.com/petrobras/3W
- data/volve_production: Volve daily well production, CC BY-NC-SA 4.0 copy, https://zenodo.org/records/24270845 ; GOR ~150 for every well -> looks allocated, not usable to test GOR variation
- data/univpm_multiphase_plant: UNIVPM water/air lab plant, CC BY 4.0, https://zenodo.org/records/16978349

## 6a UPDATE (later 1 Dec): GOR sensitivity check changed the design
Test: twin told GOR 47.5 instead of true 50 (5% error). The first fix COLLAPSED: quiet RMS 0.41 m, surge 0.29,
foaming 0.33 (3 seeds). The good numbers above depended on knowing GOR exactly. Without the gas meter: surge 0.22,
foaming 0.29, level drift 0.46.
Change: added a learned GOR correction state (held during foam) and set the LT-101 bias random walk outside
foam windows to 0 (so LT drift is no longer tracked; it falls back to the old low-confidence flag).
3 seeds, with 5% GOR error: quiet 0.040, surge 0.027, stuck valve 0.021, foaming 0.098, level drift 0.463
(low confidence 48% of time, as in the old build), slugging 0.060. Same results with exact GOR.
Logs: scratch/gor_sweep*.log

## FINAL full campaign (config B, 6 seeds, simulated), design after GOR fix, ML retrained
results/evaluation.md (after), results/evaluation_before_dec1.md (before).
| Scenario | RMS before | RMS final |
| quiet | 0.038 | 0.056 (worse, still under 0.08 target) |
| surge | 0.049 | 0.031 |
| stuck_dump_valve | 0.057 | 0.028 |
| sluggish_dump_valve | 0.042 | 0.032 |
| foaming | 0.519 | 0.106 |
| slugging | 0.038 | 0.070 (worse) |
| level_drift | 0.460 | 0.461 (not fixed, flagged low confidence as before) |
| dp_drift 300 Pa/h | 0.331 | 0.250 |
| outage | 0.039 | 0.051 (worse) |
Quiet+hazard: mean RMS 0.048 -> 0.038, worst max 0.138 -> 0.102. False advisories 0 in 144 quiet h (both).
ADV-102: 12/12 before limit (both); median lead 20.6 -> 23.3 min. ML water-in-oil MAE 0.496 -> 0.132 pp.
dp_drift still raises false ADV-101/102 (6/9 raises, same as before). dp_zero_shift (+124 Pa step), 3 seeds: 0.100 vs old 0.109.
Tests: 72 passed.

## 6b Published accuracy (verified on source pages)
- Rosemount 5300 guided wave radar: +/-3 mm reference accuracy (water, reference conditions). https://www.emerson.com/is/content/emerson/en/measurement-instrumentation/technical/products/level/documents/doc-rosemount-00813-0100-4530.pdf
- Tracerco Profiler: +/-1% typical (application dependent), 30 mm resolution. https://www.tracerco.com/wp-content/uploads/2019/09/Profiler-Product-Datasheet-LR.pdf
- Pressure-based regression, lab separator (Arvoh et al. 2013): RMSEP 17.7 mm oil/water, 14.5 mm gas/liquid. doi:10.1016/j.seppur.2013.01.045
- Kalman filter with hypothesis test, small lab tank: under 2 to 3.5% error, 3.3% false alarms. doi:10.55981/jet.682
- Not found: Drexelbrook RF admittance interface accuracy figure; field number for electrical tomography profiler (OTC 31315).

## Nigeria routes
- NUPRC production monitoring: https://www.nuprc.gov.ng/npms
- PTDF 2026 research grant (themes 2.6 digital twins, 2.7 brownfield retrofit; deadline 10 Feb 2027; lead must be senior academic): https://oilandgasresearch.ptdf.gov.ng/guidelines
- NCDMB US$50M R&D fund: https://www.ncdmb.gov.ng/us50m-nigerian-content-research-development-fund-approved/
- UNILAG Petroleum and Gas Engineering (Dr A. B. Ehinmowo, flow assurance): http://engineering.unilag.edu.ng/department/petroleum-and-gas-engineering/
