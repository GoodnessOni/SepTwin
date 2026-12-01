# DWSIM cross-check of the SepTwin separator model (proposal target T4)

Date: 1 Dec 2026. **Every number here is simulated.** The fluid is a surrogate light crude made of
11 pure compounds plus water, fitted to SepTwin's design basis. It is not field data or a
characterised Nigerian crude.

## In plain words

We installed the real DWSIM process simulator (version 9.0.5) on the build computer and drove it
from a script. DWSIM built a three-phase separator at SepTwin's conditions (10 barg, 40 C) and a
stock tank (1 atm, 15 C) and worked out how the well fluid splits into gas, oil and water. We then
compared that with the fixed numbers SepTwin uses.

- **The interface movement in a what-if run agrees.** With DWSIM's fluid properties in the plant,
  the true peak interface in each what-if option is within **0.014 m** of SepTwin's own what-if
  answer. The proposal target was 0.10 m. **T4 is met, with the limits listed below.**
- **Two of SepTwin's fixed numbers are off, and that matters for a pilot.**
  - Oil in the vessel is lighter than SepTwin assumes: 828 kg/m3 against 850 kg/m3. The 850 is
    the stock-tank value.
  - Only about 40 of the 50 standard m3 of gas per m3 of oil comes off in the separator. The rest
    comes off in the stock tank. SepTwin assumes all 50 comes off in the separator.
- If the twin keeps the assumed 850 kg/m3 while the real oil is 828 kg/m3, the interface estimate
  reads about 8 to 10 cm low and the carry-over warning comes about 2.5 minutes later (17.7 minutes
  of warning instead of 20.2). Once the oil density, water density and gas ratio are calibrated
  from a well test, the twin is back to 20.2 minutes. So the pilot plan must include measuring oil
  density at vessel conditions.

## What was and was not cross-checked

| Item | Cross-checked? | How |
| --- | --- | --- |
| Gas, oil and water split at 10 barg, 40 C | Yes, DWSIM | Peng-Robinson, three-phase flash with the immiscible-water option, solved as a DWSIM flowsheet (V-101) |
| Stock-tank flash, gas-oil ratio, shrinkage | Yes, DWSIM | Second vessel V-102 at 1 atm, 15 C in the same flowsheet |
| Oil and gas densities, gas Z factor | Yes, DWSIM | DWSIM phase properties (COSTALD liquid density) |
| Produced-water density with salt | Partly | DWSIM's Peng-Robinson water is fresh water (992.6 kg/m3, which matches TEOS-10 to 0.1 kg/m3). The salt effect comes from the TEOS-10 seawater equation of state (`gsw`), not from DWSIM. |
| Water dissolved in oil, oil dissolved in water | No | DWSIM's full VLLE flashes (Gibbs minimisation with IPOPT, Nested Loops 3-phase) did not converge to three phases on this feed. They returned one water phase plus one hydrocarbon phase. The immiscible-water option sets water in oil to zero by construction. |
| What-if peak interface (T4) | Yes, hybrid | SepTwin's own vessel dynamics, re-run with DWSIM's densities and separator gas ratio in the plant. Compared against SepTwin's what-if with its design values. |
| Dynamic level response in DWSIM's own dynamic mode | **No** | Deliberately left out (owner's decision, 1 Dec): DWSIM dynamic mode (vessel holdup, PID loops, valve hydraulics). The static cross-check is enough for T4 and the pitch. The only dynamic model is SepTwin's. |
| Carry-over and carry-under correlations, emulsion, foam | No | These are mechanical (settling) effects. A thermodynamic simulator does not predict them. |
| Oil viscosity | Not comparable | The surrogate oil is 1.5 mPa s, while SepTwin assumes 5 mPa s for settling. Real crude viscosity needs a lab or field value. A thinner oil settles faster, so SepTwin's assumption is the cautious side. |

## Setup

- DWSIM 9.0.5 Linux package (`dwsim_9.0.5-amd64.deb`), .NET 8 runtime, automation API
  `DWSIM.Automation.Automation3` called from Python through pythonnet (CoreCLR). Gibbs flashes need
  IPOPT (`coinor-libipopt3`).
- Property package: Peng-Robinson (PR) with DWSIM's default binary interaction parameters. Liquid
  density method: COSTALD.
- Surrogate fluid, mole fractions of the feed: water 0.82884; methane 0.03640; ethane 0.00704;
  propane 0.00528; n-butane 0.00411; n-pentane 0.00294; n-hexane 0.00294; n-decane 0.01847;
  n-hexadecane 0.01847; n-eicosane 0.00924; toluene 0.02320; 1-methylnaphthalene 0.04308.
- The amounts of light ends, aromatics and water were fitted by least squares (residuals below
  1e-10) to three targets: stock-tank oil density 850 kg/m3 at 15 C, total gas-oil ratio 50 Sm3
  per stock-tank m3, and 40% water cut by volume in the vessel. The feed was then scaled to
  SepTwin's 100 m3/h of liquid in the vessel (738.6 mol/s).
- Saved flowsheet: `addons/dwsim/septwin_v101.dwxmz` (FEED, V-101, GAS, OIL, WATER, V-102,
  STO-GAS, STO-OIL, STO-WATER, Q-102). It reloads and re-solves through the automation API with 0
  errors. When you open it in the DWSIM desktop app, check that the property package still has
  "immiscible water" switched on.

## A. Equilibrium split and phase densities (vessel at 10 barg, 40 C, 100 m3/h liquid, 40% water cut)

| Quantity | SepTwin design | DWSIM | Difference | Tolerance used | Verdict |
| --- | --- | --- | --- | --- | --- |
| Oil density in the vessel, kg/m3 | 850 | 828.2 | -21.8 (-2.6%) | 2% | Outside: SepTwin's 850 is a stock-tank value |
| Stock-tank oil density, kg/m3 | (not modelled) | 850.0 (fit target) | | | |
| Water density, kg/m3 | plant 1020, twin 1010 | 992.6 fresh; 1018.3 at 35 g/kg salt (TEOS-10); 1029.3 at 50 g/kg | plant within 1.7 of 35 g/kg brine | 10 | Consistent with a seawater-strength produced water |
| Gas released in the separator, Sm3 per m3 vessel oil | 50 | 39.7 | -10.3 (-21%) | 10% | Outside: 50 is the total including the stock tank (DWSIM total 50.0 per stock-tank m3) |
| Gas rate at the normal point, Sm3/h | 3000 | 2382 | -21% | 10% | Outside (same cause) |
| Gas compressibility Z | 1 (ideal gas) | 0.972 | -2.8% | 5% | Within |
| Gas density, kg/m3 | 8.17 (ideal gas, DWSIM molar mass 19.3) | 8.41 | -2.8% | 5% | Within |
| Oil shrinkage, stock-tank m3 per vessel m3 | 1 (no shrinkage) | 0.963 | -3.7% | 5% | Within |
| Water cut in the vessel | 0.40 | 0.40 (fit target) | 0 | | |
| Hydrocarbon dissolved in water | not modelled (0.05% oil-in-water base is mechanical) | 0.041 mol% | | | Negligible for the level balance |

Liquid density method check (same feed): Rackett gave vessel oil 855 kg/m3, denser than its own
stock-tank oil (824 kg/m3, shrinkage 1.026). That is physically wrong for a live oil, so it was
rejected. Full Peng-Robinson EOS gave water at 840 kg/m3, which is also wrong. COSTALD gave
physically consistent values, so it was used.

## B. What the density differences do to the DP interface estimate (static, normal operating point)

The twin turns the DP reading into an interface height using what it believes: oil 850 kg/m3,
water 1010 kg/m3. At total level 1.40 m and true interface 0.60 m:

| Real densities | Twin's interface | Error |
| --- | --- | --- |
| SepTwin's built-in robustness test (oil 850, water 1020) | 0.638 m | +0.038 m |
| DWSIM oil 828, water 1018.3 (35 g/kg brine) | 0.522 m | -0.078 m |
| DWSIM oil 828, fresh water 992.6 | 0.426 m | -0.175 m |

The DP method is about 4 to 5 mm of interface error per kg/m3 of oil density error at this level.
That is why calibrating oil density is a pilot step, not an option.

## C. Target T4: what-if peak interface

Run: surge scenario, seed 2, forked at 01:40:00 plant time (just after ADV-102 raises). Horizon
3 h, step 5 s. The options are the demo's: do nothing, choke the inflow by 20%, and lower the
interface setpoint to 0.45 m. The "DWSIM plant" uses oil 828.2 kg/m3, water 1018.3 kg/m3 and gas
39.7 Sm3/m3 in SepTwin's plant model.

T4 compares SepTwin's what-if (design values) with the true peak interface of the plant that uses
DWSIM's properties.

| What-if option | SepTwin what-if peak (design values) | True peak, DWSIM-property plant | Difference | T4 (0.10 m) |
| --- | --- | --- | --- | --- |
| Do nothing | 1.074 m | 1.073 m | 0.001 m | Met |
| Choke inflow 20% | 0.828 m | 0.814 m | 0.014 m | Met |
| Lower interface setpoint to 0.45 m | 1.074 m | 1.073 m | 0.001 m | Met |

Worst difference: **0.014 m. T4 met.** The vessel's liquid volumes are set by the flows, so the
property changes move the true interface very little. The real effect is on what the twin
*sees*:

| Case (twin believes ...) | ADV-102 raised | True water in oil passes 2% | Warning | Twin interface at fork (true 0.815 m) | Twin peak, choke option (true 0.814 m) |
| --- | --- | --- | --- | --- | --- |
| 0. Design plant, design twin | 01:34:55 | 01:55:10 | 20.2 min | 0.825 m | 0.828 m |
| 1. DWSIM plant, design twin (uncalibrated) | 01:37:29 | 01:55:11 | 17.7 min | 0.712 m | 0.716 m (-0.099 m) |
| 2. DWSIM plant, twin calibrated for gas ratio and water only | 01:38:59 | 01:55:11 | 16.2 min | 0.690 m | 0.693 m (-0.122 m) |
| 3. DWSIM plant, twin calibrated for oil, water and gas ratio | 01:34:58 | 01:55:11 | 20.2 min | 0.793 m | 0.796 m (-0.018 m) |

In every case the do-nothing peak the twin predicts is within 0.003 m of the truth, because the
interface ends up near the same carry-over balance point. Case 2 is worse than case 1 because, in
case 1, the low water density partly cancels the high oil density. Calibrating only one of them
removes that cancelling. No case raised a low-confidence advisory before the fork.

## Honest limits

1. The fluid is a surrogate fitted to the design basis, not a real crude assay. The next step is
   to repeat this with a real assay in DWSIM's petroleum characterisation, once a station shares
   one.
2. DWSIM's own dynamic mode was not used. T4 here means "SepTwin's dynamics, driven by DWSIM's
   thermodynamics". A full DWSIM dynamic cross-check (vessel holdup, PID loops, valves) was
   deliberately left out; the static cross-check is enough for the pitch.
3. Water dissolved in oil was not cross-checked, because DWSIM's full three-phase flashes did not
   converge on this feed.
4. Salt is not in DWSIM's Peng-Robinson water. Brine density comes from TEOS-10 seawater, which
   stands in for produced water of seawater-like salinity.

## Reproduce

```
# DWSIM side (needs DWSIM 9, .NET 8, pythonnet, scipy, gsw; about 10 s)
DWSIM_DIR=<dwsim folder> DOTNET_ROOT=<dotnet folder> python addons/dwsim/run_dwsim.py
# SepTwin side (repo venv; about 1 minute)
python addons/dwsim/compare.py
```

Outputs: `results/dwsim_flash.json` (DWSIM numbers, all streams) and
`results/dwsim_crosscheck.json` (comparisons, all cases).


Calibration follow-up (1 Dec 2026, 22:45 WAT): a calibration profile built from these numbers, and its before/after on 108 runs, is in `results/calibration_eval.md`.
