# SepTwin 5-minute live demo script

> **Update, 2 December 2026 (evening):** the rehearsal version of this demo is now told as one story (Emeka's night continued), with a GOODNESS SAYS and a DAVID CLICKS column, plus a "What runs where and in what order" section. Use `docs/SEPTWIN_PITCH_AND_DEMO.docx` / `.pdf` at rehearsal. Timings, plant times and Q&A below are unchanged.


This is the spoken and click-by-click script for the 5-minute simulation demo at the ISA final on Thursday 3 December 2026. It is written for Goodness presenting solo, immediately after the approved 3-minute Emeka story, which ends "Let me show you."

Use this file, not `demo/REHEARSAL.md`, for timing. The rehearsal times were measured on the 24 November 2026 build and are no longer correct. The plant-time figures below were re-run on current `main` (commit `0a666a6`) on 2 December 2026, West Africa Time, using the live demo session: configuration B, machine learning on, scenario **Inflow surge**, seed **2**.

## How the slot fits together

| Part | Length | What |
| --- | --- | --- |
| Talk | 3 min | The approved Emeka story, ending "Let me show you." |
| This demo | 5 min | One path on the laptop at http://127.0.0.1:8000 |
| Questions | 2 min | Short answers in the Q&A list at the end of this file |

The 2:20 AM line in the talk is a good example: Emeka is the night-shift operator at the board, not someone woken at home. Flow stations are staffed around the clock by shift operators. The board's station clock, though, is not 2 AM. Do not try to map "2:20 AM" onto the header. Bridge with one line: this is the same kind of night, on our test station clock. Remote or phone viewing is not built; if a judge asks, use Q&A 9.

One path only. Open Diagnostics only for the short 10-to-15-second look after the security block. Do not open Comms freeze, Grafana, or the OPC Unified Architecture additions during the required 5 minutes (see "What not to show live"). Grafana is optional, and only if it is already ready.

## Verified plant times on this run

| Event | Plant time | Notes |
| --- | --- | --- |
| Pre-show pause | 01:20:00 | No advisories. LT-101 about 1.41 m (setpoint 1.40 m). Estimated interface about 0.62 m. Estimated water in oil about 0.12%. Pressure near its 1101 kPa setpoint. |
| Inflow surge begins | 01:30:00 | Inlet goes from 100 to 150 cubic metres per hour and water cut from 0.40 to 0.60, as declared in the scenario. |
| Water dump reaches 95% of its 80 cubic metres per hour capacity | 01:33:45 | |
| **ADV-102** "Water carry-over predicted" first appears (UNACK, high) | **01:34:55** | Banner and Why it flagged: interface 0.75 m (plus or minus 0.11), rising 1.0 cm/min; water in oil 0.2%; 2% limit in about 21 min; likely cause: water dump valve at full capacity. On-screen estimated water in oil is 0.17%. |
| ADV-103 appears | 01:35:58 | Only if you pause late. Name it in passing; stay on ADV-102. |
| ADV-105 appears | 01:37:26 | Only if you pause late. |
| ADV-101 appears | 01:42:47 | Do not wait for this. |
| True water in oil crosses the 2% test limit | 01:55:10 | You will have paused long before this. Lead from ADV-102: **20.2 minutes** on this run. |

The 23-minute figure in the talk is the median across the 12 hidden-hazard test cases (surge and stuck dump valve, 6 seeds each), which warned in 12 of 12. This live run is 20.2 minutes, not 23. Say both honestly: "on this run, about 20 minutes; across every test case, the median was 23 minutes, and it warned in 12 out of 12."

Older rehearsal figure to drop: ADV-102 at about 01:39, and "about 16 minutes of lead." Those are from 24 November and are wrong on today's code.

At 60 times speed, the wait from a 01:20:00 start to ADV-102 is about 15 seconds of wall time. The gap between the dump reaching capacity and ADV-102 is only about 70 seconds of plant time, which is just over one second on the wall. You cannot reliably pause between those two events. Pause on the quiet board, start, narrate the surge, and pause again as soon as ADV-102 appears.

## Before the slot (not part of the 5 minutes)

On the presentation laptop, offline, from the repo folder:

Windows (PowerShell):

```
$env:SEPTWIN_SESSION_FALLBACK=1
$env:SEPTWIN_GRAFANA_AUTO=1
.venv\Scripts\python -m uvicorn septwin.demo.app:app --host 127.0.0.1 --port 8000
```

Or, on a machine with bash: `scripts/run_demo.sh`.

1. Open http://127.0.0.1:8000. Confirm Overview, Separator, Trends, Why it flagged, What-if and Diagnostics all load.
2. Scenario list should already read **Inflow surge**. Leave the seed at 2 (the default). Leave speed at **60x**. Click Reset if you changed anything. Plant time should be 00:00:01.
3. Advance to 01:20:00. After a fresh start or Reset the board is at 00:00:01, so step 4799 seconds (4800 seconds lands on 01:20:01, which is still fine):

```
curl.exe -s -X POST http://127.0.0.1:8000/api/session/step -H "content-type: application/json" -d "{\"seconds\": 4799}"
```

On bash, the same POST with `curl`. Plant time in the header should read 01:20:00. Speed 60x. You are on Overview. The banner should say "No active advisories." Status pill QUIET. Do not press Start until you say "Let me show you."

4. Have `demo/septwin-fallback.mp4` ready to play. That recording is the same scenario and seed, but it was filmed on the 24 November build, so ADV-102 appears later (about 01:39) and the spoken 16-minute lead is out of date. Use it only if the live board cannot be started. Prefer Reset and the 4799-second step if you still have a working browser.
5. **Start Grafana before the time jump, if you want the optional 15-second look later.** On the SepTwin page, click **Grafana view**. If the stack is already healthy it opens a new tab. If not, the page says "Starting Grafana..." and does not freeze the board. When it says "Grafana dashboard is ready", click **Open**, glance at it, then return to the SepTwin tab and do the 4799-second step so the live charts have data. If it does not come up within about 90 seconds, the board shows a **saved Grafana view (not live)** from `results/grafana_dashboard.png`. Do not wait on this during the 5-minute slot. You can also start the stack yourself first: `powershell -ExecutionPolicy Bypass -File addons\windows\start-grafana-stack.ps1` (Windows) or `addons/grafana/start_stack.sh` with `GRAFANA_HOME` and `INFLUXD` set (bash). The Windows start script has not been tested on the build box used for this file.

6. Optional OPC Unified Architecture on port 8001 stays off unless you have already rehearsed it to a clean finish on this laptop. It is not on the default path.

Do two timed run-throughs out loud, with a phone timer visible to you, not to the judges, before 3 December.

## Timed run (5:00, with a little slack)

Times are wall-clock from the moment you begin the demo, just after "Let me show you." Keep the plant-time header in the corner of your eye.

### 0:00 to 0:45. Emeka's board, still quiet

**Do:** Stay on **Overview** for a few seconds, then click **Separator**. The board stays paused at 01:20:00. Point at the measured tags on the left (PT-101, TT-101, LT-101, the three flows), then at the dashed estimated interface on the vessel and the EST tags on the right.

**Say:** "This is separator V-101, on an older onshore flow station like Emeka's. What he actually has on his screen is pressure, temperature, total liquid level, and the gas, oil and water outlet flows. There is no transmitted oil-water line, and no online water-cut analyser. At 01:20, the faceplate looks steady. Pressure is near its setpoint. Total level is holding about 1.4 metres. Every number he trusts looks fine. The dashed line is SepTwin's estimate of the oil-water interface, about 0.62 metres, with a confidence band. The station does not transmit that number. SepTwin is advisory only. It never writes to the plant or the safety system."

**If this breaks:** Wrong scenario, seed, or time: click Reset, run the 4799-second step again, and restart this block. If the page will not load, play `demo/septwin-fallback.mp4` and narrate over it.

### 0:45 to 1:15. The hidden rise

**Do:** Press **Start** (60x is already selected). Watch the plant-time header. From 01:30, FT-101W climbs toward 80 cubic metres per hour and the estimated interface, the dashed line, starts to rise. Total level should still look close to 1.4 metres. Pause the instant the banner shows **ADV-102 Water carry-over predicted** (plant time 01:34:55). Clock state will read "Running at 60x" until you press **Pause**.

**Say, as it runs:** "Now watch Emeka's night. At 01:30 the inlet rate and the water cut both rise. The oil valve still holds total level, so the board he is used to still looks almost acceptable. But more water is arriving than the dump can take. The water line goes to its 80 cubic metres per hour capacity, and the oil-water line climbs toward the oil outlet. That is the condition his installed instruments do not show."

When the banner changes: "And there it is." Then **Pause**.

**If this breaks:** If you overshoot and ADV-103 or ADV-105 also appear, pause anyway. Name them in passing ("the dump valve is at limit, and the inflow surge is flagged") and stay with ADV-102. If ADV-102 has not appeared by 01:42, pause, check Inflow surge and seed 2, and if that is wrong play the fallback video. If you hit Reset by mistake, you will have to step 4799 seconds again; if there is no time, go to the fallback video.

### 1:15 to 2:05. The advisory, and the ISA-18.2 alarm management standard

**Do:** With the board paused, point at the banner: state **UNACK**, priority **HIGH**, id **ADV-102**, message starting "Water carry-over predicted." Then click **Why it flagged**. Point at the header line (ADV-102, PRIORITY HIGH, STATE UNACK, Raised 01:34:55), the title, "Time to 2% water-in-oil limit" (about **21 min**), "Max. time to respond" (**15 min**), then the blocks **Why it flagged (plain language)**, **Consequence**, and **Suggested first actions**.

The cause text on this run is: "Interface 0.75 m (+/- 0.11) rising 1.0 cm/min; water in oil 0.2%, 2% limit in about 21 min. Likely cause: water dump valve at full capacity."

**Say:** "ADV-102, water carry-over predicted. High priority, still unacknowledged. The cause is on the screen in plain language: the oil-water line is at 0.75 metres and rising, water in the oil is still only two-tenths of a percent, and the 2 percent test limit is about 21 minutes away. The likely cause is the one we just watched: the water dump valve is at full capacity.

These advisories are built in the style of the ISA-18.2 alarm management standard. There are ten of them, ADV-101 to ADV-110. Each one has a written record: the cause, the consequence, the action we want Emeka to take, a priority of high, medium or low, and a maximum time to respond. High comes first on the banner. A high advisory needs a response within minutes; this one gives him 15 minutes. Medium and low are slower, and the low ones are mostly requests for a check, not a process alarm. Each one also has an on-delay and a deadband, so a blip does not ring the board. The model-based ones, including this one, are withheld if the twin itself loses confidence. And none of them writes to the plant.

On this run, the warning comes about 20 minutes before water in the oil actually crosses 2 percent. Across every hidden-hazard test case, it warned in 12 out of 12, with a median of 23 minutes."

**If this breaks:** If Why it flagged is blank or shows the wrong advisory, click the ADV-102 row on Overview, or pause and try the tab again. If the live page is frozen, play the fallback video from the advisory beat.

### 2:05 to 2:45. What is AI-powered, on the water-in-oil number

**Do:** On **Separator**, point at the EST row **Water in oil** (about 0.17 percent, well under the 2 percent line). You can also point at the same EST tile on Overview, labelled "Water in oil outlet." Then click **Trends**. Point at measured total level still near 1.4 metres, the estimated interface rising with its band, and water in oil still below the 2 percent line at the moment ADV-102 was marked.

**Say:** "This water-in-oil figure, marked EST, is not a lab sample. That is the AI-powered part of SepTwin, sitting on top of the physics. A physics model of the vessel runs alongside an extended Kalman filter, a math engine that keeps correcting itself as new readings arrive, to estimate the oil-water line nobody can see. Then a gradient-boosted machine learning model refines the water-in-oil estimate from those results. It was trained on 40 simulated separator runs, about 48,000 samples, and checked on 12 further runs. We only keep it when it beats the physics correlation on those held-out runs, and only while the twin's confidence is normal. If confidence drops, it falls back to the physics.

On the trends, you can see the point. Total level, the instrument Emeka already has, stays up. The estimated interface is the one that is climbing. Water in the oil is still below 2 percent when the advisory appears. That is the 20 minutes of warning."

Do not say "thousands of simulated runs." The true training set is 40 runs (47,960 samples) plus 12 validation runs (14,388 samples). See the facts list at the end of this file.

**If this breaks:** If Trends is slow to draw, stay on Separator and point at the EST water-in-oil and interface rows. Skip Trends rather than waiting.

### 2:45 to 3:00. Emeka stays in charge

**Do:** Click **Why it flagged** again. Press **Acknowledge**. The banner state should change from **UNACK** to **ACKED**. Do not press Hold for 30 min or Dismiss.

**Say:** "Acknowledge, Hold and Dismiss change only the twin's advisory state. The plant setpoints and the valves do not move. Emeka stays in charge of any action."

**If this breaks:** If Acknowledge stays disabled, you are not on an UNACK advisory; click ADV-102 on the Overview table and try again. If it will not change, say the line anyway and move to What-if. Those three buttons never write to the plant either way.

### 3:00 to 3:50. What if, on a copy of the plant

**Do:** Click **What-if**. Point at the warning at the top of the panel: this is a model comparison only and does not write to the plant. Press **Run simulated comparison**. The run takes about 20 seconds on the build computer; talk through the wait. When the table and bars appear, point at the three columns: **Do nothing (this simulated run)**, **Choke inflow by about 20%**, and **Lower local interface setpoint to 0.45 m**. Point at **Peak interface (estimated)**, **Minutes above 2% water in oil**, and **Peak water in oil (estimated)**.

Figures verified at a pause just after ADV-102 (plant time 01:34:57):

| | Do nothing | Choke inflow by about 20% | Lower setpoint to 0.45 m |
| --- | --- | --- | --- |
| Peak interface (estimated) | 1.079 m | 0.749 m | 1.079 m |
| Minutes above 2% water in oil | 67.8 | 0.0 | 67.8 |
| Further minutes with dump at limit | 94.3 | 34.1 | 97.8 |
| Peak water in oil (estimated) | 18.03% | 0.2% | 18.03% |

If you paused later than 01:34:55, the numbers will shift a little. The pattern should hold: choking the inlet helps; lowering the setpoint does not, because the dump valve is already at capacity.

**Say, while it computes:** "Then Emeka asks, what if I open the water valve more? SepTwin does not touch the plant to answer him. It copies the plant from this moment and runs the next three hours on that copy. The three columns are: do nothing, choke the inlet by about 20 percent, or lower the local interface setpoint to 0.45 metres, which is how you would ask the dump valve to open further."

**Say, when the table appears:** "Lowering the setpoint barely changes the outcome, because that valve is already at full capacity. Choking the inlet by about 20 percent keeps water in the oil below the 2 percent test limit, and keeps the peak interface down. Emeka would still make that move himself, in the field or on the control system. SepTwin only shows him the comparison first."

**If this breaks:** The comparison is the slow step (about 20 seconds). Keep talking; do not click the button twice. If it is still running at 3:50, leave it and go to the next block; you have already said it runs on a copy. If it fails or errors, skip it and finish on Why it flagged: "The live station is not written. The operator stays in charge."

### 3:50 to 4:35. Security decisions and technical complexity

**Do:** Stay on the What-if table if it is up, or on Why it flagged, until this block is spoken. Do not change scenario. Do not open Grafana, a phone, or a second port during this block. Hands off the board until Diagnostics.

**Say:** "Two decisions sit under what you just saw. The hard technical problem is an oil-water line nobody measures. A physics model of the vessel runs with an extended Kalman filter, a math engine that keeps correcting itself as the ordinary instruments arrive, to estimate that line. A gradient-boosted machine learning model then refines the water-in-oil figure. The advisories follow the ISA-18.2 alarm management standard: each one has a cause, a consequence, an action and a priority, and none of them acts on the plant.

The security decision is why it stays read-only. SepTwin connects over OPC Unified Architecture, the industry's standard data link, and it can only read. There is no write path: the reader has no write code, every tag is marked read-only, and the server refuses writes. On this laptop the link is local and anonymous, which is fine only because it never leaves the machine. A real site would use sign-and-encrypt, with a username and a password that we do not hard-code. Grafana, the viewing dashboard plants already use, also binds to this machine only. No login is needed to view it, and a viewer cannot edit. We have not built remote or phone viewing. But because SepTwin is read-only, viewing it remotely could never send a command to the plant. The operator on shift stays in charge."

Do not say a phone app or a remote login exists. Do not say we are certified to ISA/IEC 62443. The mapping in the runbook is a design direction only. Do not mention an administrator password for Grafana; the repo does not set one, and the intended path is anonymous viewing on localhost.

**If this breaks:** If you are already at 4:20, cut the Grafana sentences, do the short Diagnostics look, and go to the ask. If a judge starts a security question during this block, give the short answer and return to Diagnostics and the ask rather than opening another tab.

### 4:35 to 4:50. Diagnostics, SepTwin checking itself

**Do:** Click **Diagnostics**. Point at the panel **Instrument health and data freshness** (the tag table: Tag, Role, Value, Quality, Age, Status) and at **Model health**, especially the row **Twin confidence**. Point at the Twin configuration footnote: "Low confidence withholds model-based advisories (ADV-101, ADV-102, ADV-108, ADV-109) and raises ADV-106 instead." The advisory set on this page reads "ADV-101 to ADV-110, ISA-18.2 states." Stay about 10 to 15 seconds. Then click **Overview** or **Why it flagged** and leave the page. Do not change scenario.

**Say:** "This page shows SepTwin checking its own health: every input tag it reads, and which advisories it holds back when it is not confident. Low confidence withholds the model-based advisories and raises ADV-106 instead."

**If this breaks:** If you are already at 4:45, say the first sentence only and go to the ask. If the page is slow, stay on Why it flagged and say the same line without the click.

### 4:50 to 5:00. The cross-check and the ask

**Do:** Hands still off the board.

**Say:** "We also checked our fluid numbers against DWSIM, a professional process simulator, and the what-if peak interface agreed within 1.4 centimetres. What we need now is one real station. One separator's data, to take SepTwin from this test to the field. Because Emeka should not find out at 8 AM what this board can tell him 20 minutes before the oil goes off specification. I am happy to take your questions."

**If this breaks:** If you are already at 5:00, cut the DWSIM sentence and go straight to the ask and "I am happy to take your questions."

## Optional 15-second Grafana look (only if already ready)

This is not part of the required 5-minute path. Use it only if pre-show already got the note "Grafana dashboard is ready", and only if you have a little slack (for example after Diagnostics, or if you are ahead after the what-if table).

**Do:** Click **Grafana view**. A new browser tab should open the live dashboard titled "SepTwin V-101 (simulated)" at http://127.0.0.1:3000. Point at the estimated interface and the water-in-oil plot. Stay about 15 seconds. Then come back to the SepTwin tab and continue.

**Say:** "This is the same twin, shown in Grafana, a dashboard tool many plants already use. It is still read only. Because SepTwin never writes, a view like this could never send a command to the plant."

**If this breaks:** If the button says "Starting Grafana..." or a saved picture appears, close it and stay on the SepTwin board. Do not wait. The saved picture is a capture from the build computer, not a live view. Never pretend it is live.

## If you are running long or short

- Behind at 3:30: skip Trends if you have not opened it; do Acknowledge and What-if, then the security block if you can, the short Diagnostics look, then the ask.
- Behind at 4:00: skip waiting for What-if results if they have not appeared; give the short read-only and ISA-18.2 lines, the short Diagnostics look, then the ask.
- Behind at 4:30: one sentence on read-only OPC Unified Architecture, one sentence on Diagnostics if you can click it, then the ask. Do not start Grafana.
- Ahead at 4:20: you should still be in the security block or just arriving at Diagnostics. Do not skip Diagnostics. If Grafana was started in pre-show and the note already says "Grafana dashboard is ready", you may take the optional 15-second look after Diagnostics, then the ask. Do not start a second scenario. Do not click Grafana view for the first time here if it still has to start.

## What not to show live

- **Grafana view during the required 5-minute path.** There is a **Grafana view** button on the board. It is safe (it will not freeze SepTwin), but starting the stack can take up to about 90 seconds, so do not make it part of the required clicks. Use it only if pre-show already left the "Grafana dashboard is ready" note, as the optional 15-second look. If a judge asks in Q&A and Grafana is not up, you may click the button and talk while it starts, or show the clearly labelled saved picture. The OPC Unified Architecture demo on port 8001 stays off unless already rehearsed. The Windows Grafana start path has not been tested on the build box used for this file.
- **A long tour of Diagnostics.** A short 10-to-15-second look is now in the required path, just after the security block. Do not linger, and do not change scenario. If a judge wants more in the 2-minute questions, you may open **Diagnostics** again and point at **Instrument health and data freshness**, **Model health** (Twin confidence and residuals), the advisory set ADV-101 to ADV-110, and the footnote: low confidence withholds the model-based advisories (ADV-101, ADV-102, ADV-108, ADV-109) and raises ADV-106. Do not switch scenario unless they specifically ask about stale data (Comms freeze).
- **Comms freeze, DP drift, or any other dropdown scenario.** They are there if a judge asks afterwards. They are not this path.
- **The fallback video as the planned path.** It is a last resort, and its ADV-102 time and 16-minute lead are from 24 November.

## Q&A: likely questions

Keep each answer to about 20 to 30 seconds. If a question needs a screen, say so and offer to show it after the slot rather than resetting the board in the 2 minutes.

**1. What is AI-powered in SepTwin?**
The core is a physics model of the separator plus an extended Kalman filter that estimates the oil-water line from the instruments the station already has, and one optional differential pressure transmitter. On top of that, a gradient-boosted machine learning model refines the water-in-oil estimate. It was trained on 40 simulated separator runs, about 48,000 samples, checked on 12 further runs, and used only when it beat the physics correlation on those held-out runs, and only while confidence is normal. If confidence is low, it falls back to the physics. The machine learning layer is a refiner, not the whole twin.

**2. Why is it read-only? Can it change the plant?**
No. SepTwin is advisory. Acknowledge, Hold, Dismiss and What-if change only the twin, or a copy of the plant. There is no write path in the code. On the optional OPC Unified Architecture link, every tag is marked read-only, the reader has no write code, and the server refuses writes. A real site would use that same direction: SepTwin in an advisory zone, reading, never writing.

**3. How do you know it works if you have not put it on a real station?**
We know the logic works on a full plant model, including cases the twin is not told exactly: a density offset, a 5 percent gas-meter error, sensor drift, foam, a stuck dump valve. We cross-checked the fluid split against DWSIM 9, and the what-if peak interface agreed within 1.4 centimetres. We also drove the same model with real public field shapes: Petrobras 3W slug waveforms, and water-cut and gas-oil-ratio changes from Equinor's Volve field. Carry-over hazards on top of those real slug shapes were still warned in 72 of 72 runs, with no false process alerts. What we do not have, and what we are asking for, is one real separator's data from a station, including the oil-water line, so we can take this from a test to the field.

**4. What if the gas-oil ratio is wrong, or swings?**
That is a real sensitivity, and we measured it. The filter learns a slow correction for the gas-oil ratio, and a well-switch or gas-oil-ratio change holds the carry-under warnings. On our designed well-switch and gas-oil-ratio tests, there were no false carry-over or carry-under advisories in 30 runs. On public 3W-shaped inputs with an oscillating gas-oil ratio, a 3 percent swing gave no false alerts; 5 percent gave 2 false alerts in 2 of 18 runs; 10 percent and 15 percent gave many more. So a fast swing of 10 percent or more is a known weakness; the detector did not catch every case. That is exactly why a pilot needs one station's well-test data, to calibrate, not just more simulation.

**5. Why a 2 percent test limit when you opened with 0.5 percent at the terminals?**
The 0.5 percent figure is from the NEITI 2017 audit: sediment and water no more than 0.5 percent at the export terminals. The 2 percent line on this board is an assumed testing limit for the work, not a field specification. A real station would set the threshold to its own sales or pipeline specification. The story is the same: water that leaves with the oil has to be taken out somewhere downstream.

**6. How do the advisories actually decide to raise?**
Each of ADV-101 to ADV-110 has a rationalisation record in the ISA-18.2 alarm management style: cause, consequence, action, priority, and a maximum response time, plus an on-delay and a deadband. ADV-102, the one we showed, is high priority. It raises when the estimated interface is high and the projected time to the 2 percent water-in-oil limit is short, or when the water-in-oil estimate itself has already passed 1 percent, after a 60-second on-delay. When the dump valve has no authority left, the rule looks further ahead. High, medium and low are shown in that order. Model-based advisories are withheld if the twin's confidence is low, and a separate low-confidence advisory, ADV-106, explains why. None of them writes to the plant. We are built to follow the standard; we are not certified to it.

**7. Ten advisories on one vessel: will operators drown?**
Ten is more than the five we first planned. One of them, ADV-110, is only a request to read the sight glass, not a process alarm. In 144 hours of quiet running, after the last fixes, the board raised nothing. The hidden-hazard cases are meant to ring, and they did, in 12 of 12. We have not yet done a workload test with real operators. That is part of what a pilot on one station would give us.

**8. What if the differential pressure transmitter drifts?**
A slow drift in that cell can look exactly like a real rise in the oil-water line. The twin cannot tell those two apart on its own, and we do not pretend it can. It asks the operator, through ADV-110, to read the sight glass or the try-cocks and enter that reading. When the operator answers, the interface error on that drift test came down to 0.079 metres over 6 seeds. If no one answers, the false warnings stay. So Emeka is still in the loop, and that is by design.

**9. What if the operator is asleep, or at home, at 2 AM? Can this show on a phone?**
A flow station is staffed around the clock by shift operators. The 2:20 AM example is Emeka on the night shift, at the board, not a person woken at home. After a handover, a named operator may be at home, but the board is still staffed. We have not built remote or phone viewing. Grafana already opens in a browser, and because SepTwin is read-only, a remote view could never send a command to the plant. That would be a possible pilot extension, with the site's own sign-in, not something we ship today.

## Machine-learning facts (verified from the repo)

Source: `septwin/twin/ml.py`, `septwin/training.py`, `models/carryover_meta.json`, and master file section 5.7. Do not use the line "trained on thousands of simulated separator runs." That overstates the number of runs.

| Item | Fact |
| --- | --- |
| Model | Two `HistGradientBoostingRegressor` models (scikit-learn): one for water in oil, one for oil in water. 300 iterations, learning rate 0.08, 31 leaves. They predict the log10 of the fraction. |
| Training set | 40 randomly generated simulated separator runs, **47,960 samples**. Simulated data only. |
| Validation set | 12 different simulated runs, **14,388 samples**. |
| Features (12) | Estimated interface, estimated total level, estimated inlet flow, estimated water cut, measured oil flow, measured water flow, interface rate per hour, interface standard deviation, LT-101 residual, DPT-101 residual, LT noise ratio, and gas-consistency residual. |
| When it is used | Only if its validation mean absolute error beats the physics correlation, and only while twin confidence is "normal." Otherwise the physics correlation is used. Both regressors are currently selected. |
| Validation error (water in oil) | 0.178 percentage points for the machine learning model, against 0.305 for physics. |
| Honest limit, if asked | On the evaluation runs that actually crossed 2 percent (round 4), the machine learning error was worse than physics (0.575 against 0.422 percentage points). Do not volunteer this in the 5-minute demo. If a judge presses on accuracy, say it, and say that is why the physics and the filter remain the core, with machine learning as a refiner that we will retrain on real station data. Oil-in-water selection is weak: no validation sample exceeded 2 percent. |


## Security and network facts (verified from the repo)

Sources: `septwin/addons/opcua/security.py`, `server.py`, `client.py`; `docs/ADDITIONS_RUNBOOK.md` sections 1 and 5; `addons/grafana/grafana.ini`; `addons/grafana/docker-compose.yml`; `addons/grafana/start_stack.sh`; `addons/windows/start-grafana-stack.ps1`; `addons/grafana/provisioning/datasources/septwin.yaml`; `septwin/addons/grafana/influx_sink.py`. Only claim what is in this table.

| Item | Fact |
| --- | --- |
| Write path | None. The OPC Unified Architecture reader has no write code. Every plant tag is marked CurrentRead only. The server applies a read-only permission ruleset and refuses writes, method calls, and add or delete requests with BadUserAccessDenied. All three layers are tested. Acknowledge, Hold, Dismiss and What-if never write to the live plant. |
| Laptop demo default | OPC Unified Architecture security policy "None", anonymous login, bound to 127.0.0.1. Acceptable only because both ends are on one laptop, with simulated data. |
| Optional tighter mode | `--security sign-encrypt`: Basic256Sha256 Sign and Encrypt, self-signed certificates (created under `addons/opcua/pki/`, not committed), username `septwin`, password from the environment variable `SEPTWIN_OPC_PASSWORD` (no default password). Anonymous logins are refused. Honest limit, if asked: the demo trusts any client certificate, and the password check is a simple local one. A real site needs a managed trust list and the asset owner's own user management. We claim the design direction, not ISA/IEC 62443 certification. |
| Grafana | Optional, off unless started with its own command. Listens on 127.0.0.1 port 3000 only (`http_addr = 127.0.0.1`). `[auth.anonymous] enabled = true` with `org_role = Viewer` (viewers cannot edit). The login form is not disabled (`disable_login_form = false`). No login is needed to view the dashboard. The repo does not set `GF_SECURITY_ADMIN_PASSWORD` or any other Grafana administrator password. Do not claim the login is locked down. |
| InfluxDB | Optional, 1.8, listens on 127.0.0.1 port 8086 only. No authentication is enabled in the compose file, the start scripts, or the datasource. The sink posts unauthenticated HTTP `/write`. No admin user or password is configured. This is acceptable only on localhost with simulated data. |
| Remote or phone viewing | **Not built.** There is no phone app, no remote login, and no hosted viewer in the demo path. Grafana opens in a browser on this machine. You may say, as a design property and not as a shipped feature: because SepTwin is read-only, viewing it remotely could never send a command to the plant. |

## Changelog

| Date and time (WAT) | Change |
| --- | --- |
| 2 Dec 2026, about 07:10 WAT | First version. Timed 5-minute path continuing the approved Emeka talk. Plant times re-verified on current `main` (Inflow surge, seed 2): ADV-102 at 01:34:55, 20.2 min lead, true 2% at 01:55:10. ISA-18.2 and machine-learning beats included. Grafana and OPC Unified Architecture left as spoken lines, not live clicks. What-if figures measured at 01:34:57. Eight Q&A answers. |
| 2 Dec 2026, about 07:00 WAT | Added a 4:00 to 4:50 spoken block on security decisions and technical complexity (read-only OPC Unified Architecture, no write path, operator in charge, laptop anonymous/localhost versus sign-and-encrypt on a real site, Grafana viewer-only on localhost). Remote or phone viewing is stated as not built; the "viewing it remotely could never send a command" line is a design property, not a shipped feature. Q&A 9 added for the 2 AM / away-from-board question. Earlier beats tightened so the slot still finishes at 5:00. Security and Grafana/InfluxDB auth facts appended. |
| 2 Dec 2026, about 07:15 WAT | Diagnostics page is up to date (ADV-101 to ADV-110). The 5-minute path is unchanged. If a judge asks in Q&A, Diagnostics may be opened. |
| 2 Dec 2026, about 07:45 WAT | Diagnostics fix plus a Grafana view button: if Grafana is healthy it opens the live dashboard; if not, it starts the optional stack in the background and never freezes the board; after about 90 s it shows the saved picture, labelled not live. Pre-show now recommends starting Grafana before the time jump. Optional 15-second Grafana look added, not in the required path. |
| 2 Dec 2026, about 12:50 WAT | Short Diagnostics look (10 to 15 s) added to the required 5-minute path, just after the security block. Time taken from the what-if window (now 3:00 to 3:50) and a slightly shorter security block (3:50 to 4:35). Spoken line matches the live Diagnostics labels. Combined rehearsal document: `docs/SEPTWIN_PITCH_AND_DEMO.docx` and `.pdf`. |
