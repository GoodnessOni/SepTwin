# Calibration profile: before and after (all simulated)

Run on the build box, 1 Dec 2026, about 22:45 WAT. Script: `addons/dwsim/calibration_eval.py`
(raw numbers: `results/calibration_eval.json`). Code: `septwin/addons/calibration.py`.

## What the calibration profile is

A profile replaces three of the twin's fluid beliefs. Nothing else in the twin changes.

| Profile | Oil density at vessel conditions | Water density | Separator gas-oil ratio | Source |
| --- | --- | --- | --- | --- |
| none (design, the default) | 850 kg/m3 | design value | 50 Sm3/m3 | design basis (`septwin/params.py`) |
| `dwsim-oil-gor` | 828.2 kg/m3 | design value | 39.7 Sm3/m3 | DWSIM 9.0.5 Peng-Robinson flash at 10 barg, 40 C (`results/dwsim_flash.json`) |
| `dwsim-oil-gor-water` | 828.2 kg/m3 | 1018.3 kg/m3 (brine, TEOS-10, SA 35 g/kg) | 39.7 Sm3/m3 | same flash, plus brine density |

**The profile is off by default.** The plain demo, the addition commands and every existing test
use the design values. A profile is used only when code asks for it
(`make_twin(profile=PROFILES["dwsim-oil-gor"]())`).

## What was run

The carry-over set: surge and stuck dump valve, seeds 0 to 5 (12 hidden-hazard runs), plus quiet
running, 6 h for each of seeds 0 to 5 (36 h), to count false advisories. Each profile was run
against two plants: the design plant (fluid as designed) and a "DWSIM plant" (fluid as DWSIM
says). 108 runs. Lead time = time from ADV-102 (water-in-oil warning) to water in oil passing 2%.
Interface error = twin estimate minus plant truth, after a 30 min warm-up; "RMS" is the mean of the per-run RMS over all 18 runs of a row, "worst" the largest single error, "quiet bias" the mean error on the quiet runs.

## Results

| Plant | Twin profile | Detected before limit | Lead time, median (min) | Lead time, worst (min) | Interface RMS (m) | Interface worst (m) | Quiet bias (m) | False advisories in 36 h quiet |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| design | none | 12 / 12 | 22.9 | 16.6 | 0.037 | 0.092 | +0.050 | 0 |
| design | dwsim-oil-gor | 12 / 12 | 28.2 | 18.1 | 0.098 | 0.174 | +0.140 | 6 (ADV-110) |
| design | dwsim-oil-gor-water | 12 / 12 | 27.0 | 17.9 | 0.078 | 0.141 | +0.107 | 3 (ADV-110) |
| DWSIM | none | 12 / 12 | 16.7 | **8.4** | 0.058 | 0.125 | -0.062 | 1 (ADV-110) |
| DWSIM | dwsim-oil-gor | 12 / 12 | 22.4 | 15.7 | 0.028 | 0.072 | +0.038 | 0 |
| DWSIM | dwsim-oil-gor-water | 12 / 12 | 21.3 | 13.3 | **0.014** | **0.045** | +0.010 | 0 |

## What it means, in plain words

1. **When the real fluid is the DWSIM fluid, calibrating helps a lot.** Uncalibrated, the
   worst warning comes only 8.4 min before the limit (target T2 is at least 15 min) and the
   interface error is 0.058 m RMS. With the oil-and-gas-ratio profile, the worst lead time is
   15.7 min and the median 22.4 min, with no false advisories. Adding the water density makes the
   interface the most accurate (0.014 m RMS, 0.045 m worst) but the worst lead time drops to
   13.3 min, because an accurate interface is no longer biased high, which had been giving extra
   early warning.
2. **Calibrating to the wrong fluid hurts.** On the design plant, the DWSIM profile makes the twin
   read the interface 0.11 to 0.14 m too high, which gives earlier warnings (median 27 to 28 min)
   but also 3 to 6 false ADV-110 sight-glass requests in 36 h and fails T1's 0.15 m maximum in
   the oil-and-gas-ratio case. Longer lead time here is a symptom of bias, not a gain.
3. So the profile is **a pilot step driven by a well test on the real vessel**, not a switch to
   turn on by default. The DWSIM numbers are for a surrogate fluid, not a real crude.
4. For the pitch: "A process simulator showed our fluid assumptions were off by 3% in density and
   20% in gas ratio. If we did not calibrate, the warning could shrink to 8 minutes. After
   calibrating from a well test, it is back above 15 minutes in every run." All simulated.

## Well-test calibration procedure (for a pilot)

Do this once at commissioning, then again when the wells feeding the separator change, when water
cut moves by more than about 10 points, or monthly.

1. **Pick a stable period.** A routine well test or a period of at least 4 h with no well
   switches, no level or pressure set-point changes and no dump valve at its limit.
2. **Average the meters over the period:** separator pressure (PT-101) and temperature
   (TT-101), oil outlet flow (FT-101O, volume at separator conditions), gas outlet flow
   (FT-101G, standard m3), water outlet flow (FT-101W).
3. **Gas-oil ratio at the separator** = average FT-101G divided by average FT-101O. Cross-check
   with the well-test report; if they differ by more than 10%, find out why before using it.
4. **Oil density at vessel conditions.** Best: the Coriolis density reading on the oil outlet
   line, if one is fitted, corrected to separator pressure and temperature. Otherwise: a
   pressurised live-oil sample from the oil outlet, density measured in a lab at separator
   pressure and temperature. A dead-oil API gravity alone is not enough (it misses the gas in
   solution, which is what moved 850 to 828 here).
5. **Water density.** Produced-water sample: measure density (or salinity and convert) and
   correct to separator temperature.
6. **Check against the interface.** With two sight-glass (LG-101) interface readings at
   different levels, compute the interface from DPT-101 using the new densities. It should agree
   with the sight glass within about 3 cm. If not, the densities or the DP transmitter range are
   wrong; do not use the profile.
7. **Enter the profile** (`CalibrationProfile(name, rho_oil, rho_water, gor_sm3_per_m3,
   source)`), recording the date, well line-up and sample IDs in `source`.
8. **Shadow-run for 7 days** before trusting it: the twin runs advisory-only beside operators.
   Accept if the quiet interface bias against sight-glass checks is within about 5 cm and there
   are no more than 1 false advisory per 24 h (target T3). Otherwise revert to the previous
   profile.

## Limits

- All runs are simulated; the "DWSIM plant" is SepTwin's own plant with DWSIM's fluid numbers.
- The profile covers three fluid numbers only; carry-over correlations, emulsion and foam are not
  calibrated.
- DWSIM dynamic mode (moving levels in DWSIM itself) was deliberately left out; the static
  cross-check is enough for the pitch.
