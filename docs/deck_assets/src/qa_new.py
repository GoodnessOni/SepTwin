# Round 5 Q&A extension. No em dashes. Abbreviations are expanded automatically by abbrev.py.
CORRECTIONS = [
 "Brownfield stations often do have a local interface instrument: a displacer or radar on the vessel that drives the water dump valve. The problem is that this reading is not on the control-room screen, or it is not trusted. We have no count of how many stations are like this.",
 "Pressure, flow and temperature transmitters are hard sensors: real instruments. The soft sensor is the calculated estimate. Never say the line is estimated \"perfectly\"; it is an estimate with an uncertainty band.",
 "The figures are 1.40 m total level, 0.62 m interface (oil-water line) and 0.85 m for the ADV-101 threshold. Not 14, 140, 162 or 55%.",
 "An interface at 0.85 m (ADV-101) does NOT mean water is already leaving with the oil. It means less settling time is left. On the demo run, true water in oil only crossed 2% at 01:55:10.",
 "Choking the inflow reduces the whole well stream, oil and gas too, not just the water.",
 "A residual is an instrument's reading minus what the twin predicted that instrument would read.",
 "Read-only: lead with \"the code has no write path, and a test proves it\". The ISA/IEC 62443 zones are a second layer. The OPC UA link has only been tested against a simulated server.",
 "\"Products don't fit old stations\" and \"most stations are mixed\" were unsourced; do not say them. Safe line: at many older stations the interface reading is local, missing or not trusted; commercial options exist and are more proven; SepTwin targets the low-instrument case.",
 "Never say \"Shell took seven years\". What the sources say: the Shell Nyhamna twin cost about NOK 100 million (Kongsberg, 2019), and its front-end implementation took six months (Chemical Processing, 2023).",
]
LESSON_QA = [
 ("What does the physics model do?",
  "It keeps track of volumes in a round, horizontal tank. Liquid in, minus oil out, minus water out, gives the total level. Water in, minus water out, minus the water carried over with the oil, gives the oil-water line. Gas pressure comes from the ideal-gas law. Stokes' law gives how fast droplets settle, and that is compared with how long the liquid stays in the vessel (residence time). A logistic, S-shaped curve turns the height of the oil-water line into how much water is carried over with the oil."),
 ("How does the EKF correct itself?",
  "Every second the model predicts what each instrument should read. The Kalman gain weighs the model against the instrument using their error scores: how much each one is trusted. Example: the model predicts total level 1.40 m and LT-101 reads 1.42 m; the filter moves its estimate part of the way toward 1.42 m, further if the instrument is trusted more than the model."),
 ("What is the uncertainty band, and when does ADV-106 come up?",
  "The band is the filter's own error estimate around the oil-water line (two standard deviations either side). ADV-106 (low confidence) comes up when a tag is stale, flat-lined or bad, when the smoothed LT-101 or DPT-101 residual goes beyond its limit, or when an estimate is pinned at a physical limit. While ADV-106 is active, SepTwin holds back its model-based advisories."),
 ("What does ADV-101 do?",
  "Estimated interface high. It comes up when the estimated oil-water line stays above 0.85 m for 60 seconds, and clears below 0.80 m. Priority Medium. Action: check the dump valve and FT-101W, and confirm with the sight glass or a grab sample. Maximum time to respond: 30 minutes."),
 ("If ADV-102 is ignored, does it switch to ADV-101?",
  "No. They are independent advisories, each with its own rule. ADV-102 stays active until its own condition clears; Acknowledge only marks it as seen. ADV-101 can come up beside it, as on the demo run at 01:42:47, and it is shown as related under ADV-102."),
 ("Won't this flood the operator with alarms?",
  "There are few advisories: ten are defined, and in 144 simulated quiet hours SepTwin raised none after the final fix. Each one has cause text and a priority. There is designed suppression: ADV-106 holds back the model-based advisories when confidence is low. And now consequential grouping, following ISA-18.2: ADV-101, ADV-103 and ADV-105 are shown as related under ADV-102, so the operator sees one problem."),
 ("Why does ADV-102 outrank ADV-101?",
  "Both point to the same consequence, water leaving with the oil, but ADV-102 measures it directly: it comes up when water in oil is projected to reach 2% within 35 minutes, or the estimate is already above 1%, and it needs a response within 15 minutes. ADV-101 is a precursor; on the demo run it came up with about 12 minutes left. Choking the inflow fixes both. ISA-18.2 sets priority by how severe the consequence is and how much time there is to respond, and the grouping handles rising urgency."),
 ("Is the problem real?",
  "Carry-over is a well-known separator problem. Sources: an Emerson guided wave radar guide on measuring interfaces with emulsion; the SPE JPT \"Savvy Separator\" article (2017), which says poor separator performance gives water in the oil that misses sales specification; an SPE ATCE 2024 abstract saying Ughelli East, Ughelli West and Utorogu are still producing; and the Lee Engineering project page on a pneumatic-to-electric upgrade at Odidi. We have no count of how many stations have the problem."),
 ("What about competitors?",
  "Commercial digital twins exist (Kongsberg, AspenTech), and so does Emerson soft-sensor software. Rosemount 5300 guided wave radar and Tracerco nucleonic profilers measure the interface directly, with better stated accuracy, but they need new nozzles and hot work, and a nucleonic profiler needs an NNRA licence. Kalman filter papers on separators go back to about 2013 (Arvoh et al.). Commercial options exist and are more proven."),
 ("So what is SepTwin's edge?",
  "It works from the instruments already there plus one DP transmitter, on free software, with honest uncertainty, and it gives early warning plus a what-if on a copy of the plant. Never say \"nobody has done it\"."),
 ("What about Shell?",
  "SPDC put out a 2024 tender for brownfield facilities upgrades. The Shell Nyhamna digital twin, at a Norwegian gas plant, cost about NOK 100 million (Kongsberg, 2019), and its front-end implementation took six months (Chemical Processing, 2023)."),
 ("Pneumatic or electronic: does it matter?",
  "Yes. Pneumatic instruments send air signals of 3 to 15 pounds per square inch. Electronic ones send 4 to 20 milliamps or digital signals to a PLC. SepTwin needs electronic readings, so a fully pneumatic station needs basic transmitters first. PLCs are widely used in Nigeria."),
 ("What does Emeka do when ADV-106 comes up?",
  "He opens Diagnostics: tag status (stale for more than 5 seconds, flat-lined or bad), the residuals and the twin's confidence. Then he takes a sight-glass reading; ADV-110 asks for exactly that, and the reading is entered as LG-101."),
 ("Has it worked on a real separator?",
  "Not yet. In simulation the oil-water line was within 3.9 cm on average (worst 10.2 cm). We also stress-tested it with real public data from Petrobras 3W, Equinor Volve, Cranfield University PRONTO and UNIVPM; none of those has a real oil-water line."),
 ("How did you get 7 million naira, and is it cheap?",
  "Pilot kit, our planning estimate, not a vendor quote: industrial fanless edge PC 1,500,000; industrial firewall or one-way gateway 1,200,000; uninterruptible power supply, enclosure, cabling and switch 600,000; control-room monitor 300,000; DP transmitter with manifold 2,500,000; contingency 15% 915,000; total 7,015,000 naira. Installation labour by station staff is not included. Competitors' prices are not public, so we never call it cheap."),
 ("If we give you one thing, what should it be?",
  "Real station data first. Every number we have shown is simulated."),
]
ROUNDS = [
 ("Round 1: the separator and the oil-water line", [
  ("What does a three-phase separator do?", "It lets gas, oil and water separate by gravity: gas at the top, oil in the middle, water at the bottom, each leaving by its own outlet."),
  ("Why does a rising oil-water line matter?", "As it rises there is less settling time, and when it gets near the oil outlet, water starts leaving with the oil, which can push the oil off specification.")]),
 ("Round 2: the soft sensor", [
  ("What is a soft sensor?", "A value the software calculates from other instruments instead of measuring it with its own instrument. In SepTwin, the oil-water line and water in oil."),
  ("Which sensors are hard sensors?", "The real transmitters: pressure, temperature, total level and the flows, plus the one DP transmitter.")]),
 ("Round 3: the Extended Kalman Filter", [
  ("What does the EKF do in one sentence?", "It runs the physics model and keeps correcting it with each new reading, weighing model and instrument by how much each is trusted."),
  ("What is the Kalman gain?", "The weight that decides how far the estimate moves toward the instrument reading.")]),
 ("Round 4: the uncertainty band", [
  ("What does the band show?", "How sure SepTwin is about the oil-water line: the filter's own error estimate, two standard deviations either side."),
  ("What happens when SepTwin is not sure?", "It raises ADV-106 (low confidence), says why, and holds back its model-based advisories.")]),
 ("Round 5: ADV-101 and ADV-102", [
  ("When does ADV-101 come up?", "Estimated interface above 0.85 m for 60 seconds; clears below 0.80 m; Medium priority."),
  ("When does ADV-102 come up?", "Water in oil projected to reach 2% within 35 minutes (with the line above 0.75 m), or the estimate above 1%; High priority, 15 minutes to respond. On the demo run it came up at 01:34:58, about 20 minutes before the 2% crossing at 01:55:10.")]),
 ("Round 6: the what-if", [
  ("What does the what-if do?", "It copies the plant from this moment and runs the next three hours on the copy three ways. It never touches the plant."),
  ("What were the results?", "Do nothing: water in oil crosses 2% (at 01:55:10 on the live run). Lower the setpoint: no help, because the dump valve is already at full capacity. Choke the inflow 20%: water in oil stays at about 0.2%. Choking cuts the whole well stream.")]),
 ("Round 7: Why it flagged", [
  ("What does Why it flagged show?", "Cause, consequence, suggested action, time to the 2% limit, maximum time to respond, related advisories and the contributing residuals."),
  ("What is a residual?", "An instrument's reading minus what the twin predicted that instrument would read.")]),
 ("Round 8: security", [
  ("How do you know SepTwin cannot write to the plant?", "The code has no write path, and a test proves it. The ISA/IEC 62443 zones with one read-only conduit are a second layer."),
  ("Is the OPC UA link tested on a real system?", "No. Only against a simulated server; writes are refused there.")]),
 ("Round 9: evidence and the ask", [
  ("Is any of this real data?", "Every result is simulated: mean error 0.039 m, worst 0.102 m. We stress-tested with real public data (Petrobras 3W, Equinor Volve, Cranfield University PRONTO, UNIVPM), but there is no real separator data yet. Say \"no real separator data\", never \"no real data\"."),
  ("What do you ask for?", "Real station data first; then mentors to review our alarm design and security zones; then a pilot: one DP transmitter at one station, read-only beside the operators, pilot kit estimated at 7,015,000 naira, our estimate, not a quote.")]),
]
JUDGE_INTRO = ("What we checked: the ISA Nigeria challenge pages (isanigeria.org, Student Technical Challenge, and the ISA Nigeria LinkedIn posts, read 3 December 2026) say proposals must cover the problem, the digital twin, the software, practical workability, and how ISA standards map to the design and the test evidence (\"Naming ISA standards in your proposal isn't enough\"). Judges usually probe those points. Answers below use only SEPTWIN_MASTER.md.")
JUDGE_QA = [
 ("Is this a digital twin, or just a simulation?",
  "It runs beside the plant, reading its signals every second, and the EKF keeps the model in step with the instruments; the what-if runs on a copy. In the demo, the plant itself is our simulator, because we have no real station connected yet."),
 ("You named the standards. Where is the evidence you applied them?",
  "ISA-18.2: every advisory has cause, consequence, action, priority and time to respond, with on-delays and deadbands; 0 advisories in 144 simulated quiet hours after the final fix. ISA-101: grey screens, colour only when abnormal, a hierarchy from Overview to Diagnostics. ISA/IEC 62443: one read-only conduit; write attempts over OPC UA are refused and tested; no port scan yet. ISA-95: the twin sits at Level 3. ISA-84: outside the safety system, no risk-reduction credit. Built to follow, not audited or certified."),
 ("How would this actually be installed at a station?",
  "A pilot kit: an industrial edge PC, an industrial firewall or one-way gateway, uninterruptible power supply and cabling, a control-room monitor, and one DP transmitter with manifold, about 7,015,000 naira by our estimate. It reads the existing electronic signals read-only. Station staff would install it; that labour is not in the estimate. A field pilot happens only if a station operator authorises it."),
 ("How did you validate it?",
  "In simulation: warned in 12 of 12 test cases, median 23 minutes; oil-water line mean error 0.039 m. Cross-checked against DWSIM, a free, open-source chemical process simulator: within 1.4 cm. Stress-tested with real public data. Honest limit: the plant model and the twin share the same physics, and there is no real separator data yet."),
 ("What happens if an instrument fails or drifts?",
  "Stale, flat-lined or bad tags raise ADV-106 and hold back model-based advisories. A drifting DP transmitter looks like a real water rise, so SepTwin asks for a sight-glass reading (ADV-110); with those readings the error fell from 0.26 m to 0.061 m on 3 simulated seeds (0.079 m on 6 seeds after later fixes)."),
 ("What is original here?",
  "The combination: a low-instrument design checked with an observability analysis, hybrid physics and filter, and honest uncertainty. Read-only advisory on its own is not unique, and prior art exists for soft sensors and Kalman filters on separators."),
 ("Does the machine learning matter?",
  "Only a little. It improved average error in simulation, but on the runs that crossed the limit it was worse than physics (0.575 against 0.422 percentage points), and it falls back to physics when confidence is low. The core is the physics and the filter."),
 ("Can it scale to other vessels or stations?",
  "We modelled one horizontal three-phase vessel with its own design values. Another vessel would need its own values and a check; we have not tested that."),
 ("Have operators used it?",
  "Not yet. There is no usability test with real operators; that is in the plan."),
 ("Who pays, and what is it worth?",
  "Our costs are estimates. No customer or business case has been tested yet."),
]
