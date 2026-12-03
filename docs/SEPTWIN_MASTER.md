# SepTwin master file

**The single source for the ISNAC 2026 pitch and for answering judges.** Built on 1 Dec 2026 (Africa/Lagos time, WAT, UTC+1) from the repository, the ISA emails and documents, the proposal PDF, the video script and the owner's memory notes. Nothing here is meant to be invented. Where something is uncertain it is marked **UNCERTAIN**, and where two sources disagree it is listed in section 15.

How to use this file:

- Every section opens with a **Plain words** part, then a **Technical detail** part.
- Cite where a fact comes from: a file path, a git commit hash, or an email date (all times converted to WAT; Gmail shows UTC).
- When the project changes, edit the relevant section and add one line to the change log (section 16). Do not delete old numbers silently; move them to the change log.
- Rule for all spoken or written claims: **every number is simulated unless section 7 says it came from a real public data set, and no number is from a Nigerian production separator.**

Contents: 1 Summary, 2 Timeline, 3 Brief and standards, 4 Proposal, 5 Build 1 (23 to 24 Nov), 6 Upgrades (1 Dec rounds 1 to 4 and ADV-110), 7 Data, 8 Results, 9 Limits, 10 Planned and not built, 11 Data outreach, 12 Opening statistics and industry evidence, 13 Glossary, 14 Likely judge questions, 15 Contradictions and gaps, 16 Change log.

---

## 1. One-paragraph summary

**Plain words.** SepTwin is a computer copy (a "digital twin") of one oil, gas and water separator at an older onshore flow station in Nigeria. Such stations usually measure only pressure, temperature, total liquid level and the three outlet flows (gas, oil, water). Nobody sees where the oil and water layers meet inside the vessel, so water can start leaving in the oil line and the station only finds out later from a sample or a tank. SepTwin reads the instruments the station already has, plus one optional extra pressure-difference sensor, and works out the hidden numbers: the oil-water interface height, the water share of the inflow, and the water leaving in the oil (carry-over). It warns the operator with a short reason before the water leaves, lets the operator try "what if" changes on a copy, and never writes to the plant. The operator stays in charge.

**Technical detail.** SepTwin is a read-only, advisory digital twin of horizontal three-phase separator V-101 (design values in `septwin/params.py`). A physics model (volume balances on circular-segment geometry, ideal-gas pressure, Stokes settling against residence time, a logistic carry-over correlation) is run once a second inside an extended Kalman filter whose measurements are LT-101 (total level), DPT-101 (bottom-to-top differential pressure, configuration B only) and FT-101G (gas meter). It estimates total level, interface level, inlet flow, inlet water cut, and three slow bias states (LT-101 offset, DPT-101 zero, gas-oil ratio correction). Residual checks, a foam detector, an emulsion-band monitor, an oil carry-under monitor, a gas-oil ratio change detector, a dump-valve-versus-controller check and an operator sight-glass check feed ten rationalised advisories (ADV-101 to ADV-110) in the style of ISA-18.2, shown on six screens laid out in the style of ISA-101. A gradient-boosted regressor trained only on simulated data refines the water-in-oil estimate when confidence is normal. All results come from the team's own simulated plant. The code is `GoodnessOni/SepTwin` on GitHub (private).

---

## 2. Full timeline

All times are WAT (UTC+1). Gmail reports UTC; the UTC value is given where it matters.

| Date and time (WAT) | Event | Source |
| --- | --- | --- |
| Before 15 Oct 2026 | Flyer: "Registration Opens 15th of October". | `/workspace/isa/NEXT-GEN-CHALLENGE.jpeg` |
| 24 Oct 2026, 11:33 (10:33 UTC) | ISA Nigeria registration confirmation email "ISA Next-Gen Automation Challenge" with the flyer and the 8-page brief attached. Asks for the proposal by Google Form and as a reply with the proposal attached. | Gmail `1a16d795fa6d3b60`; `/workspace/isa/brief.pdf` |
| 3 Nov 2026 | Registration closes (brief page 8). | brief |
| 10 Nov 2026, 13:20 | Google Form receipt: group of two, "Goodness Oluwapelumi Oni" and "David Izuchukwu Gilbert", group name SepTwin, University of Lagos, transcripts uploaded, proposal PDF uploaded. | Gmail `1a1c566e8301b32f` |
| 10 Nov 2026, 13:54 | Proposal emailed to info@isanigeria.org as a reply to the 24 Oct email. | Gmail `1a1c5869af4293c9` |
| 10 Nov 2026 (deadline day) | Proposal submission closes (brief page 8). | brief |
| 10 Nov 2026, 20:50 | ISA writes to all participants: a technical problem with the ISA mailbox; form submissions were received; anyone who only replied by email should resend by Fri 13 Nov. | Gmail `1a1c70366b34dff1` |
| 10 Nov 2026, 21:52 | We resend the proposal (`ISA-Proposal-SepTwin-Oni-Gilbert.pdf`, 770,204 bytes) with registration details. | Gmail `1a1c73bde33139fe` |
| 19 Nov 2026, 23:46 | We ask ISA when shortlisted teams will be announced. | Gmail `1a1f5fd96ac777fe` |
| 20 Nov 2026, 22:57 (21:57 UTC) | **Top 20** email: submit a one-minute video by 24 Nov; "functional simulation ... is a mandatory requirement for the final presentation". | Gmail `1a1faf6a3da43a3a` |
| 23 Nov 2026 | Video script approved and video submitted through the ISA form (deadline 24 Nov). Design plan for the simulator written and approved the same day. **Source: owner memory notes only; no Gmail receipt was found.** | memory `/bot/workstream/isa-nigeria-next-gen-automation-challenge`; `/workspace/isa-video/SCRIPT.md`; `PLAN.md` |
| 23 to 24 Nov 2026 | Build 1: steps 1 to 8 of the simulator (section 5). | `PROGRESS.md` |
| 25 Nov 2026, 18:56 and 19:30 | Repository first committed and pushed (`8d9f12c`, `998503b`): per-visitor demo sessions. | git log |
| 27 Nov 2026, 11:00 (10:00 UTC) | **Top 6 finalist** email from Salaudeen Ridwan, Student Liaison Officer (venue, format, assessment criteria in section 2.2). | Gmail `1a21c72c1e214a52` |
| 27 Nov 2026, 16:50 | We confirm attendance for "my teammate David Gilbert and I", apologise for being past the 4:00 PM deadline, and ask whether David must also send a passport photograph. No reply from ISA found in Gmail. | Gmail `1a21db31dcb8c1a7` |
| 29 to 30 Nov 2026 | Owner asked for beginner-level teaching of automation and SepTwin in chat. | memory |
| 30 Nov 2026, 18:00 | ISA prep meeting on WhatsApp (details in section 2.3). | memory; parent conversation |
| 1 Dec 2026, about 11:12 to 21:39 | Upgrade rounds 1 to 4 and ADV-110 tuning (section 6). | git log `cd9f1c5` to `f01df5b` |
| 1 Dec 2026, 19:23 and 19:24 (18:23, 18:24 UTC) | Outreach emails sent (section 11). | Gmail `1a232d930dd334f1`, `1a232da145c57f36` |
| 1 Dec 2026, 20:02 (19:02 UTC) | Render emailed "deploy failed for septwin" for commit `29f579d`. See contradiction C9 in section 15. | Gmail `1a232fcbaa8b3d2b` |
| **3 Dec 2026, 8:00 AM check-in** | **ISNAC 2026 final pitch** at "Four Points by Sheraton" (the ISA email wrote "4 point by Sheraton"). 3 min presentation, 5 min demo or simulation, 2 min Q&A. Slides as PDF or PPT on our own laptop with a working HDMI port. Contact: Salaudeen Ridwan, WhatsApp only, 0810-892-3120. | Gmail `1a21c72c1e214a52` |

### 2.1 Selection path (brief page 7 and the 24 Oct email)

20 shortlisted, then 6 finalists, then 2 winners. Prizes (flyer and brief page 6): 1st place NGN 2,000,000 plus a 6-month internship in industrial automation; 2nd place NGN 1,000,000 plus a 3-month internship placement in industrial automation. The Top 6 email itself only says "The winner will receive a prize and special recognition".

### 2.2 Exact words that matter (quoted)

From the 24 Oct email: "Digital Twin for Industrial Operations". "reply directly to this email and attach a copy of your project proposal."

From the 20 Nov email: "To qualify for the final stage, you are required to submit a one minute video briefly explaining your project proposal, the problem it aims to solve, and what you intend to achieve with your proposed solution." and "Participants who qualify for the final stage will be required to develop and demonstrate a functional simulation of their proposed project during their presentation at the ISA Conference. This is a mandatory requirement for the final presentation."

From the 27 Nov email:

- "Your proposal stood out for its innovation, relevance, feasibility and technical quality, and for how well it aligns with the conference theme, 'Beyond Control: Next Generation Systems for a Connected Industry.'"
- "you will pitch your solution live to a panel of industry professionals at the ISNAC 2026 conference."
- "Pitch format: 3 minutes presentation + 5-minute demo demonstration/stimulation + 2 minutes Q&A"
- "Come along with your final pitch slides (PDF or PPT) on your laptop and make sure it has a working HDMI port."
- "Prepare to present how your solution addresses a real industry problem, its practicality, and its expected impact."
- "How you will be assessed: Innovation, relevance, feasibility, technical quality, impact, and alignment with the conference theme. Show clearly how your solution solves a real industry problem."

From the ISA website `https://isanigeria.org/student-technical-challenge/` (fetched 1 Dec 2026), section 6 "How will entries be evaluated?" ("The proposed judging framework may consider the following criteria"):

1. Problem relevance: "How important and clearly defined is the selected industrial problem?"
2. Technical understanding: "Does the student demonstrate a sound understanding of digital twins, instrumentation, automation, and the selected process?"
3. Innovation: "Does the proposed solution offer a useful or creative approach?"
4. Feasibility: "Can the proposed approach realistically be implemented with appropriate resources and data?"
5. Data and modelling approach: "Is the proposed use of sensor data, simulation, and digital modelling clearly explained?"
6. Operational value: "Could the solution improve reliability, efficiency, safety, maintenance, or decision-making?"
7. Presentation and communication: "Can the student explain the solution clearly and defend the technical decisions made?"

The website also says: "A well-developed concept, simulation, digital model, software prototype, or interactive dashboard may be sufficient", "Presentations may be done individually or in groups of a maximum of two members", and "The final judging process ... will be conducted according to criteria announced by the organizers." No point weights have been published anywhere we found.

### 2.3 The 30 Nov WhatsApp prep meeting

**UNCERTAIN in detail.** I could not read the WhatsApp text itself. The transcript search returned nothing, and the memory note is cut off at the source. What is recorded:

- Time: 30 Nov 2026, 6:00 PM WAT, on WhatsApp (memory note).
- Organisers said to come early because seats are limited; each team member should present a part; each team should bring the system running on its own laptop (memory note, cut off after "its o").
- As relayed in the owner's chat on 1 Dec (parent conversation): timekeeping itself is scored; both teammates present; "no template"; they want to see that you can explain and summarise in your own words.
- Honest-pitch rules the owner accepted on 30 Nov (memory note, also cut off at the end): ISA did not assign the separator problem (we chose it); do not claim a number such as "most Nigerian stations cannot see the interface", say "many older stations"; about NGN 2.5 million for an extra differential pressure transmitter is only our estimate and must not be called cheap; read-only or advisory behaviour is not a unique differentiator; alarms following ISA-18.2 are normal practice (the rest of that note is cut off).
- As of 1 Dec the owner plans to present alone on 3 Dec because David Gilbert may not attend (memory note). The 27 Nov confirmation email told ISA that David would attend. **Open action:** tell Salaudeen Ridwan on WhatsApp if the plan is solo.

---

## 3. The original brief and the standards requirement

**Plain words.** ISA did not hand us a problem. It asked each team to pick a real industrial problem and show how a digital twin (software + process data + a model of a physical asset) could solve it. The proposal had to cover five things, and it had to show how ISA standards shaped the design, not just list their names.

**Technical detail (brief pages 1 to 8, `/workspace/isa/brief.pdf`; the pages are pictures, so the text below was read from the images).**

- Page 1: "Digital Twin for Industrial Operations. Next-Gen Automation Challenge. Solve a significant operational problem: combine software, process data and a model of a physical asset for better industrial decisions and performance."
- Page 2: any industry fits (manufacturing, oil and gas, power, water, food processing, pharmaceuticals, mining, logistics and others). "Your proposal must explain: the problem, the digital twin, the software, practical workability, standards and originality."
- Page 3, the five parts: (1) The problem: industry, affected process, present limitations and measurable objectives. (2) The digital twin: physical counterpart, model, data sources, update method and the decisions it supports. (3) The software: tools, architecture, interfaces, licences and deployment needs. (4) Practical workability: equipment, implementation steps, schedule, estimated costs, risks and testing plan. (5) Standards and originality: relevant ISA standards, evidence of their application and your original contribution.
- Page 4, "Map standards to your design": "Link applicable standards to design choices, implementation steps and verification evidence. Simply listing their names is insufficient." Listed standards: ISA-95 (enterprise-control integration), ISA/IEC 62443 (industrial cybersecurity), ISA-88 (batch control), ISA-101 (operator interfaces), ISA-18.2 (alarm management), ISA-84 (process functional safety, where relevant). "Identify applicable parts and editions. Describe how you will test performance and distinguish simulated results from field evidence."
- Page 5, "What judges look for: credible, specific, standards-led": (01) a clearly defined problem; (02) a technically credible solution; (03) explicit software and implementation details; (04) ISA standards applied in design and verification (the page says "an verification", a typo for "and"). "Map standards to design choices, steps and test evidence. Listing names is not enough."
- Page 6: prizes (section 2.1) and eligibility: undergraduate at a Nigerian university; registered Nigeria student with student ID card; current student-status evidence. (The flyer says "Nigerian/Algerian university".)
- Page 7: 20 shortlisted, 6 finalists, 2 winners; official link `https://isanigeria.org/student-technical-challenge/`.
- Page 8: registration closes 3 Nov 2026; proposal submission closes 10 Nov 2026; conference registration closes 30 Nov.

Note: the website text says the final is "TOP 5 STUDENTS"; the brief and emails say 6 finalists. We follow the emails (section 15, C4).

**What this means for the pitch.** The judges were told to look for a defined problem, a credible solution, explicit software details and standards applied in design and verification. Our proposal and build were organised around exactly those four points.

---

## 4. What our proposal said

Source: `ISA-Proposal-SepTwin-Oni-Gilbert.pdf` (11 pages, 770,204 bytes; local copies `/workspace/isa/resend/`, `/workspace/isa/proposal/ISA-Proposal-Separator-Twin.pdf` and `/workspace/isa-video/`; the `/workspace/isa-video/` copy is byte-identical to the `resend` one; the `/workspace/isa/proposal/` copy was not compared). Submitted 10 Nov 2026. Title: **"SepTwin: A Low-Instrument Digital Twin for Three-Phase Production Separators at Brownfield Onshore Flow Stations"**. Team: Goodness Oluwapelumi Oni (Systems Engineering, 300 Level, University of Lagos) and David Gilbert (Chemical Engineering, 300 Level, University of Lagos). Page 1 note on evidence: "all numerical results in this proposal come from the team's own simulation with assumed parameters and are labelled as simulated. No field data, plant data or company partnership is claimed."

**Plain words.** The proposal said: older flow stations cannot see the oil-water boundary; we built a physics-based twin that estimates it from existing instruments; one cheap extra sensor makes it work; here is a plan, a cost, the standards, and a promise to show it live.

### 4.1 Problem (proposal section 1)

Industry: upstream oil and gas, onshore production. Process: three-phase gravity separation at a flow station. Limitations listed: hidden interface (held by a local pneumatic controller or sight glass, no signal to the control room); late detection (grab samples, BS&W tests or downstream tanks); upsets driven by inflow changes (slugs, a well brought back, water-cut change; gas blow-by and liquid carry-over into the gas line); no safe place to try changes; upgrade cost and access (nozzles, hot work, shutdown windows, budget).

### 4.2 Measurable objectives (project targets, "not industry benchmarks")

| ID | Objective | Target (simulation) | Proposal status after the first run | Status now (simulated, 1 Dec; see section 8) |
| --- | --- | --- | --- | --- |
| T1 | Interface estimation error, configuration B | RMS at most 0.08 m, maximum at most 0.15 m across test scenarios | One scenario: RMS 0.051 m, max 0.142 m | Met on quiet and hidden-hazard runs: mean RMS 0.039 m, worst max 0.102 m (round 4). **Not met** on foaming, level drift and DP drift (mean RMS 0.272 m, worst max 0.591 m across those three) |
| T2 | Early-warning lead time before water in oil passes 2% (assumed limit) | At least 15 min | One scenario: 20 min | ADV-102 raised before the limit in 12 of 12 hidden-hazard runs, median 23.0 min (round 4) |
| T3 | False-alarm rate in normal operation | At most 1 per simulated 24 h | Not yet tested | Round 4 sweep: 1 advisory in 144 h (0.167 per 24 h), an ADV-110 sight-glass request, not a process alarm. Meets the target; breaks our earlier "zero" claim. After the final ADV-110 fix (`154c9ce`, 6 seeds, 144 quiet hours) the quiet runs raise 0 advisories (section 6.9) |
| T4 | What-if peak interface within 0.10 m of a second, more detailed model (DWSIM) | within 0.10 m | Not yet tested | **Met (simulated, static cross-check):** 0.014 m against DWSIM 9.0.5 thermodynamics driving SepTwin's own vessel dynamics (`results/dwsim_crosscheck.md`). DWSIM's own dynamic mode deliberately left out |
| T5 | Configuration A: advisory within 10 min of surge and dump valve saturation | within 10 min | Not yet tested | Surge: ADV-103 and ADV-105 on 6 of 6 runs; stuck valve: ADV-103 on 6 of 6 in the round 4 sweep. Test in `tests/test_step4_alarms.py::test_config_a_raises_visible_symptoms_within_10_min` |

### 4.3 The digital twin (proposal section 2)

- Physical counterpart: horizontal three-phase separator "V-101", inlet diverter, water section with dump valve, oil section over a weir with level control valve, gas outlet with pressure control valve. Assumed 2.4 m diameter, 7.5 m effective length, oil 850 kg/m3, produced water 1020 kg/m3.
- Three layers: physics (volume balances `dV_L/dt = Q_in - Q_oil - Q_water`, `dV_w/dt = WC x Q_in - Q_water - c x Q_oil`, circular-segment geometry, ideal-gas pressure, Stokes settling against residence time); state estimation (extended Kalman filter, EKF, with the DP relation `DP = g x (rho_w x h_I + rho_o x (h_L - h_I))`); optional data-driven layer (gradient boosting trained only on simulated data, used only where it beats the physics correlation).
- Data: no real separator data. Petrobras 3W considered; "describes well and subsea-line conditions, not separator internals, so it may be used only to shape realistic inflow disturbances". Main source is the team's own simulator.
- Update method: fast loop 1 s (read tags over read-only OPC UA or Modbus TCP, check quality, one EKF step, write to a time-series database); slow loop at each laboratory result or well test (update densities, water-cut prior, correlation coefficients, with version numbers); hourly model health check.
- Decisions supported: respond to rising interface or carry-over (control room operator); accept extra inflow (production engineer); change interface or level setpoint with a virtual test before Management of Change; schedule sampling or maintenance.
- Preliminary simulation (proposal 2.6): one 6-hour scenario, inflow 100 to 150 m3/h and water cut 0.40 to 0.60 at 1.5 h for 1.5 h; dump valve (80 m3/h) saturates; EKF given water density 1010 instead of 1020. Configuration B: interface RMS 0.051 m, max 0.142 m after the first 30 min; alarm at 1.61 h, about 20 min before simulated carry-over onset at 1.94 h; a 2-hourly grab sample would not be taken until 2.0 h. Configuration A (existing instruments only, sight glass every 4 h): estimate went the wrong way, RMS 0.52 m, so config A raises only surge and dump-valve-at-capacity advisories.
- Proposal what-if table (simulated): base surge peak interface 1.046 m, 65.8 min above 2% water in oil, peak 14.3%; interface setpoint lowered 0.6 to 0.45 m before the surge: peak 1.046 m, 51.2 min, 14.3%; inflow choked back 20% during the surge: peak 0.759 m, 0.0 min, 0.3%.

### 4.4 The two instrument configurations

- **Configuration A**: existing instruments only (pressure PT, temperature TT, total level LT, gas, oil and water flow meters FT). Cannot track the interface during a water-cut change.
- **Configuration B (default)**: configuration A plus one bottom-to-top differential pressure transmitter (DPT-101) on existing nozzles. The DP reading carries the interface information because water is denser than oil.

### 4.5 Software (proposal section 3)

Python 3 with NumPy, SciPy (solve_ivp) and scikit-learn; DWSIM (GPL-3.0) for the detailed cross-check; asyncua (OPC Unified Architecture client) and pymodbus; InfluxDB OSS; Grafana OSS (AGPL-3.0, unmodified, separate service); Eclipse Mosquitto MQTT broker in a demilitarised zone with TLS; Docker and Git. Architecture: three zones (control, twin, enterprise); data flow from zone 1 to zone 2 read-only; zone 3 optional and outbound summaries only. Deployment: fanless industrial edge PC on a UPS behind an industrial firewall. Tag names follow an ISA-95 hierarchy, for example `Site01.FlowStation.Separation.V101.LevelTotal`.

### 4.6 Costs (proposal 4.3, "planning estimates made by the team, not vendor quotations")

| Item | Phase | NGN |
| --- | --- | --- |
| Student prototype (laptop already owned, free software) | Prototype | 0 |
| Industrial fanless edge PC | Pilot | 1,500,000 |
| Industrial firewall or one-way gateway | Pilot | 1,200,000 |
| UPS, enclosure, cabling, switch | Pilot | 600,000 |
| Control room monitor | Pilot | 300,000 |
| DP transmitter with manifold (optional, configuration B) | Pilot | 2,500,000 |
| Contingency 15% | Pilot | 915,000 |
| **Total pilot with DP transmitter** | | **7,015,000** |

Installation labour by station staff is not included. Pitch rule from 30 Nov: these are our estimates, not quotations, and the DP transmitter is not to be called cheap.

### 4.7 The 16-week plan (proposal 4.2)

Weeks 1-2 literature review and design basis. 3-5 physics model in Python, verified against hand calculations and DWSIM. 6-7 scenario generator. 8-9 EKF and optional ML; accuracy tests (T1). 10 alarm philosophy and rationalisation (T2, T3). 11-12 InfluxDB, Grafana ISA-101 displays, what-if tool (T4). 13 security hardening and zone design (ISA/IEC 62443); read-only OPC UA test with a simulated PLC. 14 hardware-in-the-loop test: twin on edge PC reading a soft PLC (for example OpenPLC). 15 usability test with students and, if available, engineers. 16 final report, demonstration video, presentation. "A field pilot ... would follow only if a station operator authorises it. It is not part of the 16-week student plan." The proposal gives no calendar start date. Counting 16 weeks from the 10 Nov 2026 submission ends about 2 Mar 2027 (our arithmetic, not stated by ISA or the proposal). What is built versus planned is in section 10.

### 4.8 Risks, testing and validation plan (proposal 4.4 and 4.5)

Risks: model does not match the real vessel; interface not observable in config A; bad or frozen sensor data; cyber risk; alarm flood or distrust; no access to real data. Testing plan: unit tests (mass balance closure, geometry); model verification against DWSIM; Monte Carlo over at least 20 scenarios for T1; alarm tests for T2 and T3; integration and security tests (soft PLC, OPC UA write attempts rejected, network scan); evidence labelling (simulated, hardware-in-the-loop, or field; "This proposal contains only simulated results").

### 4.9 Standards mapping (proposal section 5)

Editions "checked against ISA and IEC publication listings in November 2026"; clause-level detail "stated cautiously".

| Standard | Design choice it drove | Verification evidence promised |
| --- | --- | --- |
| ISA-95 (ANSI/ISA-95.00.01-2025) | Twin at Level 3, reads Levels 0 to 2, sends only summaries to Level 4; tag names from the equipment hierarchy | Tag dictionary review; test that the Level 4 interface carries no raw control data and no write path exists |
| ISA/IEC 62443 (ISA-62443-3-2-2020, 3-3-2013, 2-1-2024) | Three zones, one read-only conduit, target security level SL 2 (team assumption), no inbound internet | Checklist against selected 3-3 requirements (SR 1.1, 3.1, 5.1); attempted OPC UA write rejected; port scan |
| ISA-101 (ANSI/ISA-101.01-2015) | Display hierarchy: Level 1 station overview, Level 2 separator, Level 3 trends with estimate bands, Level 4 diagnostics; grey background, colour only for abnormal states, estimates with distinct marker | Usability test (time to detect, error rate) and style-guide checklist |
| ISA-18.2 (ANSI/ISA-18.2-2016; IEC 62682:2022) | Rationalisation for every twin alarm: cause, consequence, operator action, time to respond, priority; advisory class separate from DCS alarms; on-delay and deadband | Simulated lead-time (T2) and false-alarm (T3) tests; alarm rate and chattering metrics |
| ISA-84 / IEC 61511 (ANSI/ISA-61511-1-2018; ISA-TR84.00.09-2024) | Twin is not a safety instrumented function, takes no risk-reduction credit; existing trips unchanged | Architecture review; test that stopping the twin has no effect on the simulated PLC or trips |
| ISA-88 | **Marked not applicable** (continuous process); only the idea of explicit operating modes is borrowed | Test that mode changes switch alarm sets (not built) |

### 4.10 Originality claims and benefits (proposal section 6)

Designed for the instruments a brownfield station already has; observability analysis as a design tool (existing instruments alone cannot track the interface when water cut changes, one DP transmitter makes it observable); hybrid model with honest uncertainty; standards built in. Future-ready from brownfield to greenfield: real analysers can replace soft sensors in the same EKF. "These benefits are expected, not measured." Pitch rule from 30 Nov: read-only and ISA-18.2 style alarms are normal good practice, not our unique selling point.

### 4.11 Promises made in the proposal that the final must keep

1. Live demo: "simulated surge on the dashboard, alarm, then what-if run of the operator's options" (proposal 6.3).
2. "Source code ... can be shared with the judges" (Appendix A).
3. Every result labelled simulated; no field data or partnership claimed.
4. The twin never writes to the PLC or the safety system.
5. Honest about configuration A: no interface tracking.

### 4.12 The one-minute video (Top 20 stage)

Script `/workspace/isa-video/SCRIPT.md`: 146 words, about 60 s, Goodness on camera, stock footage and animation in the middle. Key lines: "At older flow stations, the most dangerous problems are the ones the instruments never show." "Many older Nigerian stations separate oil, gas and water with only basic readings: pressure, temperature, total level, and flow." "SepTwin is a digital twin of that separator ... interface level, water carry-over, and gas blow-by risk. It warns the operator early, on a clear dashboard, and never writes to the plant." Files in `/workspace/isa-video/` include `SepTwin_Oni_Gilbert_ISA_Top20_Video.mp4`. Note the video says "many older Nigerian stations", consistent with the 30 Nov honesty rule.

---

## 5. Build 1: the first simulator (23 to 24 Nov 2026)

**Plain words.** The proposal's first simulation script is not on this computer, so on 23 Nov the team (the assistant, with the owner's approval of the design) rebuilt the simulator from the numbers in the proposal's Appendix A. It has two halves that are kept apart on purpose: a "plant" that acts like the real separator and hides the truth, and a "twin" that only sees noisy instrument readings, like a real control room would. Eight steps were built, each with tests, in about two days. This is the version the first demo video and rehearsal were made on.

Source for this whole section: `PLAN.md` (design plan, 23 Nov), `PROGRESS.md` (steps 1 to 8), code in `septwin/`, tests in `tests/`. `PLAN.md` states: "A first illustrative Python run was reported in the 10 November 2026 proposal. That source is not on this machine, so the demo is planned as a rebuild from the published design basis."

### 5.1 Step list with dates and results (from `PROGRESS.md`)

| Step | Done | What | Tests and numbers (simulated) |
| --- | --- | --- | --- |
| 1 | 23 Nov | Physics plant and local controllers (`septwin/params.py`, `physics.py`, `field/plant.py`, `controllers.py`, `inflow.py`, `station.py`) | 16 tests; quiet run holds setpoints; balance closure error below 1e-9 m3; the proposal surge crosses 2% water in oil at 2.03 h, peak about 14.3% |
| 2 | 23 Nov | Instruments and injected faults (`field/instruments.py`, `faults.py`, `scenarios.py`) | 10 tests; published tags only PT, TT, LT, three flows, two loop outputs, plus DPT (config B) or a 4-hourly sight glass (config A) |
| 3 | 23 Nov | EKF, residuals, ML layer (`twin/model.py`, `ekf.py`, `residuals.py`, `engine.py`, `ml.py`, `runner.py`, `training.py`) | 9 tests; surge interface RMS 0.049 m, max 0.134 m (seed 2); quiet RMS 0.038 m; stuck valve 0.059 m; config A RMS about 0.6 m on the surge; ML water-in-oil MAE 0.16 percentage points against physics 0.78 on validation |
| 4 | 23 Nov | Advisory alarm logic (`twin/alarms.py`) | 12 tests; quiet 0 advisories in 144 h; surge ADV-102 lead median 18.8 min; stuck valve 21.8 min |
| 5 | 23 Nov | Local demo screens (`septwin/demo/`: FastAPI plus one offline HTML page) | tests for scenario start, acknowledge leaves the plant unchanged, what-if fork is read-only |
| 6 | 24 Nov | Evaluation harness (`septwin/evaluate.py`, `scripts/evaluate.py`) | 5 tests; 72-run campaign (section 8.1) |
| 7 | 24 Nov | Trust-drift, stale-data outage, ML fallback | 8 tests; full suite 66 passed |
| 8 | 24 Nov | Rehearsal script and recorded fallback video (`demo/REHEARSAL.md`, `demo/septwin-fallback.mp4`, 3 min 43 s, 4.2 MB, recorded on the 24 Nov build) | n/a |

Tuning history recorded in `PROGRESS.md`: the inflow advisory chattered on every slug, fixed with a 10-minute boxcar average; the stuck-valve diagnosis toggled on the interface plateau, fixed with a latched deadband; the sluggish-valve stiction swing triggered the trend rule, fixed by keeping the 0.75 m base threshold and lowering it (0.66 m, 60-minute look-ahead) only when the dump valve has no authority.

### 5.2 Architecture: five layers, one step per second

1. **Station (the simulated plant)**: `septwin/field/`. Never imported by the twin (a test checks that `septwin.twin` imports nothing from `septwin.field`).
2. **Instruments**: noisy published tags only.
3. **Twin engine**: `septwin/twin/engine.py`, one call per measurement packet, read-only.
4. **Advisory engine**: `septwin/twin/alarms.py`.
5. **Dashboard**: `septwin/demo/` (FastAPI server, one HTML page, WebSocket updates, `http://127.0.0.1:8000`).

The only code that sees plant truth and twin output together is the scoring harness `septwin/runner.py`.

### 5.3 The plant model (technical detail; `septwin/field/plant.py`, `septwin/physics.py`, `septwin/params.py`)

Design basis (`VesselParams`; "Appendix A" values come from the proposal, the rest are team assumptions): diameter 2.4 m, length 7.5 m (vessel volume 33.93 m3), oil density 850 kg/m3, water density 1020 kg/m3, total level setpoint 1.4 m, interface setpoint 0.6 m, dump valve capacity 80 m3/h, time step 1 s; oil valve capacity 200 m3/h (assumed); pressure setpoint 1101.3 kPa (10 barg, assumed); downstream pressure 600 kPa; temperature 313.15 K; gas-oil ratio 50 standard m3 per m3 of inlet oil; gas valve coefficient 1.0e-4 kmol/s per kPa; healthy valve time constant 5 s. Normal inflow 100 m3/h at water cut 0.40.

**States** (explicit 1 s update, flows evaluated at the start of the step, so mass balance closes exactly): total liquid volume `V_L`, water volume `V_w`, gas moles `n`, and three valve positions (oil, water, gas).

**Geometry.** Liquid area in a horizontal cylinder of radius `r` at depth `h`: `A(h) = r^2 acos((r - h)/r) - (r - h) sqrt(2 r h - h^2)`; volume `V = L x A`. The inverse (volume to level) is a safeguarded Newton iteration. Surface width `w(h) = 2 sqrt(2 r h - h^2)`.

**Balances.**

- `dV_L/dt = Q_in - Q_oil - Q_w - Q_lco` (`Q_lco` is liquid carried into the gas line).
- Water leaving: `water_out = Q_w (1 - oiw) + wio (Q_oil + Q_lco)`, where `wio` is water fraction in the oil outlet and `oiw` is oil fraction in the water outlet. `dV_w/dt = WC x Q_in - water_out`.
- Gas: `dn/dt = n_in - n_out - n_bb`, with `n_in = GOR x gor_factor x Q_in (1 - WC) / 3600 / 23.64` kmol/s, pressure `p = n R T / (V_vessel - V_L)` (ideal gas, R = 8.314 kPa m3/(kmol K)), `n_out = Cg x u_gas x sqrt(p (p - 600))`, and `n_bb` the blow-by gas.
- Oil valve flow `Q_oil = u_oil x 200 / 3600`, water `Q_w = u_water x 80 / 3600` (set to zero if `V_w < 0.05` m3; oil line set to zero if `V_L - V_w < 0.05`).
- The water line carries its oil (added 1 Dec, commit `333d155`): the oil carried by the water line is removed from the oil inventory, so in steady state the oil-line flow drops by the same amount.
- Cumulative totals are kept to prove closure (`balance_errors()`).

**Separation quality (assumed correlations; not from a real vessel).**

- Stokes terminal velocity `v = g d^2 |delta rho| / (18 mu)` with droplet sizes 300 micrometres (water in oil, oil viscosity 5e-3 Pa s) and 200 micrometres (oil in water, water viscosity 7e-4 Pa s).
- Settling factor against residence time: `settle_o = clip(((h_L - h_I) / v_o) / t_res_o, 0.2, 5)` with `t_res_o = (V_L - V_w) / Q_oil`; same form for the water side.
- Water in oil (carry-over index): `wio = min(co_base x settle + co_max x logistic(h_e, co_h50 - 0.15 foam, co_width), 0.9)` with `co_base = 0.002`, `co_max = 0.5`, `co_h50 = 1.10 m`, `co_width = 0.035 m`. The logistic function is `1 / (1 + exp(-(x - x50)/width))`. In the plant the settling factor is multiplied by `(1 + 4 foam)`. The 2% water-in-oil limit (assumed, for testing only) corresponds to an interface height of **0.985 m** (1% at 0.956 m). The proposal said carry-over rises sharply "as the interface approaches 1.05 m"; in the model `wio` is already 9.9% at 1.05 m.
- Oil in water (carry-under index): `oiw = min(cu_base x settle + 0.3 logistic(-h_w, -0.20, 0.03), 0.9)`, `cu_base = 0.0005`.
- Gas blow-by index `logistic(-h_L, -0.45, 0.04)`, blow-by gas up to 0.05 kmol/s; liquid carried into the gas line `logistic(h_L, 2.05, 0.04) x 20 m3/h + 3 m3/h x foam`.

**Differential-pressure physics.** `DP = g (rho_w h_I + rho_o (h_L - h_I))` (gas pressure cancels because both nozzles see the same gas). Sensitivity to the interface: `g (rho_w - rho_o) = 9.81 x 170 = 1667.7 Pa per metre`. At the setpoints (h_L = 1.4 m, h_I = 0.6 m) DP = 12,674.5 Pa. DP noise of 30 Pa therefore corresponds to about 1.8 cm of interface. The twin cannot know water density exactly; it is deliberately given 1010 kg/m3 against the true 1020 kg/m3 (robustness test from the proposal), so there is a small steady offset, and the uncertainty band includes a 10 kg/m3 density uncertainty: `band = 2 sqrt(P_II + (h_I x 10/170)^2)`.

**Local controllers** (`field/controllers.py`; the plant's own loops, not the twin): total level PI on the oil valve (LIC-101, gain 2.0 valve fraction per metre, integral time 600 s); local interface PI on the water dump valve (LIC-102, gain 3.0, integral time 900 s; pneumatic, not transmitted in the original assumption); pressure PI on the gas valve (PIC-101, gain 0.005 per kPa, integral time 300 s). Positional PI with conditional-integration anti-windup. Valves are first-order lags (5 s); "sluggish" mode uses a 300 s lag (fault parameter 600 s) with stiction; "stuck" freezes the position.

**Inflow** (`field/inflow.py`): base 100 m3/h and water cut 0.40, plus Ornstein-Uhlenbeck wander in normal operation (flow standard deviation 3 m3/h, time constant 600 s; water cut standard deviation 0.01, time constant 7200 s); events: `InflowStep` (change flow and/or water cut for a window with 60 s ramps) and `Slugging` (half-sine slugs of 60 m3/h for 240 s every 1200 s by default).

### 5.4 Tags (what is published and what is hidden)

Published to the twin each second (`field/instruments.py`): **PT-101** vessel pressure (noise 2 kPa), **TT-101** temperature (0.2 K), **LT-101** total level (noise 0.01 m; foam adds +0.15 m offset and triples the noise), **FT-101G** gas flow (2% noise; foam raises noise), **FT-101O** oil-line flow (2%), **FT-101W** water-line flow (2%), **LIC-101.OP** oil valve controller output, **PIC-101.OP** gas valve controller output, **LIC-102.OP** local interface controller output (added to the published list on 1 Dec, commit `7f4939f`), **DPT-101** differential pressure (config B, noise 30 Pa), **LG-101** operator-entered sight-glass or try-cock reading of the interface (optional; noise 0.05 m), **WELL-SEL** well selection status (only when a well switch is "announced").

Never published: interface level, inlet flow, inlet water cut, water in oil, oil in water, true level without noise.

Tag status rules (`twin/residuals.py::DataQuality`): a tag is "stale" if its timestamp is more than 5 s old, "flatline" if a noisy tag repeats the identical value 15 samples in a row, "bad" if its quality is bad; LG-101 is "manual".

### 5.5 Noise and fault injection

Faults (`field/faults.py`, scenario set in `scenarios.py`): sensor bias or linear drift on any tag (`SensorDrift`), published-values freeze (`SensorFreeze`, local loops keep running), dump valve stuck, dump valve sluggish with stiction, foaming (ramp over 1200 s; shifts effective carry-over height by 0.15 m x foam, multiplies base carry-over, adds liquid to the gas line, raises LT-101 by 0.15 m), slugging, emulsion band (section 6.4), gas-oil ratio change (section 6.6), and DPT-101 slow drift (section 6.8). The declared scenario list (`septwin/scenarios.py`, duration in hours): surge (6), stuck_dump_valve (4), sluggish_dump_valve (4), foaming (4), slugging (4), level_drift (LT-101 +0.10 m/h from 1 h, 4), dp_drift (DPT-101 +300 Pa/h from 1 h, 4), dp_zero_shift (+124 Pa step at 1 h, 4), outage (all tags freeze 20 min at 1 h, 3), trust_drift (three false inflow spikes then a real surge at 2.5 h, 7), emulsion, emulsion_displacer, emulsion_thin, gor_step (+15%), gor_ramp (+20% over 2 h), gor_step_down (-15%), well_switch, well_switch_silent, dp_drift_slow (+30 Pa/h for 24 h), dp_drift_with_checks, plus quiet running (24 h). The proposal surge scenario: at 1.5 h inflow +50 m3/h and water cut to 0.60 for 1.5 h.

### 5.6 The twin in Build 1 (EKF, residuals, soft sensors, ML)

Details of the current estimator are in section 5.7; Build 1 had only four states `[h_L, h_I, Q_in, WC]`, measurements LT-101 and DPT-101, the 15-minute smoothed innovation residuals as model health check, and the ML regressors. The Dec 1 rounds added the bias states and monitors.

### 5.7 Current estimator, residuals and machine-learning layer (technical detail; `septwin/twin/ekf.py`, `residuals.py`, `ml.py`, `engine.py`)

**Extended Kalman filter (EKF).** State vector `x = [h_L, h_I, Q_in, WC, b_LT, b_DP, k_g]`: total level (m), interface level (m), inlet flow (m3/h), inlet water cut, LT-101 offset (m), DPT-101 zero offset (Pa), relative gas-oil ratio correction. Model (Euler, dt = 1 s), inputs are the measured oil-line and water-line flows `q_o`, `q_w`:

- `dh_L/dt = (Q_in - q_o - q_w) / 3600 / A_L`, with `A_L = L x max(w(h_L), 0.3)` (surface area).
- `dh_I/dt = (WC x Q_in - q_w - c(h_I) x q_o) / 3600 / A_I`, with `c(h_I)` the carry-over correlation evaluated with the twin's own parameters.
- `Q_in` and `WC` are random walks; `b_LT`, `b_DP`, `k_g` random walks with tuned noise.

Process noise (diagonal): `1e-8` on the two levels, `(0.25 m3/h)^2` per sqrt-second on `Q_in`, `(3e-4)^2` on `WC` (zero in configuration A, where WC is held at the last well test, 0.40), `b_LT` random walk 0 outside foam windows, `b_DP` random walk 0.02 Pa/sqrt(s), `k_g` random walk 2e-5 per sqrt-second. Jacobian by finite differences; measurement updates are sequential scalar updates in Joseph form; the interface variance is capped at `0.5^2`; states are clipped to physical limits.

Measurements and their error models: **LT-101**: `h_L + b_LT`, R = `0.01^2`, scaled up by the foam jitter ratio squared when foam is suspected; **DPT-101**: `g(rho_w h_I + rho_o (h_L - h_I)) + b_DP`, R = `30^2` (Pa); **FT-101G**: `k_g x GOR x Q_in x (1 - WC)`, with a wide 5% one-sigma error (assumption: gas-oil ratio known to 5%); **LG-101**: `h_I`, R = `0.05^2` (config A updates the EKF directly; config B uses the check logic in section 6.7).

Why the interface is observable in config B: DP gives `g rho_o h_L + g (rho_w - rho_o) h_I`; LT-101 gives `h_L`; so DP minus the oil column gives `h_I` directly (1667.7 Pa per metre). In configuration A nothing in the instrument set responds to an interface change when WC moves, so the filter cannot tell a water-cut rise from nothing (proposal finding).

**Initial estimate:** `h_I = (DP/g - rho_o x LT) / (rho_w - rho_o)`.

**Time to limit:** interface rate (2-minute smoothed model rate) gives `ttl = (h_lim - h_I) / rate`, with `h_lim = 0.985 m` (2% water in oil). A second projection assumes the dump valve stays at its 80 m3/h capacity.

**Residual health check.** Normalised innovations (measurement minus prediction, divided by expected spread) of LT-101 and DPT-101 are smoothed with a 900 s exponential average. If the absolute smoothed value exceeds 1.0, ADV-106 (low confidence) is raised and model-based advisories are withheld. Other reasons for low confidence: stale, flatline or bad tags; estimate pinned at a physical limit (WC at 0 or 0.98, interface at 0.02 m).

**Soft sensors (the hidden variables the twin reports):** interface level with a 2-sigma band; inlet flow; inlet water cut; water in oil (physics correlation or ML); oil in water (physics, ML or the carry-under monitor); blow-by index; LT-101 offset; DPT-101 zero offset; emulsion band thickness; oil carry-under flow; gas-oil ratio correction.

**Machine-learning layer.** `HistGradientBoostingRegressor` (300 iterations, learning rate 0.08, 31 leaves, L2 1e-3), one for water in oil and one for oil in water, predicting log10 of the fraction (floor 1e-4) from 12 features: estimated interface, estimated total level, estimated inlet flow, estimated water cut, measured oil flow, measured water flow, interface rate per hour, interface standard deviation, LT-101 residual, DPT-101 residual, LT noise ratio, gas-consistency residual. Trained on 40 randomly generated simulated runs and validated on 12 different ones (`septwin/training.py`, `scripts/train_ml.py`, about 85 s). A regressor is used only if its validation mean absolute error beats the physics correlation. Current `models/carryover_meta.json`: water in oil ML 0.178 percentage points against physics 0.305; oil in water ML 0.0002 against physics 0.045 (**but zero validation samples exceeded 2%**, so that selection says little). The ML value is evaluated every 10 s and is used only when confidence is "normal"; when confidence is low the physics correlation is used and the ML number is still logged. **ML is trained only on simulated data from the same plant model.**

### 5.8 Alarm engine (ISA-18.2 style)

States follow ISA-18.2: NORMAL, UNACK, ACKED, RTN_UNACK (returned to normal, unacknowledged), SHELVED (operator "Hold", 30 min on screen), SUPPRESSED (designed suppression, or operator "Dismiss" until return to normal). Each advisory has a rationalisation record: title, priority, consequence, operator action, maximum response time, on-delay, off-delay, whether it is model-based (withheld when twin confidence is low), whether it needs the interface (config B), and, since 1 Dec, a minimum on-time (latch) against chatter. Operator actions only change the advisory's own state and are logged; there is no write path. The full list is in section 6.1. **Consequential alarm grouping (built 3 Dec 2026, ISA-18.2 logical suppression, EEMUA 191 section 6.3.2 style):** while ADV-102 (water carry-over predicted, high) is active (UNACK or ACKED), ADV-101 (interface high), ADV-103 (dump valve at limit) and ADV-105 (inflow surge) that are also active are shown *under* ADV-102 as related conditions of one root problem, instead of as separate top-level items. The rationalisation record of ADV-101, 103 and 105 carries `consequential_of = ADV-102`; each shown advisory carries `grouped_under` and ADV-102 carries `related` (only the active ones). The grouped advisories are still evaluated, raised and logged with their own timestamps, and become top level again if ADV-102 clears while they stay active; ones active before ADV-102 fires are grouped as soon as it is active. It is presentation only: no raise time or event changed. The banner and the Overview table show one ADV-102 item with "Related: ADV-101, ADV-103, ADV-105" and the Why it flagged screen lists them as related conditions of the same root problem. Environment variable `SEPTWIN_ALARM_GROUPING=0` turns it off (default on). ADV-108/ADV-109 suppression is unchanged. Tests: `tests/test_alarm_grouping.py` (grouping, ungrouping, raise times unchanged, no plant write). Demo run (Inflow surge, seed 2) re-measured after the change: ADV-102 01:34:55, ADV-103 01:35:58, ADV-105 01:37:26, ADV-101 01:42:47, true 2% at 01:55:10, identical to before. Still all simulated; not tested with real operators.

### 5.9 Dashboard screens (`septwin/demo/static/index.html`, one offline HTML page, laid out for 1920 x 1080, "SIMULATED" tag always on screen)

1. **Overview (Level 1)**: six measured faceplates, vessel picture, the twin's hidden estimates, table of active advisories.
2. **Separator (Level 2)**: side-on vessel, estimated interface with band, measured and estimated tags (marked EST), valve positions as indicators.
3. **Trends (Level 3)**: measured level against estimated interface, water in oil against the 2% limit, blow-by index, flows.
4. **Why it flagged**: cause, consequence, operator action, time to limit, residual chart; Acknowledge, Hold (30 min), Dismiss.
5. **What-if**: forks a deep copy of the simulated plant and twin and compares "do nothing", "choke inflow 20%" and "lower interface setpoint to 0.45 m" over a 3-hour horizon (5 s step): peak interface, minutes above 2% water in oil, minutes with the dump valve at limit, peak water in oil. The live session is not written (test `tests/test_step5_demo.py`).
6. **Diagnostics (Level 4)**: tag ages and status (including LIC-102.OP, and LG-101 or WELL-SEL when published), confidence, residuals, configuration; advisory set ADV-101 to ADV-110; low confidence withholds model-based advisories (ADV-101, ADV-102, ADV-108, ADV-109) and raises ADV-106; "Physics correlation (ML degraded)" when the ML layer has fallen back. A **Grafana view** button (not on the required 5-minute click path) opens the live Grafana dashboard if http://127.0.0.1:3000/api/health is good, otherwise starts the optional InfluxDB plus Grafana stack in the background and, if that fails or takes more than about 90 s, shows `results/grafana_dashboard.png` labelled as a saved view (not live). The demo session copies points into InfluxDB once that store is up (`septwin/addons/grafana/control.py`).

The demo dropdown holds nine scenarios (`septwin/demo/session.py`): Quiet operation, Inflow surge (default, seed 2), Stuck dump valve, Foaming, LT drift, DP drift, Slugging, Comms freeze, Trust drift then surge. Speeds 1x, 10x, 60x (default 60x). The newer scenarios (emulsion, gas-oil ratio, well switch, sight-glass checks) exist in the evaluation harness but are **not** in the demo dropdown. Per-visitor sessions with a cap of 20 live sessions and a 15 minute idle expiry (commit `998503b`). The API (`septwin/demo/app.py`): `/api/scenarios`, `/api/state`, `/api/session`, start, pause, reset, speed, step; `/api/alarms/{id}/acknowledge|hold|dismiss`; `/api/what-if`; WebSocket `/ws`.

### 5.10 Tools and libraries

Python 3.13 (`.python-version`); `requirements.txt`: numpy, scipy, scikit-learn, joblib, pytest, fastapi, uvicorn, httpx, websockets, matplotlib. The scripts use pandas and pyarrow for the real data checks (installed in the local virtual environment; not listed in `requirements.txt`: **UNCERTAIN whether a clean install runs the data scripts**; the demo does not need them). Design files in `design/` (mockup.html and PNGs). A Render Blueprint `render.yaml` is prepared (free plan, Frankfurt); see contradiction C9.

### 5.11 The rehearsal script and fallback (`demo/REHEARSAL.md`)

A timed 3 to 5 minute run: Overview then Separator (plant as the operator sees it, 0:00 to 0:45), start at 60x and run into the surge (0:45 to 1:30), ADV-102 raises and Why it flagged and Trends (1:30 to 2:30), Acknowledge and the what-if (2:30 to 4:00), optional Comms freeze diagnostics (4:00 to 4:45). Pre-show: advance to plant time 01:20:00 with a `curl` to `/api/session/step`. On seed 2 of the surge (24 Nov build): surge begins 01:30:00, dump valve at capacity about 01:34, ADV-102 about 01:39, water in oil crosses 2% about 01:55 (about 16 minutes of lead). **These times were measured on the 24 Nov build and have not been re-verified after the 1 Dec upgrades (UNCERTAIN; re-run before relying on the script or the recorded fallback video).** The ISA format is now 3 min talk, 5 min demo and 2 min Q&A, so the 4 to 5 minute rehearsal run fits the 5 minute demo slot, with the talk separate.

---

## 6. Upgrades since Build 1 (1 Dec 2026, rounds 1 to 4, and the ADV-110 tuning)

**Plain words.** After the first build worked, we stress-tested it against things that really go wrong and against real public data, found weaknesses, and fixed what could be fixed. We also wrote down what could not be fixed. The main weaknesses found: foam on the level sensor fooled the twin; a slow drift in the pressure-difference sensor looks exactly like a real rise in water; a thick emulsion layer or a change in the gas-oil ratio can look like a leak of oil into the water line; and the first alarm settings could repeat or chatter. Each upgrade round below states what was changed, why, and what the numbers did. Source for all of section 6: `results/findings-dec1.md` and the git log (hashes given).

### 6.1 The ten advisories (ADV-101 to ADV-110), as coded now (`septwin/twin/alarms.py`)

"On" and "off" are on-delay and off-delay in seconds. "Model-based" advisories are withheld while ADV-106 (low confidence) is active. "Needs DP" means configuration B only. Since 3 Dec, ADV-101, ADV-103 and ADV-105 are consequential to ADV-102 (rationalisation field `consequential_of`) and are shown grouped under it while it is active (section 5.8). Every advisory has a recorded cause, consequence, operator action and maximum response time, and none writes to the plant.

| ID | Title | Priority | What it detects and the logic | Thresholds (set / clear) | On / off, minimum latch | Flags |
| --- | --- | --- | --- | --- | --- | --- |
| ADV-101 | Estimated interface high | Medium | Estimated interface above a level that leaves less settling time. Action: check dump valve and FT-101W; confirm with sight glass or grab sample. Max response 30 min. | h_I above 0.85 m / clear below 0.80 m | 60 / 30 | model-based, needs DP |
| ADV-102 | Water carry-over predicted | High | Either (a) the trend rule: interface above 0.75 m (clear 0.72 m) and projected time to the 2% water-in-oil limit under 35 min (clear 50 min); or (b) the selected water-in-oil estimate above 1% (clear 0.7%). When the dump valve has no authority left (water flow at capacity, or "stuck" diagnosis), the rule looks further ahead: 25 min more, and the 0.75 m trigger drops by 0.09 m to 0.66 m, and the projection uses the dump-at-capacity rate. The cause text names the likely cause: dump valve at capacity, dump valve stuck or DPT-101 drifting, "dump loop NOT opening so DPT-101 is drifting or the local interface transmitter reads low" (when the valve follows its controller and still the interface looks high), or inlet water cut or inflow rising. Max response 15 min. | see left | 60 / 60 | model-based, needs DP |
| ADV-103 | Water dump valve at limit or not responding | Medium | Any of: water flow at 95% of dump capacity (clear 90%); the old "stuck" heuristic (interface above 0.75 m and rising while the smoothed water flow stays below 85% of capacity and has risen under 2 m3/h in 10 min; held while above 0.70 m); or the dump-valve check (section 6.6): FT-101W differs from what LIC-102.OP asks by over 10% of capacity for 5 min. The stuck heuristic is switched off whenever the valve is seen to follow LIC-102.OP. Max response 20 min. | 95% / 90% of 80 m3/h | 120 / 900 | not model-based |
| ADV-104 | Gas blow-by risk | High | Total level falling toward the oil outlet. Max response 5 min. | h_L below 0.70 m / clear above 0.75 m | 30 / 30 | not model-based |
| ADV-105 | Inflow surge | Low | 10 min boxcar average of the estimated inflow above normal about 100 m3/h. | 125 / 118 m3/h | 60 / 300 | not model-based |
| ADV-106 | Twin estimates low confidence | Low | Stale, flatline or bad tags; LT-101 or DPT-101 smoothed residual beyond 1.0; estimate pinned at a physical limit. Withholds the model-based advisories ("designed suppression"). | n/a | 10 / 60 | none |
| ADV-107 | LT-101 reading offset (foam or transmitter drift) | Medium | The EKF's LT-101 offset state is more than 5 cm. Tells the operator the real level is lower than displayed and blow-by margin is smaller than the screen suggests. Says whether LT-101 scatter is high (foam likely) or normal (drift or slow foam). | 0.05 m / 0.03 m | 120 / 300 | needs DP |
| ADV-108 | Emulsion band suspected | Medium | The DP-based interface sits below its learned normal position while the dump loop is in control (section 6.4). Only evaluated when no other process advisory was active in the last 30 min, residuals are below 0.25, and no operator interface check in the last hour. States the band thickness for water fractions 0.5 to 0.8 and names a DPT-101 zero shift or denser water as alternatives. | delta 0.04 m / 0.025 m | 600 / 600 | model-based, needs DP |
| ADV-109 | Oil leaving with the produced water (carry-under) suspected | Medium | Oil-line flow is short of what the gas meter implies at steady level (section 6.5). Not annunciated if ADV-108 is active (same root cause), if foam is suspected, if a gas-oil ratio change was just detected, or if the water line does not confirm. | 5% oil in water / 2% | 600 / 1800, min latch 3600 | model-based, needs DP |
| ADV-110 | Interface check requested (sight glass or try-cocks) | Low | The DP-based interface and the local loop disagree: ask the operator to read the sight glass or try-cocks and enter it as LG-101 (section 6.7). This is a request, not a process alarm. | gap 10 cm / 6 cm, plus conditions in 6.9 | 1800 / 1800, min latch 3600 | needs DP |

Priority meaning: high needs a response within minutes, medium within the stated response time, low is an information request.

### 6.2 Round 1 (1 Dec, to about 11:12): foam fix, bias states, and a sensitivity check that overturned the first result (commit `cd9f1c5`)

**Plain words.** Foam makes the level sensor read about 15 cm too high without the liquid actually rising. The old twin trusted that sensor, so it concluded the interface was far lower than it was (a 0.52 m error, the worst case in the first campaign). We taught the twin to keep a running correction for the level sensor and to use the gas meter as a cross-check. Then we tested what happens if the assumed gas-oil ratio is only 5% wrong, and the first fix collapsed; so we added a slowly learned correction for that too.

**Technical detail.** Cause: the EKF trusted LT-101, put the level 0.15 m too high, and to keep DP consistent pushed the interface down by about `850/170 x 0.15 = 0.75 m` until it hit the 0.02 m clip. Changes (`septwin/twin/ekf.py`, `engine.py`): LT-101 offset state `b_LT` and a DPT-101 offset state `b_DP`; FT-101G used as a measurement of `GOR x Q_in x (1 - WC)` with a 5% one-sigma error (assumption: gas-oil ratio known to 5%); a foam detector based on LT-101 sample-to-sample scatter (v1: more than 1.8 times design noise) opens bias learning for 20 min then holds it; new ADV-107. ML layer retrained on the new twin.

First result (6 seeds, config B): foaming interface RMS 0.519 to 0.046 m, level drift 0.460 to 0.061 m, DP drift 300 Pa/h 0.331 to 0.093 m, but only because the filter was told the gas-oil ratio exactly.

Sensitivity check (later the same morning; `scratch/gor_sweep*.log`): when the twin was told 47.5 instead of the true 50 (5% error), the first fix **collapsed** (quiet RMS 0.41 m, surge 0.29 m, foaming 0.33 m; 3 seeds). Without the gas meter: surge 0.22, foaming 0.29, level drift 0.46. Final design: add the learned gas-oil ratio correction state `k_g` (held during foam) and set the LT-101 bias random walk outside foam windows to zero, so LT-101 drift is no longer tracked (it falls back to the low-confidence flag, as in the old build). With a 5% gas-oil ratio error (3 seeds): quiet 0.040, surge 0.027, stuck valve 0.021, foaming 0.098, level drift 0.463 (low confidence 48% of the time), slugging 0.060.

Final round 1 campaign (6 seeds, 72 runs, config B): quiet RMS 0.056 m (worse than 0.038, still under 0.08), surge 0.031, stuck 0.028, sluggish 0.032, foaming 0.106, slugging 0.070 (worse), level drift 0.461 (not fixed; flagged low confidence), DP drift 0.250, outage 0.051 (worse); quiet plus hazard mean RMS 0.048 to 0.038 m, worst max 0.138 to 0.102 m; false advisories 0 in 144 quiet hours; ADV-102 12 of 12 before the limit, median lead 20.6 to 23.3 min; ML water-in-oil MAE 0.496 to 0.132 pp. Known side effect: DP drift still raises false ADV-101 and ADV-102 (6 of 9 raises).

**DP drift physics check** (findings section 7, figures read from the cited Emerson datasheet by the research worker; not re-read for this file): Rosemount 3051C long-term stability plus or minus 0.2% of upper range limit over 10 years; 3051L plus or minus 0.1% per year; range 2 upper range limit 250 inches of water (62.16 kPa). 0.2% of 62.16 kPa is 124 Pa, which is `124 / (9.81 x 170) = 0.074 m` of interface error over 10 years. The simulated `dp_drift` (300 Pa/h) is far faster than datasheet stability; it is a stress test. The proposal-style `dp_zero_shift` scenario steps +124 Pa.

**Datasheet accuracies the research worker verified** (findings 6b): Rosemount 5300 guided wave radar plus or minus 3 mm reference accuracy; Tracerco Profiler plus or minus 1% typical, 30 mm resolution; pressure-based regression on a laboratory separator (Arvoh et al. 2013, doi 10.1016/j.seppur.2013.01.045) RMSEP 17.7 mm oil-water, 14.5 mm gas-liquid; Kalman filter with hypothesis test on a small laboratory tank under 2 to 3.5% error, 3.3% false alarms (doi 10.55981/jet.682). Not found: Drexelbrook admittance accuracy; a field figure for electrical tomography.

### 6.3 Round 2 (1 Dec, about 12:22 to 13:12, commit `381e2f4`): foam detector tested on real data, emulsion band monitor

**Plain words.** The foam detector was tried on real laboratory rig level recordings with no foam at all. It cried foam constantly. So we made it learn what "normal wobble" looks like for each signal, wait before deciding, and ignore wobble that follows a change in inlet flow. That cut false alarms but made it blind most of the time on those rigs, so the real-data foam problem was reduced, not solved. We also added a new advisory for an emulsion layer (a thick "rag" between the oil and water).

**Technical detail.**

- Foam detector v2 (`septwin/twin/foam.py`): baseline scatter learned from the signal itself (a slow average, updated only while the signal looks normal); the short-term scatter (120 s average of `d^2/2`) must stay above 1.8 times baseline (clear 1.4) for 300 s before foam is suspected; a rise that follows an inlet flow change over 10% (2-min average versus 20-min average of FT-101G, excuse window 1800 s) is excused and the baseline re-learned fast; warm-up 600 s; floor 0.01 m; maximum step 0.2 m. Real finding that drove it: level scatter rises 10 to 50 times when inlet water or air rates are raised, so scatter alone cannot tell foam from flow-driven waves (Cranfield PRONTO day 4: step standard deviation 0.008% to 0.50%).
- Result on real no-foam data (`scripts/real_data_check.py`, section 7.2): v1 flagged 18.6% of the time, 48.6 triggers per day (all false); v2 5.4% of the time, 2.5 triggers per day, **but excused (blind) 70.2% of the time**. So "48.6 to 2.5 per day" is true and is not the whole story.
- Emulsion band model in the plant (`field/faults.py::Emulsion`): a dense-packed zone of thickness `L(t)` grows first-order to `l_max` (time constant 2400 s, `l_max` 0.35 m by default) after demulsifier is lost, water fraction `phi` rises from 0.55 to 0.75 as it packs. Basis: coalescence rate proportional to layer volume (Khatri et al. 2011, Colloids and Surfaces A 384:630) and dense-packed-zone data (Zlobin et al. 2026, zenodo.org/records/18781329). Mass-equivalent interface `h_I` is what DP sees; free-water top `h_w = h_I - phi L`; emulsion top `h_e = h_I + (1 - phi) L`. The local interface sensor feeding the dump controller reads either the band top ("top", like guided wave radar often does) or the mass-weighted position ("mass", like a displacer). All parameters are assumptions.
- Emulsion monitor (`septwin/twin/emulsion.py`): if the local loop holds the band top at setpoint, DP puts the mass-equivalent interface below setpoint by `(1 - phi) L`, so `L_hat = delta / (1 - phi_assumed)` with `phi_assumed = 0.65` (range 0.5 to 0.8). The "normal position" is learned (10-minute average, 4-hour baseline time constant, 30-minute warm-up) only while the dump loop is in control (water flow between 5% and 90% of capacity, interface rate under 0.005 m/min); relearned after a real upset or an operator re-zero.
- ADV-108 added. Round 2 sweep (90 runs): emulsion (band-top sensor) 6 of 6 detected, median 1.59 h (band starts 1.0 h), band 0.21 m at alarm; thin 4 cm band 0 alarms; **displacer-type sensor 0 of 6 detected while true oil in water reached 26%: not solved at this stage**; false ADV-108 2 of 54 non-emulsion runs (both stuck dump valve). Twin oil-in-water error in emulsion runs 2.2 pp. Pushed to GitHub as `998503b..9f8046b`.

### 6.4 Round 3 (1 Dec, about 13:44 to 14:35, commits `a7cba8d`, `ffc4ae8`, `333d155`, `95464db`, `8879e98`)

1. **Foam detector v3 experiment on held-out real data** (`scripts/foam_scatter_model.py`, `results/foam_model_real.md`): an expected-scatter model learned by gradient boosting from inlet air and water levels, their changes and fluctuation, separator pressure noise and valve noise; train and test split by series, thresholds chosen out-of-sample. On 20 held-out real no-foam series (42.8 h): v2 flagged 11.0%, 5.05 false triggers/day, blind 54.7%; v3 7.0%, 1.68 false triggers/day, blind 7.8%. Semi-synthetic foam (simulated signature added to real series): v2 detected 6 of 21, v3 8 of 21. Honest reading from the findings: normal scatter on these rigs varies 4 to 5 times, so a 4 times foam rise cannot be separated reliably by scatter alone. **v3 is a research experiment and is not wired into the twin.** First attempt with in-sample thresholds gave 21 of 21 but 10 false triggers per day on held-out data and was discarded as overfitting.
2. **Second foam evidence "path B"** (in `engine.py::_lt_dp_update`, simulation only because real Cranfield rigs have no DP on the same vessel): LT-101 is compared with the liquid level implied by DPT-101 with the interface taken at its setpoint while the dump loop is in control. Foam lifts LT-101 but adds almost no weight, so the gap opens. Foam is confirmed when the gap exceeds 0.05 m for 300 s and LT-101 sample-to-sample scatter exceeds 1.4 times its own baseline (baseline learned only while LT and DP agree). A drifting LT-101 opens the gap without scatter: not foam. Worst-case test with the scatter path forced "excused" all the time (2 seeds): foaming flagged 0% before, 73% with path B; interface RMS 0.514 to 0.116 m; quiet, level drift and surge 0% flagged.
3. **Oil carry-under monitor and ADV-109** (`septwin/twin/carryunder.py`): a thick emulsion at the water outlet sends oil out through the water line, which a displacer sensor and the DP cell cannot see. But that oil no longer leaves through the oil line while the gas meter still reflects the oil coming in. At steady level: `oil in = FT-101G / GOR`; `oil out = FT-101O x (1 - wio) + FT-101W x oiw`. The ratio `r = oil-line flow / gas` is learned during normal running (10-minute smoothing; warm-up 1 h; then 6-hour time constant) and frozen while carry-under is suspected; then `carry-under = r0 x gas - FT-101O x (1 - wio)` and `oiw = carry-under / FT-101W`. Gated: no foam, steady total level, steady inlet and dump flows, twin confidence normal. Works with any interface sensor. Also needed a plant fix (the water line now carries its oil) so the monitor has a real signal.
4. **The thin 4 cm band is physics, not fixable with DP**: the DP cell sees a mass-equivalent shift of `(1 - 0.75) x 4 cm = 1 cm = 170 kg/m3 x 9.81 x 0.01 m = 17 Pa`, below Rosemount 3051 installed total performance of 0.14% of span (about 35 Pa on a 25 kPa span; datasheet figures as read by the research worker). The flow balance does not see it either. A guided wave radar that reports both emulsion top and water interface would be the extra instrument; Emerson's stated minimum separable top layer is 25 mm, so even then a 4 cm band is at the edge. Honest answer: a 4 cm band is also of little process consequence.
5. **Round 3 sweep (90 runs, `results/evaluation_round3_dec1.md`)**: displacer emulsion detected 6 of 6 by ADV-109, median 2.55 h (band starts 1.0 h); oil-in-water error 13.36 to 1.11 pp (truth up to 25.9%); band-top emulsion oil-in-water error 2.2 to 1.24 pp; false ADV-109 0 in 54 non-emulsion runs; ADV-102 12 of 12, median 23.2 min; quiet 0 in 144 h. Worse: ADV-109 chattered in the band-top case (11 raises in 6 runs) and ML water-in-oil error rose to 0.118 until the ML layer was retrained on the corrected plant (`8879e98`), giving 0.105 pp.

### 6.5 Round 4 (1 Dec, started 16:51, to 20:52): gas-oil ratio change, well switches, anti-chatter, dump valve check (commits `1ebffbd`, `a21b502`, `dd674eb`, `5edecac`, `0a6c88e`, `9a7d4fb`, `9de37d5`, `37443af`, `7f4939f`, `b31f759`, `7c36e90`)

**Plain words.** Two real things look like a leak to the gas-and-oil flow meters: a well switch that changes how much gas comes with the oil, and a valve that is not doing what its controller asks. We made the twin tell them apart from real carry-under and from a real stuck valve, and we stopped the alarms repeating themselves.

**Technical detail.**

- **Before the fix** (2 seeds): a gas-oil ratio step (+15%) and ramp (+20% over 2 h) raised false ADV-109 in 2 of 2 runs each; a step down (-15%) raised a false chain ADV-102, ADV-103, ADV-101 and ADV-107 (the twin read less gas as less oil coming in).
- **Gas-oil ratio change detector** (`engine.py::_gor_check`): two paths. Fast: the gas-to-oil-line ratio jumps by more than 10% over 2 minutes (2-minute versus 30-minute averages) with liquid total within 15% and level steady. Slow: gas moves more than 5% against its 60-minute average more than the oil line does, for 15 minutes (10-minute versus 60-minute averages). Both gated on steady level (rate under 0.005 m/min) and no liquid swing over 15%, no foam, run time over 30 to 60 minutes. When it fires: reopen the EKF gas-oil correction state (sigma 0.2), re-learn the carry-under ratio, hold ADV-109 and the carry-over trend for 60 min, minimum 30 min between firings. First version fired 7 to 14 times per run on surges and slugs and was made robust (findings "Round 4 progress 2").
- **Water-line consistency**: real carry-under moves flow from the oil line to the water line; a gas-oil ratio change moves only the gas. ADV-109 requires the water-line excess to be at least half the gas-balance carry-under.
- **Well switch**: scenarios `well_switch` (announced by a `WELL-SEL` tag: GOR -15%, inflow to 90 m3/h, water cut 0.40 to 0.45) and `well_switch_silent` (same, not announced). Announced switch: the tag change triggers the same reopen and hold. Before: false ADV-102 and ADV-103 chains in 3 of 3 runs; after: 0 of 3 and 0 of 3.
- **Dump valve against its own controller** (`_dump_valve_check`, uses LIC-102.OP, an existing DCS signal): FT-101W should follow `k x LIC-102.OP x capacity`; the ratio `k` is learned slowly (2-hour time constant) while they agree; a gap over 10% of capacity for 300 s means the valve is stuck, slow or has a failed positioner; clears when the gap stays under 6% for 600 s. This also blocks false ADV-108. In `stuck_dump_valve` ADV-103 now comes at about 0.95 h instead of 1.5 h (valve stuck at 0.5 h). The old "stuck" logic (a high interface estimate with steady dump flow) had produced false ADV-103 in `dp_drift` (7 in 6 runs in round 3) and `well_switch_silent`; it now needs the valve to be seen not following LIC-102.OP: `dp_drift` ADV-103 is now 0. Also fixed: a sluggish valve re-raising ADV-102 a second time at about 2.2 h.
- **Anti-chatter** (`alarms.py`): minimum on-time latch added to the state machine; ADV-109 off-delay 600 to 1800 s, latch 3600 s, deadband widened (set 5%, clear 3% then 2%); ADV-109 suppressed by design while ADV-108 is active (same root cause; ADV-108 quotes the oil-in-water figure); ADV-103 off-delay 60 to 900 s. Chattering is counted as three or more activate-and-clear cycles in a minute; slower repeats are "repeats", counted separately.
- **Round 4 results**: section 8.5.

### 6.6 Dump valve and gas-oil ratio: why they matter for the story

An operator sees "dump valve at capacity" only if FT-101W sits near 80 m3/h. A stuck valve at partial opening never reaches capacity, which is why the instruments-only rule catches only 50% of hazards (section 8). The LIC-102.OP comparison closes part of that gap using a signal that already exists.

### 6.7 Operator interface checks: the sight glass (LG-101) and the DPT-101 drift gap (commits `f45862b`, `1391183`, `b6e1c85`, `29f579d`)

**Plain words.** A slow drift in the pressure-difference sensor looks exactly like a real water rise to every instrument we have, so no amount of clever software can tell them apart alone. What can: an operator looking at the sight glass once a shift. SepTwin now asks for that look (ADV-110), uses the reading to correct the sensor's zero, and learns the drift rate. This is a human check, not an automatic fix, and we say so.

**Technical detail.** Configuration B accepts an operator-entered interface reading `LG-101` (sight glass or try-cocks; assumed one-sigma error 5 cm; **no published accuracy figure for manual sight-glass interface reading was found**, error sources cited: staining, oil trapped between nozzles, interface between glasses; `control.com` and `instrumentationtools.com`). Each reading `z` is compared with three views: the twin's DP-based interface `h_I`, the setpoint (the local loop holds its own transmitter there when the dump valve follows LIC-102.OP and is not saturated), and the residual `r = z - h_I`. Threshold `2.5 x 0.05 = 0.125 m`.

- If the dump loop is calm and the reading is closer to the setpoint than to the DP estimate by at least 2 cm, and `|r|` is above 5 cm: verdict "DPT-101 wrong" (the dump loop is holding the real interface; the DP cell is the one that has moved).
- Else `|r| <= 0.075` (1.5 x 5 cm): verdict "agree".
- Else reading near setpoint (`|z - setpoint| <= 0.125`) with the loop calm: "DPT-101 wrong".
- Reading near the twin but away from the setpoint with the loop calm: "local interface transmitter wrong".
- Reading away from setpoint with the loop not calm: "interface really away from setpoint" (a real upset).
- When the verdict is agree, DPT-101 wrong or unclear, the interface is corrected by weight `w = max(var/(var + 0.05^2), 0.5, 0.8 if DPT wrong) x r` and the DPT zero is shifted by `-(rho_w - rho_o) g dh`.
- Repeated corrections more than 3 h apart learn a drift rate (integral gain 0.7), applied as `b_DP += rate x dt` every second (learned 24 to 30 Pa/h against a true 30 Pa/h in seeds 0 and 1).
- The emulsion monitor is held for 6 h after a re-zero of more than 1 cm, and ADV-108 is withheld while the last verdict is "DPT-101 wrong" or a learned DP drift rate is in use (designed suppression: that is not an emulsion band). The first version raised false ADV-108 after corrections; after this rule, 0 in 6 `dp_drift_with_checks` seeds including seed 1 (`c3976de`, `11a9afb`).
- Plant side (`field/instruments.py`): `sight_glass_period_s` for routine readings (for example once per shift), `sight_glass_on_request` so the operator answers ADV-110 within 15 min (the harness does this); in configuration A the 4-hourly sight glass only feeds the EKF water-cut estimate.

Sensitivity (`results/dp_checks_sensitivity.md`, `scripts/dp_checks_sensitivity.py`, 3 seeds, DPT-101 +30 Pa/h for 24 h, which is 720 Pa or about 0.43 m of apparent interface): see section 8.6. The false ADV-101 and ADV-102 in that table are false because the real interface stays at its setpoint (the dump loop holds it).

### 6.8 What was not fixable, and why (written down, not hidden)

- DPT-101 slow drift with no operator readings: the twin's interface estimate follows the drifting cell; DPT-101 drifting up and the local interface transmitter reading low look identical from the control room, and suppressing the alarm would also hide a real hazard. Cause text now says to check with try-cocks or the sight glass. Minimal extra: periodic readings (now built as LG-101).
- Thin emulsion band (4 cm): below DP resolution (above).
- Level transmitter drift (`level_drift`, +0.10 m/h): not tracked (interface RMS 0.461 m); flagged low confidence about 70 min after the drift starts (24 Nov measurement) and ADV-106 raises in 6 of 6 runs.
- Foam detection on real rigs: v2 is blind 70% of the time on those rigs; v3 not integrated; path B untested on real data because real rigs have no DP on the same vessel.
- A real gas-oil ratio change and real carry-under look the same to the three outlet meters; resolved here by the water-line consistency check and by timescale (ratio changes over days to weeks, an emulsion over hours), not by new instruments. Minimal extra measurement that removes it: an oil-in-water analyser on the water outlet (fluorescence type) or a water-cut meter on the inlet.
- No field validation of anything.

### 6.9 ADV-110 tuning after the round 4 sweep (commits `fe9e5cf` to `f01df5b`, then leftover fixes `b86d040`, `c3976de`, `11a9afb`)

**Why.** The round 4 close (`86f35b9`, 20:52) found a problem: ADV-110 raised in 1 of 6 quiet runs (seed 3), which broke the "0 advisories in 144 h" guarantee; it raised 13 times in the 30 gas-oil ratio and well-switch runs; and 19 times in 6 `dp_drift_with_checks` runs (repeats). It was not fixed in that commit.

**What the code now does** (`alarms.py`, ADV-110 block; 30-minute on-delay, off-delay 30 min, minimum latch 1 h; condition set at a 10 cm gap and cleared at 6 cm): all of the following must be true:

1. the dump valve has been checked and is not faulty, the water flow has not risen more than 2 m3/h in 10 min, and the valve is not saturated (loop calm);
2. no operator reading in the last 2 h;
3. not within 8 h of the previous request, **unless the gap has grown by 3 cm or more since that request** (so a drift that keeps worsening can ask again);
4. not while a gas-oil ratio change or well switch is being absorbed (**3 h hold**, was 1 h; the leftover ADV-110 in `gor_step_down` seed 4 and `well_switch_silent` seeds 2 and 5 all fell just after the old 1 h window);
5. the gap is growing: at least 3 cm larger than it was about 2 h earlier (7000 to 7400 s ago), or at least 20 cm in total (quiet wander does not count as a drift);
6. at most two requests in 24 h, **unless the gap is still at least 15 cm**: then a third is allowed because the learned drift rate is not keeping up (needed, not a repeat).

**First fix result** (commit `154c9ce`, 84 tests pass; 6 seeds): quiet 1 to 0 in 144 h; gas-oil ratio and well-switch 13 to 3 ADV-110 in 30 runs; `dp_drift_with_checks` 19 to 12; interface RMS 0.080 m over 6 seeds. Three leftover ADV-110 and one false ADV-108 remained.

**Leftover-fix result** (`results/findings-dec1.md`, section "Leftover ADV-108 / ADV-110 fixes", commits `b86d040`, `c3976de`, `11a9afb`; 6 seeds, same sets):

| Set | After `154c9ce` | After leftover fixes (`c3976de` / `11a9afb`) |
| --- | --- | --- |
| Quiet, 144 h | 0 | **0** (reconfirmed) |
| Gas-oil ratio and well-switch runs, 30 runs | 3 ADV-110, 0 ADV-102 | **0 ADV-110, 0 ADV-102** (the 3 leftovers are gone) |
| `dp_drift_with_checks`, 6 runs | 12 ADV-110; 1 false ADV-108 (seed 1) | **13 ADV-110** (2, 2, 3, 2, 2, 2); the extra one on seed 2 is a needed third request at 11.92 h, gap still 15 cm; **false ADV-108 0** in all 6 seeds |
| Interface RMS, 12 h checks plus ADV-110 | 0.080 m over 6 seeds | **0.079 m over 6 seeds** (seed 2 was 0.145 m when the third request was blocked, now 0.105 m) |

The **0.061 m** figure in the round 4 sensitivity table and some early findings is a **3-seed** mean (section 8.6, 12 h checks plus answering ADV-110). The **0.079 m** figure is the **6-seed** check after the leftover fixes. They are not the same experiment; quote 0.079 m for the current code on 6 seeds, and 0.061 m only as the 3-seed sensitivity number (C3).

Also in the leftover-fix check: ADV-102 still 12 of 12 hidden hazards, median lead 23.0 min; false ADV-109 0 in these runs.

**Trade-off, stated plainly:** bringing RMS from 0.079 m down to the earlier 0.061 m (3 seeds, more frequent early checks) would mean raising ADV-110 more often in the first 8 h. That is the pattern we removed. The 12 h routine readings plus at most two (rarely three) requests leave a residual of about 2 cm of RMS versus that earlier 3-seed figure. The frequent early requests were not put back.

**What is still open:** the full 132-run campaign was not re-run after the leftover fixes, so `results/evaluation*.md` still hold the pre-fix ADV-110 counts (C2).

### 6.10 Standards basis for the alarm changes (sources cited in `results/findings-dec1.md`; the pages were read by the research worker, not re-read for this file)

- Chattering as three or more activations and clears in one minute: ISA-18.2 criterion as cited in Computers and Chemical Engineering (`sciencedirect.com/science/article/abs/pii/S0098135413000902`) and Chemical Engineering magazine ("alarm management numbers").
- Fix order: deadband first, then on and off delays (`octave.com`, "taming a wild alarm system part three").
- "Suppressed by design" and state-based alarming in ISA-18.2 (ISA PAS "Understanding ISA-18.2"); first-out and consequential alarm suppression (Emerson DeltaV advanced alarming white paper); logical suppression, EEMUA 191 section 6.3.2 (edition 4, November 2024 contents page).
- ADV-109 pattern (raise, clear, raise again hours later) is a "repeat" rather than chattering by the strict one-minute criterion, but is still two raises for one event, so it was fixed the same way.
- Proposal ISA-101 mapping is realised in the six-screen layout (section 5.9). ISA-84: the twin is advisory, never in the safety path.

---

## 7. All data: what went into what we built

**Plain words.** Almost everything in SepTwin's results comes from our own simulation. The simulation's numbers (vessel size, densities, noise, fault sizes) come from the proposal's design basis and from our own assumptions, not from any real station. Real public data was downloaded and used for one narrow job: checking that the foam detector and data-quality rules do not misbehave on real instrument signals. Nothing real has an oil-water interface in a production separator, so interface accuracy has never been checked against real data. Anyone saying "built on real data" must be told exactly that.

### 7.1 Inputs to the simulator and twin (all assumed unless marked)

| Item | Value | Where | Origin |
| --- | --- | --- | --- |
| Vessel diameter, length | 2.4 m, 7.5 m | `params.py` | Proposal Appendix A (assumed) |
| Oil, water density | 850, 1020 kg/m3 | `params.py` | Proposal (assumed); twin given 1010 water density on purpose |
| Level, interface setpoints | 1.4 m, 0.6 m | `params.py` | Proposal |
| Dump valve capacity | 80 m3/h | `params.py` | Proposal |
| Oil valve capacity, pressure, temperature, gas-oil ratio, gas valve coefficient | 200 m3/h, 10 barg, 40 C, 50, 1.0e-4 | `params.py` | Team assumptions |
| Normal inflow, water cut | 100 m3/h, 0.40 | `params.py` | Proposal |
| Water-in-oil limit | 2% | `scenarios.py` | Assumed off-spec limit for testing; operator-specific in reality |
| Settling and carry-over curves | 300 and 200 micrometre droplets; logistic carry-over at 1.10 m | `physics.py` | Team assumptions; shared by plant and twin (limit L1, section 9) |
| Instrument noise | level 0.01 m; DP 30 Pa; flows 2%; pressure 2 kPa; temperature 0.2 K; sight glass 0.05 m | `instruments.py` | Team assumptions; DP 30 Pa is the same order as the Rosemount 3051 installed total performance (about 35 Pa on a 25 kPa span, datasheet as read by the research worker) |
| Fault sizes | foam +0.15 m on LT-101; level drift 0.10 m/h; DP drift 300 Pa/h (and 30 Pa/h slow); DP step 124 Pa (0.2% of the 3051C range over 10 years); GOR step plus 15%, ramp plus 20%, minus 15%; emulsion band up to 0.35 m | `faults.py`, `scenarios.py` | Team assumptions, stress tests |
| Inflow disturbances | Ornstein-Uhlenbeck wander; half-sine slugs; steps | `inflow.py` | Synthetic. Default simulator and demo: **not** shaped by 3W. The evaluation-only 3W replay is in `septwin/realdata/` (section 8.10) |
| ML training set | 40 random simulated runs; 12 for validation | `training.py` | Simulated only |

### 7.2 Public datasets downloaded (`data/README.md`; files not committed, re-download from the links)

| Dataset | Real or simulated | What it has | Licence | What it was actually used for in code | Not used for |
| --- | --- | --- | --- | --- | --- |
| Cranfield PRONTO benchmark (zenodo.org/records/1341583; doi 10.1016/j.jprocont.2019.04.009) | Real laboratory rig, air and water only | Separator level LI502 in four test-day files (4.0, 1.0, 5.17 and 7.0 h) | CC BY 4.0 | `scripts/real_data_check.py`: foam detector false triggers, flatline, level noise; `scripts/foam_scatter_model.py`: expected-scatter model | Interface accuracy (no oil, no interface) |
| Cranfield 2015 benchmark (Ruiz-Carcel et al. 2015, Control Engineering Practice 42:74; MathWorks File Exchange 50938) | Real laboratory rig, air and water | 38 series (Sets 1 to 6 and T1 to T3), LI504 and LI405 | BSD-style licence (Yi Cao) | Same as PRONTO | Same |
| Petrobras 3W v2.0.0 (github.com/petrobras/3W) | Real offshore well events | 3 real severe-slugging files kept (class 3) | Data CC BY 4.0, code Apache 2.0 | (a) Descriptive only in `real_data_check.md` (missing samples, flatline on well tags). (b) **Added 1 Dec 2026, about 23:30 WAT: slug period and waveform from tag `P-MON-CKP` replayed as inflow disturbance scenarios** (`septwin/realdata/threew.py`, `replay.py`, `scripts/real_inputs_eval.py`; section 8.10). Periods 47, 50 and 104 min. Evaluation scenarios only; not in the demo or the default simulator | Slug amplitude (the data has no liquid rate; swept as an assumption). Not a separator dataset |
| Equinor Volve daily production (zenodo.org/records/24270845; original equinor.com Volve data sharing) | Real field, reported or allocated values | Daily water cut for six wells (median water cut 0.07 to 0.76; median absolute daily change 0.0007 to 0.0077) | CC BY-NC-SA 4.0 (copy) | (a) Descriptive in `real_data_check.md`. (b) **Added 1 Dec 2026, about 23:30 WAT: real one-day water cut changes (median 0.0019, 95th percentile 0.0361, worst day per well) and gas-oil ratio changes (median 0.45%, 95th percentile 5.5%) replayed as step or ramp scenarios, with stated time compression 12 x and 48 x** (`septwin/realdata/volve.py`; section 8.10). Evaluation scenarios only; not in the demo | Setting the default simulator water cut (base stays 0.40, an assumption). Gas-oil ratio is about 150 for every well, so allocated; worst days are artefacts |
| TotalEnergies and ESPCI, Zlobin et al. settler (zenodo.org/records/18781329) | Real laboratory experiments, millimetre-scale settler, plus model output | Dense-packed-zone growth data | CC BY 4.0 | Cited as qualitative basis for the emulsion growth model docstring only; **no script reads the files** | Calibration of the emulsion model |
| UNIVPM multiphase plant (zenodo.org/records/16978349) | Real laboratory, water and air | Tank level noise (46 normal tests) and 21 valve-fault recordings, 10 Hz | CC BY 4.0 | **Added 1 Dec 2026, about 23:30 WAT: level noise, flat-line, foam detector (versions 1 and 2) run over the normal tests and the 21 fault recordings** (`septwin/realdata/univpm.py`; section 8.10) | Foam or sensor-fault detection claims (the faults are valve closures; no oil; recordings shorter than the 300 s foam persistence) |

Not downloaded: the IEEE DataPort copy of the Cranfield facility data (needs a login). Checked and not usable: Mendeley Data `vprydgd9rb` and `bk6rj2ms4x` (a PDF each). **No public dataset with a real oil-water interface reading in a production separator was found.**

### 7.3 Statements the team has made about data that the repository does not support

The repo documentation (`data/README.md`) lists intended uses ("realistic slugging inflow shapes", "realistic water cut ranges", "tank level noise and fault examples"). Until the evening of 1 Dec the code did not do these things for 3W, Volve or UNIVPM. **Since about 23:30 WAT on 1 Dec they exist as evaluation-only code** (`septwin/realdata/`, `scripts/real_inputs_eval.py`, results in `results/real_inputs_eval.md`, section 8.10). The honest line now: real 3W slug period and waveform, real Volve daily water cut and gas-oil ratio changes, and real UNIVPM level recordings were fed into separate evaluation runs; the default simulator inflow, the demo and the earlier campaigns are unchanged and are not shaped by them. No dataset has an oil-water interface reading and plant and twin share physics, so these runs test robustness to real-shaped inputs, not accuracy on a real separator. Slug amplitude, the gas swing size and the Volve time compression are stated assumptions.

**Correction already given to the owner.** On 1 Dec 2026, before this file was written, OG (the assistant) told Goodness that Petrobras 3W shaped the inflow surges, that Volve set the water-cut ranges, and that UNIVPM gave the noise and fault examples. That was wrong at the time: those uses were listed as intentions in `data/README.md` but were not implemented in the code (see C8). The correction was given to him. The owner then approved building them, and section 8.10 records what was built and found. Use sections 7.2 and 8.10 from now on, and the wording in section 8.10 limits.

### 7.4 Real-data results (`results/real_data_check.md`, `results/foam_model_real.md`; scripts `scripts/real_data_check.py`, `scripts/foam_scatter_model.py`)

Test conditions: 42 real series (four PRONTO LI502 files plus 38 Cranfield 2015 series), 87.3 hours in total, **no foam anywhere, so every flag is a false trigger**; no interface reading anywhere.

| Detector | Share of time flagged | False triggers per day | Blind (excused) share |
| --- | --- | --- | --- |
| v1 fixed 1.8 times design noise | 18.6% | 48.6 | 0% |
| v2 without the inlet-flow excuse | 28.1% | 11.0 | n/a |
| v2 default (in the twin) | 5.4% | 2.5 | 70.2% |

Held-out comparison (20 series, 42.8 h; v3 thresholds chosen on separate series): v2 11.0% flagged, 5.05/day, blind 54.7%; v3 7.0%, 1.68/day, blind 7.8%; semi-synthetic foam detected v2 6/21, v3 8/21. v3 is not wired in.

Other real-data facts: a 15-identical-sample flatline is rare on real level tags (0 to 2.1% of the time, with one real exception where a level tag was flat for 99.9%, a 3W pressure tag); level scatter rises 10 to 50 times when inlet flows change, with no foam present; real level noise estimates (first-difference standard deviation) are 0.004 to 0.011 m on LI405 (metres), the same order as the 0.01 m noise assumed in the simulator.

Real-input evaluation of 3W, Volve and UNIVPM (added 1 Dec evening): see section 8.10. Key UNIVPM facts: real level noise 2.27 mm median on a small water and air tank (SepTwin assumes 10 mm; not transferable), flat-line 0.00%, zero false foam triggers on 3.1 h of normal running (version 2 default was blind 99.9%, so that zero is weak evidence).

### 7.5 The "Zlobin" and Khatri emulsion references

The emulsion layer growth law (rate proportional to layer volume) is from Khatri et al. 2011 (Colloids and Surfaces A 384:630, as cited in the findings) and the dense-packed zone figures from the Zlobin et al. 2026 dataset. All growth rates and thicknesses in `Emulsion` are assumed, not fitted.

---

## 8. Results, with test conditions

**All numbers in this section are simulated** (our own plant model against our own twin). The test conditions apply to every table unless stated: configuration B (with DPT-101); seeds 0 to 5 (six random noise and inflow draws per scenario); the twin is deliberately given water density 1010 kg/m3 while the plant uses 1020; the twin's gas-oil ratio assumption is correct (design 50) in the main campaign, except where stated; the 2% water-in-oil limit is an assumed test limit; runs are 3 to 24 simulated hours (surge 6 h, stuck valve 4 h, quiet 24 h; per `scenarios.py`); lead time is minutes before the true water in oil crosses 2%.

### 8.1 Evaluation campaigns by date (CSV and markdown in `results/`)

| Date and time (WAT) | Campaign file | Runs | Commit |
| --- | --- | --- | --- |
| 24 Nov | `evaluation_before_dec1.md` | 72 | `8d9f12c` baseline |
| 1 Dec, morning | (round 1 summary in `findings-dec1.md`; `evaluation.md` was overwritten by later rounds) | 72 | `cd9f1c5` |
| 1 Dec | `evaluation_round2_dec1.md` | 90 | `381e2f4`, `7b0f4d6` |
| 1 Dec | `evaluation_round3_dec1.md` (also the file `evaluation.md`) | 90 | `95464db` |
| 1 Dec, 20:52 | `evaluation_round4_dec1.md` | 132 (114 config B, 18 config A) | `86f35b9` |

`results/evaluation.md` equals round 3, not round 4 (contradiction C2).

### 8.2 Headline numbers over time

| Measure | Target | 24 Nov baseline | Round 1 | Round 3 | Round 4 (latest committed sweep) |
| --- | --- | --- | --- | --- | --- |
| ADV-102 raised before 2% limit (hidden hazards, surge and stuck valve) | at least 15 min lead (T2) | 12 of 12, median 20.6 min (surge 18.8, stuck 21.8) | 12 of 12, 23.3 min | 12 of 12, 23.2 min | 12 of 12, **23.0 min** (surge 24.3, stuck 22.3) |
| Instruments only (dump valve at 95% of capacity) | n/a | 50%, 24.8 min | not recorded | not recorded | 50%, 24.7 min |
| 2-hourly grab sample | n/a | 0%, median -14.5 min | n/a | n/a | 0%, -14.5 min |
| Quiet running, 6 x 24 h | at most 1 per 24 h (T3) | 0 | 0 | 0 | **1** (ADV-110, seed 3) = 0.167 per 24 h in the sweep; **0 after the ADV-110 fix (`154c9ce`) and still 0 after leftover fixes (`11a9afb`)** |
| Interface RMS, quiet and hidden-hazard runs | at most 0.08 m, max at most 0.15 m (T1) | 0.048 m, worst max 0.138 m | 0.038 m, 0.102 m | 0.039 m (inferred), 0.102 m | **0.039 m, worst max 0.102 m** |
| Foaming scenario RMS | n/a | 0.519 m | 0.106 m | 0.111 m | 0.105 m |
| Level drift RMS | n/a | 0.460 m | 0.461 m (flagged low confidence) | same | 0.461 m |
| DP drift (300 Pa/h) RMS | n/a | 0.331 m | 0.250 m | same | 0.250 m |
| DP drift slow (30 Pa/h, no checks) | n/a | not tested | not tested | not tested | 0.268 m |
| ML water-in-oil MAE vs physics (all runs) | n/a | 0.496 vs 2.707 pp | 0.132 pp | 0.105 pp | 0.107 vs 0.162 pp |
| Tests passing | n/a | 66 (Step 7) | 72 | 78 | 83 (84 after `f01df5b`; **115 after leftover fixes and the real-inputs tests**, full suite on `11a9afb`) |

Honest notes: the "0.039 m" in round 3 is not directly quoted in my sources, only the 0.102 m worst max; treat the round 3 RMS as approximate. The ML error was measured on all runs; on the runs that actually crossed 2% in round 4, ML (0.575 pp) is **worse** than physics (0.422 pp). The physics-correlation MAE changed from 2.707 pp (24 Nov) to 0.162 pp (round 4) because the plant and twin were changed in between (the cause of that large change was not examined here, so do not present 2.707 against 0.162 as a like-for-like improvement).

### 8.3 Per-scenario table, round 4 sweep (6 seeds each, config B; `evaluation_round4_dec1.md`)

| Scenario | Interface RMS (m) | Advisory raises (total across 6 runs) | Reading |
| --- | --- | --- | --- |
| quiet | 0.056 | 1 (ADV-110) | within target |
| surge | 0.031 | ADV-101 6, 102 6, 103 6, 105 6 | caught, 6 of 6 |
| stuck_dump_valve | 0.028 | 101 6, 102 6, 103 6 | caught, 6 of 6 |
| sluggish_dump_valve | 0.035 | 101 5, 102 6, 103 6, 105 6 | no 2% crossing, advisories raised |
| foaming | 0.105 | ADV-107 6, ADV-110 5 | twin learns the level offset; interface error is above target |
| slugging | 0.070 | none | within target but worse than before |
| level_drift | 0.461 | ADV-106 6, ADV-107 6, ADV-110 6 | **not tracked**, flagged low confidence |
| dp_drift (300 Pa/h) | 0.250 | ADV-101 6, **ADV-102 9** (false), ADV-110 6 | **not solved**, false process advisories |
| outage | 0.051 | ADV-106 6, ADV-110 1 | handled |
| emulsion (band-top sensor) | 0.043 | ADV-108 6, ADV-109 4 | detected, median 1.59 h after loss of demulsifier at 1.0 h |
| emulsion_displacer | 0.057 | ADV-109 6, ADV-110 3 | detected, median 2.55 h |
| emulsion_thin (4 cm) | 0.049 | none | not detectable by design (physics) |
| gor_step, gor_ramp, gor_step_down | 0.053, 0.058, 0.080 | ADV-110 0, 3, 3 | no false ADV-102 or ADV-109 |
| well_switch, well_switch_silent | 0.062, 0.089 | ADV-110 2, 5 | no false ADV-102 or ADV-109 |
| dp_drift_slow (30 Pa/h, 24 h, no checks) | 0.268 | ADV-101 6, ADV-102 22 (false), ADV-110 6 | not solved without an operator check |
| dp_drift_with_checks | 0.061 m in the 3-seed sensitivity (section 8.6); **0.079 m over 6 seeds after leftover fixes (`c3976de`)** | ADV-110 19 in the sweep; 12 after `154c9ce`; **13 after leftover fixes** (one needed third request on seed 2) | operator answers each request; **false ADV-108 0** in all 6 seeds |

Totals: ADV-101 29, ADV-102 49, ADV-103 18, ADV-104 0, ADV-105 12, ADV-106 12, ADV-107 12, ADV-108 6, ADV-109 10, ADV-110 60. False ADV-108 0 in 96 non-emulsion runs; false ADV-109 0 in 96 non-emulsion runs. ADV-104 (blow-by) is never exercised by any scenario: **it is untested in evaluation** (only in unit tests, if any: UNCERTAIN). Repeat raises (same advisory twice in one run): 32 in 114 runs; fast re-raises (within 10 min of its own clear): 13. Gas-oil ratio and well-switch runs: 30 runs, 13 ADV-110 raises in the sweep (3 after `154c9ce`, **0 after leftover fixes**), 0 ADV-109, 0 ADV-102. In emulsion runs the top-sensor case still raised ADV-109 in 4 of 6 runs although ADV-108 should suppress it (`evaluation_round4_dec1.md`, raise table, `emulsion` row; cause not investigated here).

### 8.4 Configuration A (existing instruments only), round 4: 6 runs each

Surge: ADV-103 and ADV-105 raised in 6 of 6. Stuck valve: ADV-103 in 6 of 6. Quiet: none. ADV-101 and ADV-102 are not available (no interface). Configuration A cannot track the interface: it only warns of symptoms. In the proposal run config A had RMS 0.52 m.

### 8.5 The real story of the 12 of 12

Why instruments-only misses half: the "stuck valve at partial opening" never reaches 95% of the dump valve capacity, so the visible FT-101W symptom never appears; only the DP-based estimate sees the interface rise. Why the grab sample gets 0%: the median grab-sample lead is negative (-14.5 min): on the 12 runs, the first 2-hourly sample falls after the limit is crossed. The twin is validated only against a plant that shares its correlations, so 12 of 12 means the logic works on its own model, not that it will on a real vessel (L1).

### 8.6 DPT-101 drift with operator checks (`results/dp_checks_sensitivity.md`; 3 seeds; DPT-101 +30 Pa/h for 24 h; sight-glass error 5 cm assumed)

| Routine check every | Operator answers ADV-110 | Interface RMS (m) | Worst error (m) | False ADV-101 | False ADV-102 | False ADV-108 | ADV-110 requests |
| --- | --- | --- | --- | --- | --- | --- | --- |
| none | no | 0.262 | 0.374 | 3 | 16 | 0 | 3 |
| 24 h | no | 0.166 | 0.297 | 4 | 0 | 0 | 6 |
| 12 h | no | 0.149 | 0.338 | 2 | 1 | 0 | 6 |
| 8 h | no | 0.112 | 0.264 | 2 | 0 | 0 | 7 |
| none | yes | 0.072 | 0.165 | 0 | 0 | 0 | 12 |
| 24 h | yes | 0.067 | 0.165 | 0 | 0 | 0 | 11 |
| 12 h | yes | 0.061 | 0.149 | 0 | 0 | 0 | 10 |
| 8 h | yes | 0.058 | 0.150 | 0 | 0 | 1 | 8 |

Reading: the twin cannot fix a drifting DP cell alone; with an operator who answers the check request promptly the error falls from 0.26 m to 0.06 to 0.07 m on **3 seeds**, but with 8 to 12 requests per 3 runs (about 3 to 4 per 24 h run). The matching 12 h plus answers row is **0.061 m on 3 seeds**. After anti-chatter and leftover fixes, the same scenario on **6 seeds** is **0.079 m** with 13 ADV-110 in 6 runs (section 6.9). If the operator never answers, the false advisories stay. This depends on the assumed 5 cm reading error and 15-minute answer time.

### 8.7 Sensitivity to the gas-oil ratio assumption

Main campaign: twin knows the gas-oil ratio exactly. With a 5% wrong assumption (47.5 vs 50; 3 seeds, round 1): quiet 0.040 m, surge 0.027, stuck valve 0.021, foaming 0.098, level drift 0.463, slugging 0.060, after the learned correction state was added. That was run only once, on 3 seeds, before rounds 2 to 4.

### 8.8 Final ADV-110 status (`c3976de` / `11a9afb`)

See section 6.9 for the tables. In words: quiet running 1 to 0 advisories in 144 h (held after leftover fixes); gas-oil ratio and well-switch runs 13 to 3 ADV-110 in 30 runs after `154c9ce`, then **0 after leftover fixes**, with 0 ADV-102 throughout; `dp_drift_with_checks` 19 to 12 ADV-110, then **13** (the extra one is a needed third request on seed 2); interface RMS **0.079 m over 6 seeds** (the earlier **0.061 m was 3 seeds**, section 8.6); ADV-102 12 of 12 with median lead 23.0 min; false ADV-109 0; **false ADV-108 0** (the leftover in seed 1 is gone). The post-fix numbers come from the checks recorded in `results/findings-dec1.md`, not from a re-run of the 132-run campaign.

### 8.9 The demo's own numbers (24 Nov build, not re-verified)

Seed 2 surge on `demo/REHEARSAL.md`: ADV-102 about 01:39 and 2% crossing about 01:55, about 16 minutes of lead on that run and screen; the 12-run median is 23.0 min on the current code. The fallback video predates the Dec 1 upgrades.

### 8.10 Real public data as evaluation inputs (3W, Volve, UNIVPM; `results/real_inputs_eval.md` and `.json`; added 1 Dec 2026 evening)

Test conditions: configuration B, ML on, 6 seeds for slugs (3 for Volve), simulated plant and twin, rerun on code at `7f70114` (leftover ADV-108 and ADV-110 fixes included, after `c3976de`). Every reported number is unchanged from the earlier run at `b86d040` / `ccabf5b`. Only the wall-clock time changed: 1664 s now, 773 s then. Alerts are called false by plant truth (true interface never above 0.80 m and true water in oil never above 1% in that run). **No dataset has an interface reading; plant and twin share physics; this is robustness to real-shaped inputs, not validation.** Not in the demo.

| Test | What was fed in | Result (numbers from the run) |
| --- | --- | --- |
| 3W slug alone | Real period 47, 50 and 104 min (2 to 5 times the synthetic 20 min slug) and waveform; peak +30, +60, +90 m3/h (amplitude assumed, 3W has no flow) | 54 runs, none reached 2% water in oil; interface RMS 0.040 to 0.049 m; 3 false process alerts, all in 3 runs of one waveform at +90 m3/h |
| 3W slug plus gas-oil ratio swing (swept assumption) | Gas-oil ratio lowered by 3, 5, 10, 15% times the waveform | 3%: 0 false alerts. 5%: 2 in 2 of 18 runs. 10%: 34 in 8 runs, RMS 0.119 m. 15%: 97 in 18 of 18 runs, RMS 0.233 m, worst-run error 0.47 m. **A weakness**: an oscillating gas-oil ratio of 10% or more is not covered; the gas-oil ratio detector fired in only some runs |
| Carry-over hazards on top of a real slug | Surge and stuck dump valve with a 3W slug underneath, 72 runs | Early warning kept in 72 of 72 (stuck valve median 32.6 min, surge median 13.5 min; plain synthetic surge was 24.3 min); 0 false process alerts. Instruments only: 36 of 36 on surge, 0 of 36 on stuck valve |
| Volve water cut | Real one-day change: median 0.0019, 95th percentile 0.0361, worst day per well, as a ramp from 1 h; **12 x time compression** (a 24 h change in 2 h), worst days also at **48 x** | Median, 95th percentile and all worst down days: 0 alerts, RMS 0.040 to 0.059 m. Only the two worst up days (F-11 and F-12, capped at water cut 0.90) cause carry-over: warned 3 of 3 at 26.7 min (12 x) and 21.4 min (48 x). 0 false alerts |
| Volve gas-oil ratio | Real relative change: median 0.45%, 95th percentile 5.5%, worst -87% and +159% (allocation artefacts) | Median and 95th percentile: 0 alerts. Worst -87%: 11 false process alerts in 3 of 3 runs, RMS 0.49 m. Worst +159%: no false process alert, ADV-110 requests, RMS 0.097 m |
| UNIVPM level recordings | 3.12 h normal running and 21 valve-fault recordings (water and air, 10 Hz read at 1 s) | Noise 2.27 mm median (assumed 10 mm), flat-line 0.00%, 0 false foam triggers (version 2 default blind 99.9%, so only the no-excuse run counts). The checks noticed 2 of 21 faults (version 1 on VM4 medium and severe); version 2 and flat-line 0 of 21. SepTwin has no spike check (69 or 70 spikes in two severe recordings went unflagged) |

Limits: the plant model divides by zero at water cut 0.95 (the oil layer empties), so Volve water cut was capped at 0.90; the two worst up days (+0.65 and +0.61) become +0.50. The detection rate of UNIVPM faults is not a measure of sensor-fault detection: the faults are valve closures. The rerun after leftover ADV-108 and ADV-110 fixes (`c3976de`, this file updated after `7f70114`) left every table number the same as `ccabf5b`; the earlier caveat to re-run before quoting is closed.

---

## 9. Honest limits: what is simulated and what is real

**Plain words.** The twin has never touched a real separator. Everything it "caught" was a problem we built into our own simulation, in our own physics, using the same formulas on both sides. That shows the design works and the logic is sound. It does not show that SepTwin works on a real flow station.

| ID | Limit | Detail |
| --- | --- | --- |
| L1 | Same-model test | The plant and the twin use the same carry-over, settling and geometry functions (`physics.py`). The twin is only wrong in density (1010 vs 1020) and, in one test, 5% gas-oil ratio. A real vessel will not follow our correlations. |
| L2 | No real interface data | No public dataset with a real oil-water interface in a production separator exists (section 7). Real data tested only foam detection, flatline and noise; PRONTO and Cranfield have no oil. |
| L3 | Assumed numbers | Vessel size, valve capacity, noise levels, fault sizes, droplet sizes, emulsion growth are assumptions (section 7.1). |
| L4 | Thresholds tuned on the test scenarios | ADV thresholds, delays and gates were tuned after seeing failures in these same scenarios with seeds 0 to 5. There is no untouched test set for the alarm logic. |
| L5 | Foam detection on real rigs | v2 is blind 70% of the time on real air-water rig data; v3 not integrated; path B untested on real data. |
| L6 | DP drift and level drift not solved | Needs an operator sight-glass reading (ADV-110) or a periodic zero check. Level transmitter drift is not tracked (RMS 0.461 m); the twin only flags low confidence. |
| L7 | Thin emulsion band | A 4 cm band is below DP resolution; not detectable. |
| L8 | ML | Trained and validated on simulated runs only; used only if better than physics on validation; worse than physics on the runs that matter (crossed hazard, 0.575 vs 0.422 pp). Oil-in-water ML selected with no validation samples above 2%. |
| L9 | Operator in the loop | ADV-110 depends on an operator entering a sight-glass reading; reading error assumed 5 cm; no human test. No usability test with real operators. |
| L10 | Alarm count | Ten advisories for one vessel is more than the proposal's about five; ADV-110 is a check request. No measured operator workload. |
| L11 | One vessel, steady design | One simulated horizontal three-phase vessel, one well type. Single-phase foaming and sand, scale, wax, chemical dosing, heater-treater behaviour are not modelled. |
| L12 | Hosted demo | Render deployment status is unknown (C9); the demo runs locally. |
| L13 | DWSIM cross-check is static only | T4 met with DWSIM's thermodynamics (densities, gas split) driving SepTwin's dynamics; DWSIM dynamic mode deliberately left out; surrogate fluid, not a real assay. |
| L14 | No hardware-in-the-loop | OPC UA (simulated server, read-only client), InfluxDB and Grafana are built as optional additions; soft PLC and edge PC not built (section 10). |
| L15 | Standards | The twin is designed to follow ISA-18.2, ISA-101, ISA-95, ISA/IEC 62443 and ISA-84 principles. It is not certified or audited against any standard. The standards were not exercised by an external reviewer. |
| L16 | Cost | NGN figures are team estimates, not vendor quotations. |
| L17 | Real-data claims in outreach | The Dec 1 emails say the design was "checked against Cranfield data". That means data-handling and foam-detector checks only (section 11). |

---

## 10. Planned but not built, and why

**Plain words.** Some items in the 16-week plan and in our own list are not built. The reason is not that they are forbidden. The honest reasons are time (the build ran 23 Nov to 1 Dec), missing data, or the item needs hardware or access we do not have yet. The owner asked on 1 Dec why these were not done and said they can be done; items below marked "can be built on the laptop" are candidates for the next session.

| Item | In the proposal plan | Status | Why not yet (honest) | Can be built without field access? |
| --- | --- | --- | --- | --- |
| DWSIM cross-check, target T4 (what-if within 0.10 m) | Weeks 3 to 5, 11 to 12 | **Built 1 Dec (static).** DWSIM 9.0.5 run headless; T4 met at 0.014 m; calibration profile added, off by default (`results/dwsim_crosscheck.md`, `results/calibration_eval.md`). **DWSIM dynamic mode deliberately left out** (owner's decision, 1 Dec): the static cross-check is enough for the pitch | n/a | Done on the build box |
| OPC UA read-only server and `asyncua` client, Modbus | Weeks 13 to 14 | **OPC UA built 1 Dec** as an optional addition (simulated plant server, read-only SepTwin reader, writes refused at 3 layers, tested). Modbus not built | Modbus: not needed for the pitch | Done |
| InfluxDB plus Grafana ISA-101 displays | Weeks 11 to 12 | **Built 1 Dec** as an optional addition (InfluxDB 1.8 plus provisioned Grafana dashboard, `results/grafana_dashboard.png`); the main demo still uses `septwin/demo/static/index.html` | Demo-first approach; HTML demo is faster to control for a 5-minute slot | Yes, in Docker (a Grafana mock-up would be a re-skin of the existing API) |
| Hardware-in-the-loop on an edge PC with a soft PLC (OpenPLC) | Week 14 | Not built | Needs hardware and time | Partly (soft PLC on the laptop; no edge PC) |
| Usability test with students or engineers | Week 15 | Not done | Needs participants; owner raised this on 1 Dec | Yes with students; engineers would need access |
| Security hardening tests (write attempt rejected, port scan) | Week 13 | Partly: write attempts over OPC UA are tested and refused (`tests/test_additions_opcua.py`); no port scan | Port scan not done | Yes |
| Consequential alarm grouping (ISA-18.2 logical suppression, EEMUA 191 6.3.2) | Not in the proposal; raised in the 2 Dec Q&A prep | **Built 3 Dec 2026** (grouping of ADV-101, 103, 105 under ADV-102; presentation only; `tests/test_alarm_grouping.py`). Not built: first-out, other root/consequence pairs, shelving of grouped items | n/a | Done |
| Mode-aware alarming (ISA-88-style operating modes) | Proposal mentions only the idea | Not built | Marked not applicable | n/a |
| Real separator data | Considered | **Not obtained.** Outreach emails dated 1 Dec (section 11) | Real data from a station is not public | Needs a partner |
| Use of 3W, Volve and UNIVPM data to set simulator inputs | Implied by `data/README.md` | Done 1 Dec evening as evaluation-only scenarios (section 8.10); **not** wired into the default simulator or the demo | Rerun after leftover ADV-108 and ADV-110 fixes (`7f70114`): table numbers unchanged vs `ccabf5b`. Gas-oil ratio swing weakness remains | Small change if added to the demo |
| Foam detector v3 into the twin | Experiment only | Not integrated | Only 8/21 semi-synthetic foam events; needs real foam data | Partly |
| Full 132-run campaign re-run after the final ADV-110 fix | n/a | Not done (the fix was checked on the affected sets only, `154c9ce`) | Time | Yes |
| Hosted live demo | `render.yaml` prepared | Unknown (C9) | A Render deploy failed on 1 Dec; the cause was not investigated by the writer | Yes |
| Alarm count rationalisation (reduce ten advisories) | Proposal said about five | Not done | Each advisory was added to fix a failure found in testing | Yes, as a design review |
| A start date and calendar for the 16 weeks | Not stated | n/a | The proposal gives no start date | n/a |

Update 1 Dec, 22:50 WAT: the `septwin/addons/` work is now committed and tested (OPC UA, Grafana/InfluxDB, DWSIM cross-check, calibration profile); see `docs/ADDITIONS_RUNBOOK.md` and the change log. `/workspace/septwin-tools/` holds the downloaded DWSIM, InfluxDB and Grafana binaries (not in the repo).

The 16-week plan is a plan for a student project that continues after the proposal; the first-round deliverable was the proposal itself.

---

## 11. Data outreach (1 Dec 2026)

**Plain words.** We have no real separator data, so on 1 Dec Goodness wrote to a UNILAG lecturer and to three PTDF contacts asking where real data could come from and whether the project fits the 2026 PTDF research grant. A request to the Nigerian national data repository was also being drafted, but its text was not found by the writer of this file. No replies had arrived when this section was written (checked in Gmail at about 22:00 WAT, 1 Dec). Goodness decided that the difficulty of getting field data should itself be part of what SepTwin asks for in the competition steps (owner memory note, 1 Dec).

### 11.1 Emails sent (read-only copies in Gmail, label SENT)

| When (WAT) | To | Subject | Gmail id |
| --- | --- | --- | --- |
| 1 Dec 2026, 19:23 | Dr A. B. Ehinmowo, `aehinmowo@unilag.edu.ng` (UNILAG; PhD Cranfield 07/2015, per `findings-dec1.md`) | Request for guidance: testing a separator digital twin on real data | `1a232d930dd334f1` |
| 1 Dec 2026, 19:24 | Nkechi Ofoegbu `n.ofoegbu@ptdf.gov.ng`, Seno Albert `s.albert@ptdf.gov.ng`, Usman Micheal Oluwasegun `u.oluwasegun@ptdf.gov.ng` (found on the PTDF Oil and Gas Research guidelines page) | Enquiry: student digital twin project and access to separator data | `1a232da145c57f36` |

What the emails asked: Ehinmowo: where to get real separator or test rig data, whether the department has a rig, whether this could fit a research project (possibly PTDF 2026), offer of code access. PTDF: (1) connect us with an operator, research centre or programme that can share anonymised separator readings (level, interface level, differential pressure, pressures and flows), even for one day; (2) eligibility for a team of undergraduates, since a senior UNILAG Petroleum and Gas Engineering academic is being approached to lead.

**Claims made in those emails that need care** (C7): "it caught all 12 test upsets about 20 minutes early with no false alarms". Current numbers: 12 of 12, median 23.0 min (the code at the time was the round 4 sweep, 83 tests). The sweep had one non-process advisory (ADV-110 sight-glass request) in 144 quiet hours, so "no false alarms" was true for process advisories and not for the check request; after the final ADV-110 fix (`154c9ce`) the quiet runs raise nothing. "Checked its data handling on Cranfield's public three-phase rig datasets" is accurate (foam detector, flatline, noise; section 7.4). The PTDF email says "checked it against public test rig data from Cranfield", which is looser: it was not checked for interface accuracy because those rigs have no oil or interface.

### 11.2 Funding and data routes found (research worker, `results/findings-dec1.md` "Nigeria routes"; URLs as stated there)

| Route | Facts | Caveat |
| --- | --- | --- |
| PTDF 2026 research grant | Themes 2.6 (digital twins) and 2.7 (brownfield retrofit); deadline 10 Feb 2027; lead applicant must be a senior academic | Students cannot lead; need a Petroleum and Gas Engineering academic (Dr Ehinmowo is the first approach). Not re-verified by the writer |
| NUPRC production monitoring (NPMS), https://www.nuprc.gov.ng/npms | Regulator monitoring of production | Not a source of separator-level instrument data (UNCERTAIN) |
| NUPRC National Data Repository, `info.ndr@nuprc.gov.ng` (from the owner memory note) | A request was being drafted | Draft text not found. **UNCERTAIN whether it was sent.** |
| NCDMB US$50 million research and development fund, https://www.ncdmb.gov.ng/us50m-nigerian-content-research-development-fund-approved/ | Approved fund | Eligibility not checked by the writer |
| Petroleum Industry Act 2021 section 83 | Verified by web search by the writer on 1 Dec (text from `repo.podus.ai` and the gazette PDF at `databank.energy.gov.ng`): section 83(7) "information related to development wells and oil and gas field production related data shall not be confidential"; 83(8) "Data in the National Data Repository ... shall be accessible to any interested person under such terms as may be determined by the Commission", fees limited to reasonable copying cost plus a minimal hourly payment | Whether separator-level instrument readings (interface level, DP) are part of the repository is **UNCERTAIN**; it covers well and field production data. Wording above is quoted from memory of the sources; re-check the Act before citing a subsection to the regulator. The "PIA 83(8)" reference in the owner memory and the "Volve note from an SPE contact" were not traced to any file. |

### 11.3 What to say about data in the pitch (owner's accepted line, 30 Nov and 1 Dec)

Real data from a station is hard to get; we asked on 1 Dec; the request for real data is one of our asks in the competition steps; until then every number is simulated.

---

## 12. Opening statistics and industry evidence (checked Dec 1, 2026)

**Plain words.** These six facts were checked by the research worker on 1 Dec 2026 and were written into this file the same evening from that list. **They were not re-fetched or re-read by the writer of this file.** Use only what is written below, with the caveat spoken in the same breath. Fact 1 is the recommended opener. Do not use anything in the "Not usable" list, and do not say "Shell took seven years".

Honesty rules that apply to any opening line (accepted by the owner on 30 Nov): ISA did not assign the separator problem; say "many older stations", not "most"; do not invent a percentage of Nigerian stations; the NGN 2.5 million DP transmitter is our estimate and not "cheap"; read-only advisory and ISA-18.2 alarms are normal practice, not our unique selling point.

### 12.1 The six checked facts

All six were read on 1 Dec 2026 by the research worker, and were not re-fetched here.

**1. Recommended opener. NEITI, sediment and water not more than 0.5% at the terminals.**

- Fact: NEITI Oil and Gas Industry Audit 2017 (published Nov 2019), section 2.1: "The gas is first removed from the crude oil at flow stations... Water is later removed from crude oil leaving an exportable crude oil base, sediment and water not more than 0.5% at the terminals."
- Source: Nigeria Extractive Industries Transparency Initiative (NEITI). https://eiti.org/sites/default/files/attachments/oga-2017-report.pdf
- Caveat: the audit year is 2017; no newer official table was found; no naira penalty is given. This is a sales-specification fact, not a cost of separator upsets.
- May use: **yes, as the recommended opener.** It shows why the oil-water cut matters in Nigeria, in an official source, without inventing a cost.

**2. SPE JPT, separators are the backbone of the upstream facility.**

- Fact: Graeme Smith, "Savvy Separator: Operational Troubleshooting of Separators", SPE Journal of Petroleum Technology, 26 Jan 2017: separators "are the backbone of the upstream facility"; poor performance gives liquids in the gas, "high BS&W in the oil not meeting sales specification targets, and high OIW", with "serious knock-on effects, ranging from equipment damage to large losses in revenue."
- Source: https://jpt.spe.org/savvy-separator-series-operational-troubleshooting-separators
- Caveat: not Nigeria-specific. No cost figure. "Large losses" is qualitative.
- May use: yes, as industry context after fact 1. Do not attach a naira or dollar amount to it.

**3. Equinor, Johan Sverdrup: more than NOK two billion in the first year.**

- Fact: Equinor news, 5 Oct 2020: digital technologies at Johan Sverdrup "increased earnings by more than NOK two billion" in the first year, partly via "the digital twin, which is a virtual copy of the platform". Equinor also describes an Echo digital twin on 53 facilities.
- Sources: https://www.equinor.com/news/archive/20201005-johan-sverdrup-first-year and https://www.equinor.com/energy/digital-twin
- Caveat: a new Norwegian offshore field, not a Nigerian brownfield flow station. Several digital tools were combined; the NOK two billion is not a digital-twin-only figure.
- May use: yes, only if the caveats are said with it. Do not imply SepTwin would deliver a similar return.

**4. IEA, digital technologies could decrease production costs 10% to 20%.**

- Fact: International Energy Agency, *Digitalisation and Energy*, 5 Nov 2017: "Widespread use of digital technologies could decrease production costs between 10% and 20%."
- Source: https://www.iea.org/reports/digitalisation-and-energy
- Caveat: the word is "could". The report is from 2017. The range includes subsurface work, not only surface facilities or separators.
- May use: only with "could", the year, and "includes subsurface". Do not present 10 to 20% as a SepTwin result.

**5. Older Nigerian stations still exist; some have been described as pneumatic.**

- Fact: NNPC Industry History (archived 12 Sep 2015): oil discovered at Oloibiri in 1956, production from 1958. SPE ATCE 2024 paper: Ughelli East, Ughelli West and Utorogu were discovered in 1959, 1960 and 1964 and are still producing. Lee Engineering project page (NPDC Odidi and Jones Creek): "Upgrading of the flow station from Pneumatic operations to electrically operated".
- Sources: https://web.archive.org/web/20150912082300/http://www.nnpcgroup.com/NNPCBusiness/BusinessInformation/OilGasinNigeria/IndustryHistory.aspx ; SPE ATCE 2024 abstract: https://onepetro.org/SPEATCE/proceedings-abstract/24ATCE/24ATCE/D031S041R003/563561 ; Lee Engineering (undated contractor page, example only): https://lee-engineering.net/projects/revamp-of-odidi-cpf-and-jones-creek-flow-station/
- Caveat: these show that some fields and stations are old, and that at least one contractor describes a pneumatic-to-electric upgrade. They do not show how many Nigerian stations cannot see the interface, or that "most" are pneumatic. The Lee Engineering page is undated and is a contractor's own project page.
- May use: yes, to support "many older stations". **Never upgrade this to "most".**

**6. Shell Nyhamna digital twin: about 100 million Norwegian kroner; implementation took six months.**

- Fact: Kongsberg, 10 Oct 2019, about 100 million Norwegian kroner for a dynamic digital twin, with virtual sensors for non-instrumented parts. Chemical Processing, 17 Apr 2023: the front-end implementation "has taken six months"; a "significant", commercially sensitive reduction in maintenance downtime.
- Sources: https://www.kongsberg.com/news/news-archive/2019/kongsberg-digital-and-shell-signs-agreement-on-kognifai-dynamic-digital-twin/ and https://www.chemicalprocessing.com/design-simulation/article/33003499/training-on-digital-twins-reveals-performance-gaps-opportunities
- Caveat: no published figure for the downtime saving. The plant is a Norwegian gas processing plant, not a Nigerian flow station. **"Shell took seven years" is unconfirmed: do not use that phrase.**
- May use: yes, as an example that a large operator paid for a twin and that a published implementation took months, not years. Do not invent a timeline or a saving.

### 12.2 Not usable (checked Dec 1, 2026; do not put these in the pitch)

- No official Nigerian figure was found for the cost or frequency of separator upsets, or for produced-water volume.
- Emerson vendor maths of the form "0.1% = $8 million": vendor calculation, not an official or field-measured figure.
- McKinsey 2014 "$220 to 260 million" "up to" brownfield figure: old and general, not separator-specific.
- A McKinsey refining digital-twin figure: wrong sector (refining, not upstream separation).
- "Shell took seven years": unconfirmed; do not use (see fact 6).

### 12.3 How to use fact 1 as the opener (suggested wording, not a script that must be read word for word)

"In Nigeria, export crude has to leave the terminals with sediment and water not more than 0.5 percent. That is from the NEITI Oil and Gas Industry Audit for 2017, published in 2019. The gas comes off at the flow station, and the water is taken out so the crude can meet that limit. At many older stations the oil-water boundary inside the separator is not on the control-room screen, so the station finds out late. We have not found an official naira cost for those events, and we will not invent one."

Other facts from this file that may be used, but are not industry statistics: the datasheet figures in section 6.2 (as read by the research worker, not by the writer of this file); the Petroleum Industry Act text in section 11.2 (checked by web search on 1 Dec).

---

## 13. Glossary (terms in full at first use; plain meaning first)

| Term | Meaning |
| --- | --- |
| Separator (three-phase) | A big horizontal tank at a flow station where the well stream splits into gas (top), oil (middle) and water (bottom) by gravity. |
| Flow station | Onshore site that collects oil and gas from wells, separates it, and sends the oil on. |
| Brownfield | An existing, older facility with existing instruments, as against a new build (greenfield). |
| Interface (oil-water interface) | The height of the boundary between oil and water inside the separator. Nobody can see it from the control room in older stations. |
| Carry-over | Water leaving in the oil line (water in oil) or gas leaving with liquid. "Water in oil" above 2% is our assumed off-spec limit for the test. |
| Carry-under | Oil leaving in the water line (oil in water). |
| Blow-by | Gas leaving through the oil outlet because the liquid level is too low. |
| Dump valve | The valve that releases water from the bottom of the vessel; controlled by a local interface loop. |
| Emulsion band (rag layer) | A thick mixed layer of oil and water between the two clean layers. |
| Foam | Gas bubbles in the liquid that make a level sensor read too high. |
| Digital twin | A live computer model of a real asset, kept in step with it using its measurements. SepTwin is read-only and advisory. |
| Advisory | A message to the operator ("please check"), not an automatic action. SepTwin raises ADV-101 to ADV-110. |
| Configuration A / B | A: existing instruments only. B: plus one differential pressure transmitter, DPT-101. |
| DP, DPT-101 | Differential pressure between a bottom nozzle and a top nozzle. Heavier water raises it, so it carries the interface height. 1667.7 Pa per metre of interface in our model. |
| LT-101, FT-101G/O/W, PT-101, TT-101 | Tag names: level transmitter, flow transmitters for gas, oil and water, pressure and temperature transmitters, on vessel V-101. |
| LIC-101, LIC-102, PIC-101 | The local controllers: total level on the oil valve, interface on the dump valve, pressure on the gas valve. ".OP" means controller output (valve command). |
| LG-101 | The operator-entered sight-glass or try-cock reading of the interface. |
| WELL-SEL | A tag announcing a well switch. |
| EKF (extended Kalman filter) | A standard method that blends a physics model with noisy measurements to estimate hidden quantities with an uncertainty band. |
| Innovation, residual | The gap between a measurement and what the model predicted. Persistent gaps mean the model or a sensor is wrong. |
| Observability | Whether the available measurements are enough to determine a hidden quantity. In configuration A the interface is not observable when water cut changes; with DPT-101 it is. |
| Soft sensor | A number computed from other measurements, not from its own instrument. |
| GOR (gas-oil ratio) | Standard cubic metres of gas per cubic metre of oil. Assumed 50. A change in it can look like a leak. |
| Water cut (WC) | Fraction of the inlet liquid that is water. Assumed 0.40. |
| Stokes settling | The speed a droplet settles or rises in a fluid, `g d^2 delta_rho / (18 mu)`. |
| Residence time | How long the liquid stays in the vessel on average (volume divided by flow). |
| Ornstein-Uhlenbeck process | A mean-reverting random wander used for natural inflow variation. |
| Joseph form | A numerically stable way to update the filter covariance. |
| ML (HistGradientBoosting) | A decision-tree-based machine learning model; here trained on simulated runs to estimate carry-over, used only if it beats the physics. |
| MAE, RMS | Mean absolute error; root-mean-square error. Percentage points (pp) for fractions. |
| Lead time | Minutes between our warning and the true limit crossing. |
| ISA-18.2 | The alarm-management standard (lifecycle, rationalisation, performance). EEMUA 191 is the UK equivalent guide. |
| Chattering | An alarm that goes on and off repeatedly (three or more activations in a minute). |
| Rationalisation | Deciding for each alarm its cause, consequence, operator action, priority and response time. |
| ISA-101 | Standard for human-machine interface design (display hierarchy, colour use). |
| ISA-95 | Standard for how business and plant systems connect (levels 0 to 4). |
| ISA/IEC 62443 | Industrial cybersecurity standard series (zones and conduits, security levels). |
| ISA-84 / IEC 61511 | Safety instrumented system standards. The twin is not one. |
| ISA-88 | Batch process standard; not applicable here. |
| OPC UA | A standard protocol for reading industrial data. Planned, not built. |
| DWSIM | Free open process simulator, planned as a second model for T4. |
| 3W, PRONTO, Volve | Public datasets (section 7). |
| PTDF | Petroleum Technology Development Fund, Nigeria. |
| NUPRC | Nigerian Upstream Petroleum Regulatory Commission. |
| NCDMB | Nigerian Content Development and Monitoring Board. |
| ISNAC | Name used for the ISA Nigeria Next-Gen Automation Challenge in owner memory notes. |
| WAT | West Africa Time, UTC+1. |

---

## 14. Likely judge questions and honest answers

1. **Is this real data?** No. Everything is simulated from our own plant model; real public data was used only to test foam detection and data-quality checks on air-and-water rigs (sections 7, 9).
2. **Then how do you know it works?** We know the logic works against our simulation, including cases we did not design the twin around (twin density wrong by 10 kg/m3, 5% gas meter error, sensor drift). We do not know it works on a real vessel. The next step is real data (section 11).
3. **Isn't the plant model just the twin's model?** Largely, yes: same correlations (L1). We state this. A better test is DWSIM or real data (planned, section 10).
4. **Why the 2% water-in-oil limit?** It is an assumed test limit, not a spec. Real stations set it by contract or pipeline specification.
5. **Why 23 minutes?** Because the interface rises before the water reaches the oil outlet. It is the median over 12 simulated runs (surge and stuck valve). On the demo seed it was about 16 min on the older build (not re-run).
6. **How many alarms? Won't operators drown?** Ten advisories, one of them (ADV-110) only asks for a sight-glass look. Quiet 144 h: one advisory, 0.167 per 24 h in the round 4 sweep; 0 after the ADV-110 fix (`154c9ce`) and still 0 after leftover fixes (`11a9afb`). The proposal said about five. Since 3 Dec, while ADV-102 is active its consequences (ADV-101, 103, 105) are grouped under it, so in the demo the operator sees one top-level item, not four (ISA-18.2 logical suppression; they are still logged separately). There is no operator workload test (L10). A short 10-to-15-second Diagnostics look is now in the required 5-minute path, just after the security block; do not linger.
7. **What if DPT-101 drifts?** The twin cannot know alone: a drifting cell and a real water rise look the same. We ask the operator for a sight-glass reading and re-zero from it. With answers the error falls from 0.26 m to 0.061 m on 3 seeds (section 8.6) and **0.079 m on 6 seeds** after leftover fixes; without answers the false warnings stay (sections 6.7, 8.6).
8. **Why one DP transmitter and what does it cost?** It makes the interface observable. Our estimate is NGN 2.5 million for the transmitter and manifold (and 7,015,000 for the pilot kit), not a quote.
9. **Why not just buy a radar level or nucleonic profiler?** Those are real alternatives with better stated accuracy (Rosemount 5300 radar plus or minus 3 mm; Tracerco Profiler plus or minus 1%: section 6.2, datasheet figures as read by the research worker). They need new nozzles and hot work, which is the brownfield problem we address. We have not benchmarked against them.
10. **Is it safe? Can it affect the plant?** It is read-only and advisory; the code has no write path and a test forbids the twin importing the plant (`tests/test_step3_twin.py`). No OPC UA layer has been built, so the network security claim is a design intent, not a tested result (L14).
11. **Which standards?** Designed with ISA-18.2 alarm practice, ISA-101 screens, ISA-95 hierarchy, ISA/IEC 62443 zones, ISA-84 non-safety status. Not audited or certified (L15). Say "built to follow", not "compliant".
12. **What is original?** The combination: low-instrument design with an observability analysis, hybrid physics and filter, and honest uncertainty. Read-only advisory is not unique (owner's rule). Prior art exists for soft sensors and Kalman filters on separators (the research worker cited Arvoh et al. 2013 and an Indonesian Kalman filter paper).
13. **Does the ML matter?** Little. It improved average error in simulation, is worse than physics on the runs that matter in round 4 (0.575 vs 0.422 pp), and falls back to physics when confidence is low. Do not present it as the core.
14. **What about foam?** The twin learns the level-sensor offset and raises ADV-107 in simulation. On real air-water rig data the foam detector is blind about 70% of the time to avoid false alarms; we do not claim real foam detection (L5).
15. **What about emulsion?** Detected in simulation (ADV-108 at about 1.6 h, ADV-109 at about 2.55 h for the harder case). A 4 cm band is too thin to detect by pressure (physics). All emulsion parameters are assumed.
16. **What did you do after the proposal?** Section 6: foam fix, emulsion, carry-under, gas-oil ratio and well-switch handling, anti-chatter, valve check, sight-glass checks.
17. **What is not built?** Hardware-in-the-loop, user testing, DWSIM dynamic mode (deliberately left out; the static cross-check meets T4), field validation (section 10). OPC UA, Grafana/InfluxDB and the DWSIM static cross-check were built on 1 Dec as optional additions (`docs/ADDITIONS_RUNBOOK.md`).
18. **Why only one of you?** David Gilbert is co-author of the proposal; the owner plans to present alone (C5). Answer from the owner, not this file.
19. **Why was ISA's problem choice yours?** ISA did not assign the separator problem; we chose it. Do not suggest ISA proposed it.
20. **How much is it worth and who pays?** Costs are our estimates (section 4.6). No customer or business case has been tested.
21. **How do you handle a well switch or gas-oil ratio change?** Detector on the oil-to-gas ratio plus an announced `WELL-SEL` tag; both hold the carry-under warnings (section 6.5). Round 4: 0 false ADV-102 or ADV-109 in 30 runs.
22. **Can I try it?** The demo runs locally (`http://127.0.0.1:8000`); hosted status is unknown (C9). Nine scenarios in the dropdown; newer scenarios are in the evaluation harness only.

---

## 15. Contradictions and gaps found while building this file

| ID | What | Where | What to do |
| --- | --- | --- | --- |
| C1 | `PLAN.md` still says "design plan only, not yet built"; `README.md` and `docs/DAVID_BRIEFING.md/.docx` use 24 Nov numbers (six advisories, 72 tests, ML MAE 0.496 vs 2.707, lead 20.6 min, "DP drift not built"); `PROGRESS.md` stops at step 8; `docs/HOSTING.md` says not deployed | repo root and `docs/` | **David's briefing is out of date**; update or replace from this file before David or anyone relies on it |
| C2 | `results/evaluation.md` is the round 3 campaign (90 runs); the round 4 sweep (132 runs) is `evaluation_round4_dec1.md`; the round 4 sweep predates the ADV-110 tuning, so its ADV-110 counts (60 raises; quiet 1; GOR runs 13; checks 19) are superseded by `154c9ce` (0; 3; 12) and then leftover fixes `11a9afb` (0; 0; 13, no false ADV-108) | `results/` | Re-run the 132-run campaign and overwrite `results/evaluation*.md` |
| C3 | The 0.061 m figure is a **3-seed** mean from the sight-glass sensitivity (section 8.6, 12 h checks plus answering ADV-110). The 0.079 m figure is the **6-seed** check after leftover fixes (`c3976de`, section 6.9). They are not the same experiment. False ADV-108 in `dp_drift_with_checks` seed 1 is fixed (0 in 6 seeds). The leftover-fix numbers still come from a check on the affected sets, not a full 132-run campaign. | `results/findings-dec1.md`, section 8.6 | Quote 0.079 m (6 seeds) for the current code; quote 0.061 m only as the 3-seed sensitivity number. Full campaign still open (C2). |
| C4 | The website says the final is "TOP 5 STUDENTS"; the emails and brief say six finalists (20 to 6 to 2) | section 2 | Follow the emails; confirm with ISA if it matters |
| C5 | The 27 Nov confirmation (sent 16:50 WAT, after the 4:00 PM deadline) told ISA that David would attend; the owner now plans to present alone. The website allows individual or groups of up to 2. No ISA reply on David's passport photo was found | Gmail, section 2 | Owner to decide whether to tell ISA; the solo-presenter WhatsApp message to David is still open (parent knows) |
| C6 | The proposal's first-run script is not on the machine; the rebuilt simulator does not reproduce the proposal's numbers exactly (rebuild: 2% crossing at 2.03 h; proposal: 1.94 h, alarm at 1.61 h, RMS 0.051 m, max 0.142 m, config A RMS 0.52 m; what-if peak 1.046 m and 65.8 min above 2%) | `PLAN.md`, section 4 | Do not say the demo is the proposal's run; say it is a rebuild |
| C7 | Outreach emails claim "caught all 12 test upsets about 20 minutes early with no false alarms" (current median 23.0 min; the round 4 sweep had one ADV-110 check request in 144 quiet hours, 0 after the final fix) and "checked against Cranfield" (foam and data handling only) | section 11.1 | Use the precise wording in the pitch |
| C8 | Documented data uses vs code. **Update 1 Dec evening: 3W, Volve and UNIVPM are now used in evaluation-only runs (section 8.10, `results/real_inputs_eval.md`); still not used to set default simulator inputs or the demo. Zlobin is still unused.** Original gap: 3W, Volve, UNIVPM and Zlobin were downloaded and cited but not used to set simulator inputs. On 1 Dec, OG told Goodness that 3W shaped inflow surges, Volve set water-cut ranges and UNIVPM gave noise and faults; that was wrong (those uses are only stated as intentions in `data/README.md`) and has been corrected to him. | section 7.3 | Say only what sections 7.2 and 8.10 say. Do not say the demo or default simulator is shaped by them. Do not repeat the earlier claim. |
| C9 | `docs/HOSTING.md` says not deployed; Render emailed a failed deploy for service `septwin` (commit `29f579d`, 20:02 WAT). Whether a live demo exists is unknown; Render MCP needs a workspace id and was not queried | Gmail `1a232fcbaa8b3d2b` | Check Render before promising a link |
| C10 | `demo/REHEARSAL.md` timings (about 16 min lead on seed 2) and `demo/septwin-fallback.mp4` (3 min 43 s, 24 Nov) predate the 1 Dec upgrades | `demo/` | Re-run the rehearsal and re-record if used |
| C11 | Plant and twin share the same correlations (same-model test); the main campaign gives the twin the exact gas-oil ratio; the 5% gas-oil ratio sensitivity was run on 3 seeds once | `physics.py` | State in the pitch (L1) |
| C12 | 16-week plan has no start date; T4 now met by a static DWSIM cross-check (1 Dec) | section 4.7, 10 | Claim T4 as "met, simulated, static"; do not claim a DWSIM dynamic check |
| C13 | Ten advisories now; the proposal rationalised about five; ADV-110 is a check request, not a process alarm | section 6.1 | Explain in the pitch |
| C14 | The 23 Nov video submission is from owner memory notes only; no Gmail receipt found | section 2 | Confirm with the Google Form record |
| C15 | ML is worse than physics on crossed hazard runs in round 4 (0.575 vs 0.422 pp) though better on all runs (0.107 vs 0.162) | section 8.2 | Do not present ML as the core |
| C16 | The 30 Nov prep meeting, the round 1 build discussion and the NUPRC draft could not be read from the transcripts; they are known only from owner memory notes and the repo | section 2.3, 11 | Treat details as UNCERTAIN |
| C17 | Section 12 was empty in the first edition of this file because the research worker's six facts were not in the writer's working context. Filled the same evening (1 Dec, about 22:10 WAT) from the list the parent supplied, marked as not re-fetched. | section 12 | Closed for the six facts. Re-open only if a source is later found to be wrong. |
| C18 | ADV-104 (blow-by) is never exercised by any evaluation scenario (0 raises in every round 4 scenario; whether any scenario is capable of driving total level below 0.70 m was not checked) | section 8.3 | State as untested in evaluation, or add a scenario |
| C19 | Round 3 interface RMS (about 0.039 m) is inferred, not quoted from a source; the proposal target T1 is met only on quiet and hidden-hazard runs, not on foaming, level drift and DP drift | section 8.2 | Quote the round 4 figures only |
| C20 | `requirements.txt` lacks pandas and pyarrow, which the real-data scripts import; the local venv has them (pandas 3.1.2, pyarrow 26.0.1) | `requirements.txt` | Add them if the data scripts are to be reproducible |
| C21 | Resolved 1 Dec, 22:50 WAT: `septwin/addons/` is committed and described in `docs/ADDITIONS_RUNBOOK.md`; `/workspace/septwin-tools/` holds downloads only | repo | none |

---

## 16. Change log (append-only; newest at the bottom)

| Date and time (WAT) | Change | By |
| --- | --- | --- |
| 1 Dec 2026, evening | File created from the repo at commit `f01df5b`, the ISA emails, the proposal PDF, the video script and owner memory notes. Sections 1 to 16 written; section 12 left pending (C17); ADV-110 verification pending (C3) | OG (Grok Bot), delegated by the owner's request of 1 Dec |
| 1 Dec 2026, 22:10 WAT | Section 12 filled with the six industry facts checked by the research worker on 1 Dec (not re-fetched here), plus the "not usable" list. Section 7.3 and C8 updated: OG's 1 Dec claim that 3W, Volve and UNIVPM shaped simulator inputs was wrong and has been corrected to the owner. C17 closed. | OG (Grok Bot), same request |
| 1 Dec 2026, 22:40 WAT | Final ADV-110 result recorded (`154c9ce`, 84 tests pass): sections 6.9, 8.2, 8.3, 8.8, 10, 14, C2, C3, C7 and T3 updated. Quiet 144 h 1 to 0; gas-oil ratio and well-switch 13 to 3 ADV-110 in 30 runs, 0 ADV-102; `dp_drift_with_checks` 19 to 12; interface RMS 0.080 m over 6 seeds (earlier 0.061 m was 3 seeds per the findings); ADV-102 12 of 12, median 23.0 min; false ADV-109 0; one false ADV-108 remains (seed 1). | OG (Grok Bot), parent steering of 1 Dec |
| 1 Dec 2026, 22:50 WAT | Three optional additions committed (off by default, own commands; plain demo and its tests unchanged): (1) read-only OPC UA link, simulated plant server plus SepTwin reader feeding the same dashboard, identical values, timestamps, twin and what-if results to the direct path, writes refused at 3 layers; (2) InfluxDB 1.8 plus provisioned Grafana dashboard, rendered on the box (`results/grafana_dashboard.png`); (3) DWSIM 9.0.5 static cross-check: T4 met (0.014 m against 0.10 m); vessel oil 828 kg/m3 not 850, separator gas ratio 39.7 not 50 Sm3/m3. Plus a calibration profile (off by default) with a well-test procedure: against the DWSIM fluid, worst ADV-102 lead 8.4 to 15.7 min, interface RMS 0.058 to 0.028 m (0.014 m with brine); against the design fluid it adds bias and 3 to 6 false ADV-110 in 36 h, hence pilot-only (`results/calibration_eval.md`). **DWSIM dynamic mode deliberately left out** (owner's decision; static cross-check enough for the pitch). T4, L13, L14, section 10, Q17, C12, C21 updated. Runbook incl. Windows: `docs/ADDITIONS_RUNBOOK.md`. | Grok Bot executor, owner's "Build all three" (1 Dec) |
| 1 Dec 2026, 23:30 WAT | Real public data wired into evaluation: new section 8.10, sections 7.2, 7.3, 7.4, section 10 row and C8 updated. 3W slug period and waveform, Volve daily water cut and gas-oil ratio changes (12 x and 48 x time compression stated) and UNIVPM level recordings run through SepTwin on code at `b86d040`. Found: oscillating gas-oil ratio of 10% or more gives false alerts; carry-over early warning kept 72 of 72; UNIVPM checks noticed 2 of 21 valve faults. Evaluation-only; demo and existing tests unchanged. | OG (Grok Bot), owner-approved task |
| 2 Dec 2026, about 00:15 WAT | Leftover ADV-108 and ADV-110 results written into sections 6.7, 6.9, 8.2, 8.3, 8.6, 8.8, 14, C2 and C3 (`b86d040`, `c3976de`, `11a9afb`). Quiet 144 h still 0; gas-oil ratio and well-switch leftovers 3 to 0 ADV-110 in 30 runs; false ADV-108 in `dp_drift_with_checks` seed 1 fixed (0 in 6 seeds); ADV-110 in those 6 runs 12 to 13 (one needed third request on seed 2); interface RMS 0.079 m over 6 seeds. C3 closed on the 0.061 m vs 0.079 m point: 0.061 m was 3 seeds, 0.079 m is 6 seeds. Full pytest on this revision: 115 passed (106 in the main suite, 9 in `tests/test_real_inputs.py`). Full 132-run campaign still not re-run (C2). | OG (Grok Bot), leftover-fix close |
| 2 Dec 2026, about 01:00 WAT | Real-input evaluation rerun on `7f70114` after leftover fixes (`scripts/real_inputs_eval.py`, 1664 s). Every table number in `results/real_inputs_eval.md` and `.json` is unchanged vs `ccabf5b` (the earlier run at `b86d040`). Only wall-clock time changed (773 s then, 1664 s now). Section 8.10 and the section 10 row updated; the "re-run before quoting" caveat is closed. Full pytest on this revision: 115 passed, exit 0. | OG (Grok Bot), leftover-fix close |
| 2 Dec 2026, about 07:15 WAT | Diagnostics page (`septwin/demo/static/index.html`) updated to the current ten advisories: advisory set reads ADV-101 to ADV-110; the footnote names model-based advisories ADV-101, ADV-102, ADV-108 and ADV-109 (withheld under low confidence, ADV-106 raised instead); the tag table includes LIC-102.OP, and shows LG-101 or WELL-SEL when those tags are published. The 5-minute demo path is unchanged. Test: `test_diagnostics_page_lists_all_ten_advisories`. `docs/DEMO_SCRIPT.md` now allows Diagnostics in Q&A if a judge asks. | OG (Grok Bot), owner-approved Diagnostics fix |
| 2 Dec 2026, about 07:45 WAT | Diagnostics labels brought in line with ADV-101 to ADV-110 (see previous row). **Grafana view** button added to the plain demo: live dashboard if healthy, background start otherwise, saved PNG fallback labelled not live, Influx sink attached once InfluxDB is up. Required 5-minute click path unchanged. | OG (Grok Bot), owner-approved Grafana button |
| 2 Dec 2026, about 12:50 WAT | A short Diagnostics look (10 to 15 s) is now in the required 5-minute path, just after the security block. Combined rehearsal document: `docs/SEPTWIN_PITCH_AND_DEMO.docx` and `.pdf`. | OG (Grok Bot), owner-approved Diagnostics moment in the 5-minute path |
| 3 Dec 2026, about 03:50 WAT | Consequential alarm grouping built (sections 5.8, 6.1 note, 10, Q&A 6): ADV-101, 103 and 105 shown under ADV-102 while it is active; `consequential_of` field; switch `SEPTWIN_ALARM_GROUPING`; new `tests/test_alarm_grouping.py` (13 tests; full suite 134 passed). Demo run re-measured, times unchanged (ADV-102 01:34:55, ADV-103 01:35:58, ADV-105 01:37:26, ADV-101 01:42:47, true 2% 01:55:10). Screens `docs/deck_assets/screens/10_grouped_overview.png` and `11_grouped_why_flagged.png`. Same morning: the dashboard page is now responsive (no fixed 1920 x 1080 canvas): wraps header and banner, stacks Why it flagged and Diagnostics under 1500 px, body text 16 px or more, charts sized to their panel; checked at 1280 x 650 and 1366 x 700 (`docs/deck_assets/screens/fit_*.png`), no horizontal scroll. | OG (Grok Bot), owner-approved for the 8 AM pitch |
