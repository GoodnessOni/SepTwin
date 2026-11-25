# SepTwin live demo rehearsal

**Event:** ISA Conference (Beyond Control), 3 December 2026.  
**Slot:** 3 to 5 minutes, offline, on one laptop.  
**Story:** at an older onshore flow station, the dangerous conditions are the ones the installed instruments never show. The twin is advisory only and never writes to the plant or the safety system. All values on the screens are simulated.

The recorded fallback is `demo/septwin-fallback.mp4`. Play that file if the live session cannot be started.

Default run: configuration B, ML layer on, scenario **Inflow surge**, seed **2**. Start the screens with `scripts/run_demo.sh` and open http://127.0.0.1:8000. Confirm the machine is offline or that the page does not need a network.

## Before the slot (not part of the 3 to 5 minutes)

1. Start `scripts/run_demo.sh`. Open the page. Check Overview, Separator, Trends, Why it flagged, What-if and Diagnostics all load.
2. In the scenario list choose **Inflow surge**. Leave the seed at 2. Click Reset if you changed anything.
3. Advance plant time to 01:20:00 and leave the board paused. From another terminal, with the demo already running:

```
curl -s -X POST http://127.0.0.1:8000/api/session/step \
  -H 'content-type: application/json' \
  -d '{"seconds": 4800}' >/dev/null
```

Plant time in the header should read 01:20:00. Speed should already be 60x. You are on Overview. Do not press Start until the slot begins.

On seed 2 of this scenario (simulated): the inflow surge begins at 01:30:00, the water dump reaches capacity at about 01:34, advisory ADV-102 raises at about 01:39, and true water in oil crosses the 2% testing limit at about 01:55 (about 16 minutes of lead).

If the advance step fails, press Start at 60x from 00:00:00, wait until 01:20 (80 seconds of wall time), then Pause. Do this before the judges sit down, not during the slot.

## Timed run (about 4 minutes)

Times below are wall-clock from the moment you start speaking. Keep a phone timer visible to the presenter, not to the audience.

### 0:00 to 0:45. The plant as operators see it

Stay on **Overview**, then click **Separator**. The board is still paused at 01:20:00.

Say: "This is separator V-101 at an older onshore flow station. What the operator actually has is pressure, temperature, total liquid level, and the gas, oil and water outlet flows. There is no transmitted oil-water interface, no online water-cut analyser, and no oil-in-water meter. At this moment the faceplate looks steady. Total level is holding its 1.4 m setpoint."

On Separator, point at LT-101 and the measured flows, then at the estimated interface line and the EST tags. Say: "The dashed line is the twin's estimate of the oil-water interface. The station does not transmit that number. The twin is advisory only. It never writes to the plant or the safety system."

### 0:45 to 1:30. A hidden hazard

Stay on **Separator**. Press **Start** (60x). Let it run through 01:30 and into the surge, until the water dump is clearly at capacity and the estimated interface is climbing (about 01:36). Then press **Pause**.

Say, as it runs: "At 01:30 the inlet rate and the water cut both rise. The oil valve still holds total level, so the board still looks acceptable. The water dump is already at its 80 cubic metres per hour capacity, and the true interface is climbing toward the oil outlet. That is the condition the installed instruments do not show."

If ADV-105 or ADV-103 appear in the banner, you can name them in passing. Do not go to Why it flagged yet.

### 1:30 to 2:30. How the twin sees it

Press **Start** again and let it run until **ADV-102 Water carry-over predicted** appears in the banner (about 01:39 on seed 2). Press **Pause**. Click **Why it flagged**, then click **Trends**.

On Why it flagged, point at the cause, the time to the 2% limit, and the uncertainty on the interface. Say: "The physics model and the soft sensors estimate the interface, water carry-over, and time to the off-spec limit. Residuals between the model and the measurements are still healthy, so confidence stays normal. ADV-102 is a high-priority advisory. On this run it raises about 16 minutes before water in oil crosses 2%. That 2% figure is an assumed testing limit, not a field specification."

On Trends, point at measured total level staying up, estimated interface rising with its band, and water in oil still below 2% when the advisory appeared.

### 2:30 to 4:00. The operator stays in charge

Back on **Why it flagged**, press **Acknowledge**. The banner should change from UNACK to ACKED. Say: "Acknowledge, Hold and Dismiss change only the twin's advisory state. The plant setpoints and valves do not move."

Click **What-if**. Press **Run simulated comparison**. Wait a few seconds for the three columns. Point at peak interface, minutes above 2% water in oil, and minutes with the dump valve at limit. Say: "This is a what-if on a copy of the plant. Doing nothing, choking the inlet by 20%, or lowering the local interface setpoint to 0.45 m. The live station is not written. The operator stays in charge of any action."

If wall time is already at 4 minutes, stop here and thank the audience.

### 4:00 to 4:45. Stale data, only if time remains

In the scenario list choose **Comms freeze**, click **Reset**, then advance 3620 seconds:

```
curl -s -X POST http://127.0.0.1:8000/api/session/step \
  -H 'content-type: application/json' \
  -d '{"seconds": 3620}' >/dev/null
```

Click **Diagnostics**. Say: "If the data link freezes, the twin does not treat old values as a live plant. Tags are marked stale, confidence goes to low, the ML layer falls back to the physics correlation, and model-based advisories are withheld. ADV-106 tells the operator to rely on local readings and grab samples until the data return."

Do not spend time on the trust-drift or DP-drift scenarios in the live slot. They are in the scenario list if a judge asks afterwards.

## If something goes wrong

- Wrong scenario or a messy board: click Reset, run the 4800 second step again, or switch to the recorded fallback.
- An advisory does not raise by 01:42: Pause, check you are on seed 2 and Inflow surge. If not, play `demo/septwin-fallback.mp4`.
- The what-if request is slow: leave it; it is computing three forked runs. If it fails, skip it and finish on Why it flagged.
- The laptop dies or the browser freezes: play `demo/septwin-fallback.mp4`. That recording is the same seed-2 inflow surge on these screens, including Acknowledge, the what-if, and the short comms-freeze close.

## Two clean timed run-throughs

Before 3 December, run this script twice on the demo laptop, with a timer, speaking out loud, offline. Aim to finish the required story (plant, hidden hazard, how the twin sees it, operator in charge) inside 5 minutes without rushing the Acknowledge and what-if beat. Note the actual wall times in the margin after each rehearsal.
