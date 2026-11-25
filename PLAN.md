# SepTwin functional simulation: design plan

**Team:** Goodness Oni and David Gilbert (SepTwin), Top 20 finalists, ISA Nigeria Next-Gen Automation Challenge.  
**Event:** Live demonstration at the ISA Conference (Beyond Control), 3 December 2026.  
**Status:** Design plan only. The functional simulation is not yet built. A first illustrative Python run was reported in the 10 November 2026 proposal. That source is not on this machine, so the demo is planned as a rebuild from the published design basis. This plan is for Goodness and David to approve before any build starts.

## Live demo (3 to 5 minutes)

The story matches the proposal and the video: at an older onshore flow station, the dangerous conditions are the ones the installed instruments never show. The twin is advisory only and never writes to the plant or the safety system. Plant time is sped up so a multi-hour upset fits the slot. A recorded walkthrough is planned as a laptop fallback.

1. **The plant as operators see it (about 45 s).** Separator V-101 with only pressure, temperature, total liquid level, and gas, oil and water flows. The faceplate looks steady. There is no transmitted oil-water interface, no online water-cut analyser, and no oil-in-water meter.
2. **A hidden hazard (about 45 s).** Inject a fault the instruments miss, such as a stuck water dump valve, or a water-cut rise with foaming and carry-over. The oil valve can still hold total level, so the board still looks acceptable, while the true interface climbs toward the oil outlet.
3. **How the twin sees it (about 60 s).** The physics model and soft sensors estimate interface level, water carry-over, and gas blow-by risk. Residuals between model and measurements, plus a simple machine-learning check, raise one advisory alarm in time, with an uncertainty band.
4. **The operator stays in charge (about 60 to 90 s).** The reason panel shows what drifted, which residual grew, estimated time to the off-spec limit, and suggested first actions. The operator can acknowledge, hold, or dismiss the advisory. A short what-if then compares choke-back against a lower interface setpoint (peak interface and minutes of off-spec oil). If time allows, a data outage is shown in which the twin marks estimates as low confidence instead of raising a confident false alarm.

## Screens

Displays follow the ISA-101 hierarchy in the proposal. Colour is reserved for abnormal states. Estimates are visually distinct from measurements.

- **Station overview (Level 1):** separator tile, basic instruments, overall status, short alarm banner.
- **Separator display (Level 2), the main demo screen:** side-on vessel with gas, oil and water layers, estimated interface line, measured totals, flows, pressure, valve positions, and the optional differential-pressure reading.
- **Trends (Level 3):** measured totals against estimated interface, water in oil, and blow-by risk, with uncertainty bands, so the lead time is visible.
- **Why it flagged:** cause, consequence, operator action, priority, residual plot, and time to limit, with Acknowledge, Hold, and Dismiss. No automatic write to the plant.
- **What-if:** change inflow, water cut, or a setpoint, then compare peak interface, minutes above 2% water in oil, and dump-valve saturation.
- **Diagnostics (Level 4):** model health, data age, tag quality, and confidence, used for stale-data and trust-drift cases.

## Process model and detection

A physics-based horizontal three-phase separator, using Appendix A of the proposal unless later revised: 2.4 m diameter by 7.5 m effective length; oil 850 kg/m3; water 1020 kg/m3; total level setpoint 1.4 m; interface setpoint 0.6 m; water dump capacity 80 m3/h; 1-second step. Planned contents: liquid and water volume balances; circular-segment geometry for levels; an ideal-gas pressure balance; local controllers on total level, water dump, and pressure (the dump valve can saturate); gravity settling and residence time; and a carry-over correlation (water in the oil outlet rises sharply as the interface approaches about 1.05 m). Water in oil above 2% is an assumed off-spec limit for testing only.

The plant simulator is planned to stay separate from the twin, so the twin sees only noisy instruments, not the hidden truth. Injected faults: sensor drift or bias, a stuck or sluggish dump valve, foaming and liquid or water carry-over, and slugging or inflow surges. Sensor noise as in Appendix A (level 0.01 m, DP 30 Pa, flows 2%). The default live story is planned in configuration B (existing instruments plus one optional DP transmitter), because the proposal already showed that configuration A cannot track the interface when water cut changes. Configuration A remains available and will raise only advisories visible without a DP (surge and dump-valve saturation).

Detection is planned in two layers. An extended Kalman filter runs the physics model each second and corrects it with measured total level, flows, and, if selected, DP. It estimates interface level, inlet flow, and inlet water cut, with an uncertainty band. Residuals between predicted and measured totals are the first detection layer and the model health check: if they drift beyond limits, estimates are marked low confidence. A small scikit-learn regressor, trained only on simulated data, maps estimated states to carry-over and carry-under indices, and is used only where it beats the physics correlation in validation. Alarms follow a short ISA-18.2 style set, advisory and separate from any plant trip: estimated interface high, predicted carry-over, dump valve saturated, gas blow-by risk, and model low confidence. Each has a cause, consequence, operator action, on-delay, and deadband.

## Tech stack (offline on a laptop)

The proposal listed Python, NumPy, SciPy, scikit-learn, and, for a later pilot, InfluxDB, Grafana, and read-only OPC UA. For the 3 December laptop demo, a lighter local stack is planned so the show does not depend on Docker services or a network: a Python 3 backend for the plant, EKF, ML layer, alarms, and what-if runs; a simple local web UI (FastAPI plus one HTML, CSS and JavaScript page, updates on local host only); and CSV or SQLite logs so metrics can be regenerated. One command to start, no internet, free tools only. DWSIM, Grafana, InfluxDB, and a soft-PLC OPC UA test remain optional later work. Source code is planned to be shareable with the judges.

## Build schedule to 3 December 2026

Today is 23 November 2026 (Africa/Lagos). Each step has a test that must pass before the next begins.

| When | Planned task | Test that it is done |
| --- | --- | --- |
| 23 to 24 Nov | Rebuild the physics plant and controllers from Appendix A. | Mass balance closes; geometry matches hand calculations; a quiet run holds setpoints. |
| 25 Nov | Instrument layer and injected faults (drift, stuck valve, foaming or carry-over, slugging). | Each fault changes the true plant in a known way; instruments stay noisy and incomplete. |
| 26 Nov | EKF and residual detection; first ML regressor trained on simulated data. | Configuration B tracks a known surge; residuals move when a sensor is drifted. |
| 27 Nov | Advisory alarm logic and the reason panel, including low confidence. | On a surge, the carry-over advisory fires before the 2% limit; quiet running does not chatter. |
| 28 to 29 Nov | Web screens: overview, separator, trends, what-if, diagnostics. | A judge can follow the live story on one laptop without a console. |
| 30 Nov | Evaluation harness and logged metrics. Conference registration also closes this day. | A script prints detection rate, time to detect, and false-alarm counts. |
| 1 Dec | Trust-drift case (false alarms, then a real upset) and stale-data or outage case. | The twin reduces confidence or withholds a firm alarm when data are stale; both cases are logged. |
| 2 Dec | Rehearse the 3 to 5 minute story, freeze the scenario list, prepare the recorded fallback. | Two clean timed run-throughs on the demo laptop. |
| 3 Dec | Live demonstration. | The approved story runs end to end, offline. |

## Evaluation numbers (showcase and an IS 2027 paper)

All figures will be labelled simulated. No field data or company partnership is claimed. Planned metrics, aligned with proposal targets T1 to T3 and T5:

- Detection rate, and time to detect (lead time before water in oil exceeds 2%), on a declared set of hidden-hazard scenarios, compared with instruments-only or grab-sample detection.
- False-alarm rate in long quiet runs with noise (proposal target: at most one advisory per simulated 24 hours).
- Interface estimation error in configuration B (proposal target: RMS at most 0.08 m, maximum at most 0.15 m, across scenarios, not only the one already reported).
- Operator-trust drift after false alarms: after a burst of false advisories, log whether the next true upset is still explained clearly, whether confidence is shown honestly, and whether the operator can dismiss or override.
- Stale data during an outage: freeze or delay measurements, and show that the twin flags low confidence and does not treat old data as a live plant.

These logs are planned to be frozen after 3 December so a later paper can use the same scenarios without rebuilding the demo.
