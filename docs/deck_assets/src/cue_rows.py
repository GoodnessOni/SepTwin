# David's 8-minute cue sheet. Sources: deck.js speaker notes, talk_fixed.json, content.py DEMO (commit 578a597). No em dashes.
TITLE = "SepTwin: David's cue sheet for the 8 minutes"
SUB = ("3-minute talk (slides 1 to 13), 5-minute demo (live board, then slides 14 and 15), then 2 minutes of questions. "
       "Talk times are approximate (worked out from his word count at an even pace): move on Goodness's cue words, not the clock. "
       "Demo times are from the demo script; the demo clock starts at 0:00 on \"Let me show you\", so overall time = demo time + 3:00.")
SETUP = [
 "Server running on the laptop: PowerShell in the repo folder, then  $env:SEPTWIN_SESSION_FALLBACK=1   .venv\\Scripts\\python -m uvicorn septwin.demo.app:app --host 127.0.0.1 --port 8000",
 "Browser on http://127.0.0.1:8000, full screen (F11). Scenario Inflow surge, seed 2, speed 60x. Click Reset (plant time 00:00:01).",
 "Jump to 01:20:00:  curl.exe -s -X POST http://127.0.0.1:8000/api/session/step -H \"content-type: application/json\" -d \"{\\\"seconds\\\": 4799}\"",
 "Check the board: plant time 01:20:00, Overview tab, \"No active advisories\", status QUIET, 60x selected. Do not touch the board again until the demo.",
 "Deck open in presentation mode on slide 1, in front. The SepTwin browser tab is one Alt+Tab away. David has the mouse. Phone timer ready.",
]
HEAD = ["Time", "On screen", "Goodness says (cue)", "David clicks / does", "David should see"]
ROWS = [
 # ---- talk ----
 ["Before 0:00", "Slide 1: SEPTWIN, See the hidden oil-water line", "(walks up, no words)", "Nothing. Wait for his first word.", "Title slide."],
 ["0:00 to 0:10", "Slide 2: 2 AM. EMEKA.", "\"Picture Emeka, an operator at an older flow station...\"", "Advance to slide 2 on his first word.", "2 AM. EMEKA. Every number is green."],
 ["0:10 to 0:25", "Slide 3: THE LINE HE CAN'T SEE.", "\"Inside the separator, the oil-water line is rising...\"", "Advance.", "Tank picture, NOT ON HIS SCREEN."],
 ["0:25 to 0:55", "Slide 4: FOUND AT 8 AM. 0.5%", "\"Emeka finds out at 8 AM...\"", "Advance.", "0.5%, half a percent sediment and water."],
 ["0:55 to 1:10", "Slide 5: SO WE BUILT SEPTWIN.", "\"So we built SepTwin.\"", "Advance.", "A read-only digital twin..."],
 ["1:10 to 1:50", "Slide 6: AN ARTIFICIAL INTELLIGENCE (AI) POWERED DIGITAL TWIN.", "\"SepTwin is an AI-powered digital twin of the separator.\" (He names the differential pressure (DP) transmitter.)", "Advance.", "Three boxes with arrows."],
 ["1:50 to 2:10", "Slide 7: 23 MINUTES OF WARNING.", "\"Now replay Emeka's night with SepTwin.\"", "Advance.", "Why it flagged picture."],
 ["2:10 to 2:25", "Slide 8: WHAT CAN I DO ABOUT IT?", "\"Then Emeka asks, what can I do about it?\"", "Advance.", "What-if table picture."],
 ["2:25 to 2:30", "Slide 9: SEPTWIN NEVER WRITES TO THE PLANT.", "\"And SepTwin never writes to the plant.\"", "Advance.", "The plant, SepTwin, Emeka. READ-ONLY."],
 ["2:30 to 2:35", "Slide 10: BUILT TO FOLLOW INTERNATIONAL SOCIETY OF AUTOMATION (ISA) STANDARDS.", "\"It connects over Open Platform Communications (OPC) Unified Architecture...\"", "Advance.", "Five standard tiles."],
 ["2:35 to 2:45", "Slide 11: 1.4 cm", "\"We checked our fluid numbers against DWSIM...\"", "Advance.", "SIMULATED and STRESS-TESTED cards."],
 ["2:45 to 2:58", "Slide 12: ONE REAL STATION.", "\"What we need now is one real station.\"", "Advance.", "Not at 8 AM. At 2."],
 ["2:58 to 3:00", "Slide 13: LET ME SHOW YOU.", "\"Let me show you.\"", "Advance to slide 13, then on \"Let me show you\" press Alt+Tab to the SepTwin browser tab.", "Board on Overview, paused at 01:20:00."],
 # ---- demo ----
 ["3:00 to 3:40\n(demo 0:00 to 0:40)", "Board: Overview, then Separator", "\"Same night: Emeka, night shift...\" / \"laid out to follow ISA-101...\" / \"his real instruments...\" / \"The dashed line...\"", "On \"laid out to follow\", circle the grey Overview with the mouse. On \"his real instruments\", click Separator tab and point at the measured tags on the left. On \"The dashed line\", point at the dashed line and its band, then the estimated (EST) tags. Do NOT press Start yet.", "01:20:00. Dashed oil-water line about 0.62 m. Total level about 1.40 m."],
 ["3:40 to 4:05\n(demo 0:40 to 1:05)", "Board: Separator, running at 60x", "\"At 1:30, a surge comes from the wells...\" / \"1:35. ADV-102: water carry-over predicted...\"", "On \"At 1:30\", press Start (60x already selected). The moment the banner shows ADV-102 (plant time 01:34:55, about 15 seconds after Start), press Pause. Point at the banner.", "Banner: HIGH, unacknowledged (UNACK), ADV-102 Water carry-over predicted. Plant time 01:34:55."],
 ["4:05 to 4:45\n(demo 1:05 to 1:45)", "Board: Why it flagged tab", "\"Emeka asks: why?...\" / \"And the residuals...\"", "Click Why it flagged tab. Point in order: cause, Consequence, Time to 2% limit, PRIORITY HIGH and Max. time to respond, Suggested first actions. On \"the residuals\", scroll down to Contributing residuals, then scroll back up to Acknowledge. Do NOT press Acknowledge yet.", "Time to 2% water-in-oil limit 22 min. Max. time to respond 15 min."],
 ["4:45 to 4:55\n(demo 1:45 to 1:55)", "Board: Why it flagged", "\"Emeka presses Acknowledge...\"", "Press Acknowledge (never Hold for 30 min or Dismiss). If it is greyed out, move on.", "Banner changes from UNACK to acknowledged (ACKED)."],
 ["4:55 to 5:40\n(demo 1:55 to 2:40)", "Board: What-if tab", "\"What can he do?...\" / \"Do nothing, and on this run...\" / \"Choking reduces the whole well stream...\"", "Click What-if tab. Press Run simulated comparison ONCE (about 20 seconds; do not click again). On \"Choking the inflow\", point at the Choke column. If still computing at 5:35, go on.", "Do nothing: about 1.08 m, about 68 min above 2%. Choke 20%: about 0.75 m, 0 min, 0.2%."],
 ["5:40 to 6:10\n(demo 2:40 to 3:10)", "Board: Overview running, then Why it flagged", "\"Now suppose nobody acts...\" / \"In many control rooms, this is an alarm flood...\"", "Click Overview tab, press Start (60x). Press Pause at about 01:45:00 (about 10 seconds). Never past 01:50. Then click Why it flagged tab and point at Related advisories.", "01:35:58 grouping first appears. At 01:45:00 ADV-102 is the only top item; banner: \"Related: ADV-101, ADV-103, ADV-105\"."],
 ["6:10 to 6:50\n(demo 3:10 to 3:50)", "Board: Why it flagged (hands off)", "\"Can SepTwin hurt the plant? No...\" / \"As a second layer...\" / \"Because it can only read...\"", "Hands off. No phone, no new tab. If already 6:40, go to Diagnostics when Goodness looks at you.", "Board stays still."],
 ["Optional 10 s\n(only if 6:40 or earlier)", "Board: Grafana view (saved picture)", "\"It can also feed a standard Grafana dashboard. This is a saved view.\"", "Click Grafana view only now. Leave the picture up about 5 seconds, then click Close. If it says \"Starting Grafana...\" instead, skip it.", "Box \"Saved Grafana view (not live)\" with the dashboard picture."],
 ["6:50 to 7:05\n(demo 3:50 to 4:05)", "Board: Diagnostics tab", "\"And when SepTwin is unsure, it says so...\"", "Click Diagnostics tab. Point at Instrument health and data freshness, then Model health, row Twin confidence. On \"So, to sum up\", press Alt+Tab to the deck and go to slide 14.", "Tag table with ages; Twin confidence row."],
 ["7:05 to 8:00\n(demo 4:05 to 5:00)", "Slide 14: WHAT WE ASK.", "\"So, to sum up...\" / \"Every number you saw is simulated...\" / \"I am Goodness Oni, and with David Gilbert, this is SepTwin.\"", "Deck on slide 14. Hands off.", "Three cards: real station data, mentors, a pilot."],
 ["8:00 to 10:00", "Slide 15: SUMMARY", "Goodness answers the questions and answers (Q&A).", "On \"this is SepTwin\", go to slide 15 and leave it. Hands off. Question map: slide 15 speaker notes; full answers: SEPTWIN_PITCH_AND_DEMO.", "SEES, WARNS, ONLY READS, SIMULATED SO FAR, NEXT."],
]
BREAKS = [
 "Board frozen or will not load: switch to the Render window (https://septwin.onrender.com); Reset, Inflow surge, seed 2, 60x, Start, Pause near 01:20:00 (about 80 s). Goodness: \"Same night, on the hosted copy.\"",
 "Render also fails, or ADV-102 not there by 01:38 (check Inflow surge, seed 2): play demo/septwin-fallback.mp4; Goodness narrates.",
 "Behind at 5:40 (demo 2:40): skip the grouping run. Behind at 6:40 (demo 3:40): skip Grafana and Diagnostics. Never cut the recap, the ask or the closing line.",
]
