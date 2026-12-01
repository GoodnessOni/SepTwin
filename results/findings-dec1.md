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

# Round 2 (1 Dec, after 12:22): real data, emulsion, push
## New datasets found
- Zenodo 18781329 (CC BY 4.0, TotalEnergies + ESPCI, Zlobin et al., AIChE J 2026): REAL lab millifluidic continuous
  gravity settler, water-in-oil emulsion; dense-packed zone (emulsion layer) thickness L(t) and free-water interface hw(t)
  vs feed rate 3-8 mL/min and demulsifier 0-80 ppm. mm scale. https://zenodo.org/records/18781329 -> data/zenodo_dpz_settler/
- Cranfield 2015 benchmark (Ruiz-Carcel et al. 2015) now downloaded from MathWorks File Exchange 50938 (mlc-downloads zip URL works):
  data/cranfield_2015_benchmark/. https://www.mathworks.com/matlabcentral/fileexchange/50938
- Khatri et al. 2011 emulsion layer growth paper (real model emulsions, batch/continuous), tables only in PDF:
  https://www.ucalgary.ca/ENCH/AER/papers/Khatri,Andrade,Baydak,Yarranton_Coll%20Surf_2011.pdf
- Mendeley vprydgd9rb (Al-Kayiem, ASP emulsion gravity separation) and bk6rj2ms4x (emulsion thickness vs demulsifier): not yet checked.

## Round 2: foam detector on REAL data (scripts/real_data_check.py -> results/real_data_check.md)
Real level series with no foam: PRONTO LI502 (4 day files, 17 h) + Cranfield 2015 LI504 and LI405 (38 series), 87 h total.
- Real finding: level scatter rises 10 to 50x when inlet water/air rates are raised (PRONTO day 4: step sd 0.008% -> 0.50%).
  So scatter alone cannot tell foam from flow-driven waves.
- v1 (fixed 1.8x): flagged 18.6% of time, 48.6 triggers/day (all false).
- v2 (self-learned baseline + 300 s persistence + inlet-flow-change excuse, thr 1.8/1.4): 5.4% of time, 2.5 triggers/day;
  but blind (excused) 70% of the time on these rigs because flows change every few minutes. Not solved; reduced.
- Sim with v2: foaming RMS 0.102 (v1 0.098), quiet/surge/slug unchanged (3 seeds). Needed provisional learning with hysteresis.

## Round 2: emulsion plan (in progress)
Plant: emulsion (dense-packed zone) band thickness L(t), water fraction phi(t) 0.55->0.75 as it compacts. Growth
first-order to L_max (layer growth with coalescence rate proportional to layer volume: Khatri et al. 2011,
https://www.ucalgary.ca/ENCH/AER/papers/Khatri,Andrade,Baydak,Yarranton_Coll%20Surf_2011.pdf ; DPZ thickness grows with feed
rate and falls with demulsifier: Zlobin et al. data https://zenodo.org/records/18781329).
DP sees the mass-equivalent interface. Local interface sensor variants: reads TOP of emulsion (guided wave radar often does,
Emerson note) or mass-weighted (displacer). Twin: emulsion estimate from (setpoint - DP interface)/(1-phi) when dump loop
in control; ADV-108.

## Round 2: emulsion implemented (sim), quick 2-seed check before full run
- emulsion (band top sensor, 0.35 m band): ADV-108 at 1.57 to 1.61 h (band started 1.0 h); band estimate error ~0.08 m after 2.5 h.
- emulsion_thin (4 cm): no ADV-108. emulsion_displacer: invisible (no ADV-108) while true oil in water reaches 25%. Honest limit.
- After gating (no other advisories in 30 min, LT/DP residuals < 0.25, re-learn reference after upsets):
  false ADV-108 only in stuck_dump_valve seed 0 (true low interface when the valve stuck).
- Twin oil-in-water estimate still ~0 in emulsion case though truth 5%: carry-under very sensitive to free-water depth; NOT fixed.

## Contacts (verified pages, for the parent's drafts)
- PTDF 2026 grant enquiries: Nkechi Ofoegbu n.ofoegbu@ptdf.gov.ng, Seno Albert s.albert@ptdf.gov.ng, Usman Micheal Oluwasegun
  u.oluwasegun@ptdf.gov.ng. Source: https://oilandgasresearch.ptdf.gov.ng/guidelines
- Dr Adegboyega Bolu Ehinmowo, UNILAG, aehinmowo@unilag.edu.ng; PhD Cranfield University 07/2015, Energy (Oil and Gas
  Engineering) - same university as the PRONTO / 2015 benchmark rig. Source: https://engineering.unilag.edu.ng/staff/adegboyega-bolu-ehinmowo/education/

## Round 2 FINAL full campaign (6 seeds, config B, simulated) -> results/evaluation.md (90 runs)
- Quiet: 0 advisories in 144 h. ADV-102: 12/12 before limit, median lead 23.3 min (unchanged). ML water-in-oil MAE 0.108 pp.
- Foaming RMS 0.111 m with foam detector v2 (0.106 with v1; 0.519 on 24 Nov build).
- Emulsion (band-top sensor): ADV-108 in 6/6 runs, median 1.59 h (band started 1.0 h), band 0.21 m at alarm,
  band estimate error 0.083 m after 2.5 h. Before: no emulsion advisory existed (0/6).
- Emulsion thin (4 cm): 0 ADV-108. Emulsion with displacer sensor: 0/6 detected, true oil in water up to 26% - NOT solved.
- False ADV-108 in non-emulsion runs: 2 of 54 (both stuck_dump_valve, real low interface).
- Twin oil-in-water MAE in emulsion runs 2.2 pp (truth up to 5.8%): carry-under estimate still poor.
- Tests: all pass (step 4 alarm count 8; ADV-107 text uses provisional foam flag).
- PUSHED 1 Dec: origin https://github.com/GoodnessOni/SepTwin main 998503b..9f8046b (no force). Raw data not committed (data/* ignored).

# Round 3 (1 Dec, after 13:44): solve foam blind time, emulsion displacer/thin, oil-in-water
Plan: (1) learned expected-scatter model from real Cranfield data, split by series; (2) oil carry-under monitor from
FT-101O vs FT-101G (oil leaving by the water line shows as less oil-line flow per unit gas); (3) thin band physics check.

## Round 3 step 1: foam detector v3 on REAL held-out data (scripts/foam_scatter_model.py -> results/foam_model_real.md)
Expected level scatter learned (gradient boosting) from inlet air/water level, change and fluctuation, separator pressure
noise and valve noise; split by series, stratified so each condition (normal, 6 seeded faults incl. slugging) is in training;
threshold picked out-of-sample (leave-one-series-out) for <= 0.5 false triggers/day on training series.
Held out: 20 real series, 42.8 h (no foam):
- v2: 11.0% flagged, 5.05 false triggers/day, blind 54.7%.
- v3: 7.0% flagged, 1.68 false triggers/day, blind 7.8% (warm-up only, never excused).
- Semi-synthetic foam (simulated foam signature, scatter up to 4x, added to real held-out series): v2 6/21, v3 8/21.
Honest reading: unexplained normal scatter on these rigs varies about 4-5x, so a 4x foam scatter rise cannot be
separated reliably by scatter alone, whatever the model. Scatter is weak evidence; a second independent signal is needed.
In-sample thresholds (first attempt) gave 21/21 detection but 10 false triggers/day on held-out: overfitting, discarded.

## Round 3 step 2: multi-signal foam evidence in the twin (SIMULATED)
New path B: LT-101 compared with the liquid level implied by DPT-101 (interface taken at its setpoint while the dump
loop is in control). Foam lifts LT-101 (about +0.15 m here) but adds almost no weight, so the gap opens; normal noise of
the gap is about 0.007 m. Foam confirmed when gap > 0.05 m for 300 s AND LT-101 sample-to-sample scatter > 1.4x its own
baseline (baseline learned only while LT and DP agree). A drifting LT-101 opens the gap without scatter: not foam.
Worst-case test (scatter path forced "excused" all the time, as if the inlet flow never stopped changing), 2 seeds:
- foaming: without path B flagged 0%, interface RMS 0.514 m; with path B flagged 73%, RMS 0.116 m.
- quiet, level_drift, surge: 0% flagged both ways (no new false foam).
Limitation: real Cranfield rigs have no DP on the same vessel, so path B is checked in simulation only.

## Round 3 step 3: emulsion seen through its consequence, oil carry-under (SIMULATED)
Plant fix first: the simulated water line now really carries its oil (before, oil in water was reported but not removed
from the oil inventory, so the oil line flow did not drop). Mass balance still closes (balance test).
New monitor septwin/twin/carryunder.py: oil in = FT-101G / gas-oil ratio, oil out of the oil line = FT-101O x (1 - water
in oil). The ratio (oil line / gas) is learned in normal running and frozen while carry-under is suspected; the gap is
oil leaving with the water. Gated: no foam, steady total level, steady inlet and dump flow, twin confidence normal.
Works with ANY interface sensor (displacer, DP or none), because it uses only the three outlet flow meters.
New advisory ADV-109 "Oil leaving with the produced water (carry-under) suspected": set 5% oil in water, clear 3%, 600 s.
First check, seed 0:
- emulsion_displacer: twin oil-in-water MAE 10.88 pp before the monitor, 1.19 pp with it (truth up to 25.9%).
- quiet 6 h: largest estimate 2.4% (truth 0), below the 5% set point. surge: largest 1.5%.
- slugging: monitor never valid (flows never steady), so it stays silent there by design.
Limit, plainly: a real change in gas-oil ratio (well switch) looks the same as carry-under to these meters. Gas-oil ratio
normally changes over days to weeks and an emulsion over hours; the ratio is learned slowly (6 h) and the advisory text
says "or the gas-oil ratio changed". Minimal extra measurement that removes this: an oil-in-water analyser on the water
outlet (fluorescence type) or a water-cut meter on the inlet.

## Round 3 step 4: the 4 cm band (physics, not fixable with DP)
4 cm band, water fraction 0.75: the mass-equivalent interface the DP cell sees moves only (1 - 0.75) x 4 cm = 1 cm, which
is 170 kg/m3 x 9.81 x 0.01 m = about 17 Pa. Rosemount 3051 installed total performance is 0.14% of span (about 35 Pa on a
25 kPa span) and 10-year stability 0.2% of URL:
https://www.emerson.com/is/content/emerson/en/measurement-instrumentation/technical/products/pressure/documents/doc-rosemount-3051-00813-0105-4001.pdf
So 17 Pa is below what the DP cell can promise: not reliably detectable by DP, and no algorithm changes that. The flow
balance does not see it either, because a 4 cm band leaves about 3 cm less free water and almost no extra oil in water.
Minimal extra measurement: a guided wave radar interface transmitter that reports both the emulsion top and the water
interface (Emerson describes measuring both with one probe in a desalter, and says layers under 50 mm do not stop the
interface measurement):
https://www.emerson.com/is/content/emerson/en/measurement-instrumentation/marketing/products/level/documents/doc-rosemount-00830-2300-4530.pdf
https://www.emerson.com/is/content/emerson/en/measurement-instrumentation/technical/products/level/documents/dl-rmt-5300-level-transmitter-guided-wave-radar-78542.pdf
Even then a 4 cm band is at the edge (Emerson's minimum separable top layer is 25 mm). Honest answer: a 4 cm band is
also of little process consequence; the twin targets bands that matter (tens of cm) and says so.

## Round 3 step 5: 6-seed evaluation, 90 runs (SIMULATED), results/evaluation.md (round 2 kept as evaluation_round2_dec1.md)
Guarantees: quiet 0 advisories in 144 h (same); ADV-102 12/12 before the limit, median lead 23.2 min (was 23.3).
| Item | Round 2 | Round 3 |
| emulsion_displacer detected | 0/6 | 6/6 by ADV-109, median 2.55 h (band starts 1.0 h) |
| emulsion_displacer oil-in-water MAE | 13.36 pp | 1.11 pp (truth up to 25.9%) |
| emulsion (top sensor) oil-in-water MAE | 2.2 pp | 1.24 pp (truth up to 5.6%) |
| emulsion (top sensor) ADV-108 | 6/6, 1.59 h | 6/6, 1.59 h; ADV-109 also in 5/6, 1.45 h |
| emulsion_thin (4 cm) | 0 alarms | 0 alarms (true oil in water 0.0%: no consequence to see) |
| false ADV-109 in 54 non-emulsion runs | n/a | 0 |
| false ADV-108 in 54 non-emulsion runs | 2 | 2 (stuck dump valve, unchanged) |
| foaming interface RMS | 0.111 m | 0.111 m |
Worse: ML water-in-oil MAE 0.108 -> 0.118 pp; one ML test fails (ML 0.0080 vs physics 0.0073 x 1.1 on a surge run) because
the ML layer was trained on the old plant, where oil in water did not leave the oil inventory. Next: retrain and re-check.
ADV-109 chatters a little in the top-sensor emulsion case (11 raises in 6 runs).

## Round 3 final check (6 seeds, 90 runs, retrained ML layer), results/evaluation_round3_dec1.md
Quiet 0 in 144 h; ADV-102 12/12, median lead 23.2 min; ML water-in-oil MAE 0.105 pp (round 2: 0.108). This is the
"before" for round 4.

## Round 4 (started 4:51 PM WAT): GOR vs carry-under, ADV-109 chattering, false ADV-108 in stuck valve
Code done so far (SIMULATED checks, seeds 0 and 1):
1. New scenarios gor_step (+15% step), gor_ramp (+20% over 2 h), gor_step_down (-15%).
   Before: gor_step and gor_ramp raised ADV-109 in 2/2 and 2/2 runs (false carry-under). gor_step_down raised
   ADV-102, ADV-103, ADV-101 and ADV-107 (false carry-over chain: the twin read less gas as less oil coming in).
   Fixes: (a) GOR change detector: FT-101G moves more than 5% against its 30 min average while the liquid total and the
   oil line stay within 3%; it reopens the GOR correction state in the EKF and makes the carry-under ratio re-learn.
   (b) Water-line consistency: real carry-under moves flow from the oil line to the water line; a GOR change moves only
   the gas. ADV-109 needs the water-line excess to be at least half the gas-balance carry-under.
   After: 0 advisories in gor_step, gor_ramp, gor_step_down (2 seeds each); emulsion_displacer still ADV-109 at 2.6 h and 2.5 h.
2. Anti-chatter: minimum on-time (latch) added to the alarm state machine; ADV-109 off-delay 600 -> 1800 s, minimum
   on-time 3600 s, deadband widened (set 5%, clear 3% -> 2%); ADV-109 suppressed by design while ADV-108 is active (same
   root cause, ADV-108 now quotes the oil-in-water figure); ADV-103 off-delay 60 -> 900 s.
3. Dump valve check: FT-101W against what the interface controller output LIC-102.OP asks for (now published, it is an
   existing DCS signal). Gap over 10% of capacity for 5 min raises ADV-103 "not responding", which also blocks ADV-108.
   stuck_dump_valve seeds 0 and 3 (the 2 false ADV-108 runs): ADV-108 gone; ADV-103 now at 0.85 h and 0.96 h instead of
   1.50 h and 1.60 h (valve stuck at 0.5 h).
Sources: chattering = activates and clears three or more times in one minute (ISA-18.2 criterion as cited by
https://www.sciencedirect.com/science/article/abs/pii/S0098135413000902 and
https://www.chemengonline.com/alarm-management-numbers/?printmode=1 ; deadband first, then on/off delays:
https://www.octave.com/learn/resources/blogs/taming-wild-alarm-system-part-three ; "Suppressed by Design" and
state-based alarming in ISA-18.2: https://www.isa.org/getmedia/55b4210e-6cb2-4de4-89f8-2b5b6b46d954/PAS-Understanding-ISA-18-2.pdf ;
first-out / consequential alarm suppression: https://www.emerson.com/is/content/emerson/en/systems-and-software/deltav-distributed-control-system-dcs/white-papers/documents/advanced-alarming-modules.pdf ;
EEMUA 191 logical suppression section 6.3.2: https://www.eemua.org/getattachment/9d3f8071-55c3-49bf-a74a-3bf6ad4a2e0f/Contents-EEMUA-Publication-191-Edition4-November-2024.pdf
Plain note: ADV-109's pattern (raise, clear, raise again hours later) is "repeating", not chattering by the strict
one-minute criterion, but it is still two raises for one event, so it is fixed the same way.

## Round 4 progress 2 (SIMULATED, 3 seeds unless stated)
- GOR detector made robust: first version (5% gas vs liquid, 2 min vs 30 min) fired 7 to 14 times per run in
  surge, sluggish valve, slugging and stuck valve. Now two paths (fast: oil-to-gas ratio jump over 10% for 2 min;
  slow: over 5% for 15 min, 10 min vs 60 min averages), gated on steady level and no liquid swing over 15%.
  Fires once in gor_step, gor_step_down, well_switch_silent; 0 in slugging, emulsion, emulsion_displacer.
- New scenarios well_switch (GOR -15%, inflow -10 m3/h, water cut 0.40 to 0.45, announced by WELL-SEL tag) and
  well_switch_silent (same, not announced). Before: false ADV-102 + ADV-103 chains in 3/3 runs. After: 0/3 and 0/3.
- Found and fixed: sluggish_dump_valve re-raised ADV-102 a second time (about 2.2 h) after my first valve-check
  version; removed the valve fault from the ADV-102 look-ahead. Now 1 ADV-102 per run.
- Found and fixed: "dump valve stuck" logic (ADV-103) fired whenever the interface ESTIMATE was high with steady dump
  flow, including dp_drift (7 false ADV-103 in 6 runs in round 3) and well_switch_silent. Now it needs the valve to be
  seen not following LIC-102.OP. dp_drift 3 seeds: 0 ADV-103.
- Not fixable with these instruments: dp_drift still raises ADV-101 and ADV-102 (the twin's interface estimate follows
  the drifting DP cell). DPT-101 drifting up and the local interface transmitter reading low look the same from the
  control room; suppressing would also hide a real hazard. Fixed what can be: the cause text now says the dump loop is
  not opening, so DPT-101 or the local interface transmitter is wrong, check with try-cocks or the sight glass.
  Minimal extra: a periodic sight-glass or try-cock reading entered into the twin (LG-101 input already exists).

## Round 4 full sweep (6 seeds, 120 runs, SIMULATED): results/evaluation_round4_dec1.md
Guarantees: quiet 0 advisories in 144 h; ADV-102 12/12 before the limit, median lead 23.0 min (round 3: 23.2).
ML water-in-oil MAE 0.097 pp (round 3: 0.105). 82 tests pass.
- GOR runs (step up, ramp, step down, well switch announced and silent): 30 runs, 0 advisories (before: ADV-109 in
  gor_step and gor_ramp, false ADV-102/103 chains in gor_step_down and well switches).
- ADV-109: emulsion_displacer 6/6, median 2.55 h (same as round 3, so no lead lost); emulsion top sensor 4 raises in
  6 runs (round 3: 11 in 6); 0 false in 84 non-emulsion runs.
- ADV-108: 0 false in 84 non-emulsion runs (round 3: 2, stuck valve); 6/6 true emulsion, median 1.59 h (same).
- stuck_dump_valve ADV-103 now median about 0.95 h instead of 1.5 h (valve stuck at 0.5 h).
- dp_drift ADV-103: 0 (round 3: 7). dp_drift still ADV-101 6 and ADV-102 9 (3 repeat raises): next step.
- Worse: emulsion (top sensor) oil-in-water MAE 1.30 -> 1.65 pp, because the water-line consistency check now holds
  back the carry-under figure when the water line does not confirm it.

## Round 4 step: closing the DPT-101 drift gap with operator interface checks (SIMULATED, seeds 0 and 1)
New: LG-101 (sight glass or try-cock reading entered by the operator) used in configuration B. Each reading is
compared with the twin's DP-based interface and with the setpoint the local interface loop holds:
- reading near setpoint but not near the twin: "DPT-101 wrong", DPT-101 zero re-set (80% of the gap);
- reading near the twin but away from setpoint while the dump loop is calm: "local interface transmitter wrong";
- repeated corrections learn a drift rate (learned 24 to 30 Pa/h against a true 30 Pa/h, seed 0 and 1);
- emulsion monitor re-learns its normal position 2 h after a re-zero (first version raised false ADV-108 3 times
  per 24 h run after corrections; now 0).
New ADV-110 "Interface check requested (sight glass or try-cocks)" (low priority): DP estimate over 10 cm from
setpoint for 15 min while the dump loop is calm and no reading in the last 2 h. Minimum on-time 1 h, off-delay 30 min.
Reading error assumed 5 cm (1 sigma). No published accuracy figure for manual sight-glass interface reading was found;
known error sources (staining, oil trapped between nozzles, interface between glasses):
https://control.com/textbook/continuous-level-measurement/level-gauges-sightglasses/ and
https://instrumentationtools.com/manual-level-measurement/
dp_drift_slow (+30 Pa/h, 24 h), seed 0: no checks interface RMS 0.278 m, ADV-101 1 and ADV-102 6 false raises;
12 h checks + answering ADV-110: RMS 0.052 m, 0 false ADV-101/102/108; 8 h routine checks only: RMS 0.128 m, ADV-101 1;
24 h routine only: RMS 0.188 m, ADV-101 2. Full table (3 seeds) goes to results/dp_checks_sensitivity.md.

## Round 4 close (WAT 8:52 PM, 1 Dec 2026)
Tests: 83 passed, 0 failed (results/pytest_round4.log). The two configuration A failures
(test_published_tags_are_incomplete_and_hide_truth, test_sight_glass_only_every_four_hours)
were a first-reading timing change for shift checks; first reading is again at t = 0 when
the offset is 0 (29f579d).
Sweep (SIMULATED, 6 seeds, 132 runs, results/evaluation_round4_dec1.md): ADV-102 12/12 before
the 2% limit, median lead 23.0 min. ADV-108 false 0 in 96 non-emulsion runs (was 2). ADV-109
false 0; displacer emulsion 6/6 at 2.55 h. GOR / well-switch: 0 ADV-109 and 0 ADV-102.
Quiet: 1 advisory in 144 h, seed 3, ADV-110 (sight-glass check request), not a process fault.
That breaks the "0 in 144 h" guarantee. ADV-110 also raised in some GOR and well-switch runs
(13 in 30) and 19 times in 6 dp_drift_with_checks runs (repeats). Not fixed tonight.
Sight-glass sensitivity (3 seeds, results/dp_checks_sensitivity.md), DPT-101 +30 Pa/h, 24 h:
no checks RMS 0.262 m, 3 false ADV-101 and 16 false ADV-102; 12 h checks plus answering ADV-110
RMS 0.061 m, 0 false ADV-101/102/108.

## ADV-110 fix (WAT 9:43 PM, 1 Dec 2026), 84 tests pass
Rules now: 30 min on-delay, gap must have grown 3 cm in 2 h (or be 20 cm), held during a detected
gas-oil ratio change, and no second request within 8 h unless the gap has grown another 3 cm.
Before (132-run sweep, 86f35b9) vs after (this check, 6 seeds):
| Set | Before | After |
| Quiet, 144 h | 1 ADV-110 (seed 3) | 0 |
| GOR / well switch, 30 runs | 13 ADV-110, 0 ADV-102 | 3 ADV-110 (gor_step_down seed 4, well_switch_silent seeds 2 and 5), 0 ADV-102 |
| dp_drift_with_checks, 6 runs | 19 ADV-110 | 12 ADV-110 (1 to 3 per run) |
| Interface RMS, 12 h checks plus ADV-110 | 0.061 m (3 seeds) | 0.080 m (6 seeds) |
ADV-102 still 12/12, median lead 23.0 min. ADV-109 false 0 in these runs. One false ADV-108 remains
in dp_drift_with_checks seed 1 (not fixed here). The 3 leftover ADV-110 in GOR/silent well switch
are after the 1 h settling window; a longer hold would hide a real drift that starts at the same time.

## Leftover ADV-108 / ADV-110 fixes (WAT 11:19 PM, 1 Dec 2026)
Code: smarter sight-glass verdict (reading closer to the dump-loop setpoint than to the DP estimate
means DPT-101 is wrong); ADV-108 withheld while that verdict or a learned DP drift rate is in
force; gas-oil ratio / well-switch hold for ADV-110 extended from 1 h to 3 h; ADV-110 capped at
two requests per 24 h, with a third allowed only if the gap is still 15 cm (the learned rate is
not keeping up).
Before = 154c9ce check (6 seeds). After = this check (6 seeds, plus the 144 h quiet from the
b86d040 run of the same quiet / GOR rules).
| Item | Before | After |
| False ADV-108 in dp_drift_with_checks seed 1 | 1 | 0 (0 in all 6 seeds) |
| ADV-110 in gor_step_down seed 4, well_switch_silent 2 and 5 | 3 | 0 (0 in all 30 GOR / well-switch runs) |
| ADV-110 in 6 dp_drift_with_checks runs | 12 (1 to 3 per run) | 13 (2, 2, 3, 2, 2, 2): the extra one on seed 2 is a needed third request at 11.92 h, gap still 15 cm |
| Interface RMS, same 6 seeds | 0.080 m | 0.079 m (seed 2 was 0.145 m when the third request was blocked, now 0.105 m) |
| Quiet, 144 h | 0 | 0 |
| ADV-102 | 12/12, median lead 23.0 min | 12/12, median lead 23.0 min |
| ADV-109 false in these runs | 0 | 0 |
Trade-off, stated plainly: bringing RMS from 0.079 m down to the earlier 0.061 m (3 seeds, more
frequent early checks) would mean raising ADV-110 more often in the first 8 h. That is the
pattern we removed. The 12 h routine readings plus at most two (rarely three) requests leave a
residual of about 2 cm of RMS versus that earlier figure. I did not put the frequent early
requests back.
