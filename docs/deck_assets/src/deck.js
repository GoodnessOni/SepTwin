const pptxgen = require("pptxgenjs");
const fs = require("fs");
const TALK = JSON.parse(fs.readFileSync(require("path").join(__dirname, "talk_fixed.json")));
const OUT = "/workspace/septwin-sim/docs/SEPTWIN_PITCH_DECK.pptx";
const I = "/workspace/deck_work/img/";
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; pres.author = "Goodness Oni"; pres.title = "SepTwin final pitch";
const TF = "Archivo Black", BF = "Montserrat";
const WHITE = "FFFFFF", SKY = "7CC4FF", GOLD = "FFC928", NAVY = "041030", INK = "E3ECFF", CARD = "0E3A9E", RED = "E8344E";
const W = 13.333, M = 0.7;
const T = (...ix) => ix.map(i => TALK[i]).join(" ");
const FT = { G: "Gas", O: "Oil", W: "Water" };
const FULL = { "EKF": "Extended Kalman Filter", "ML": "machine learning", "RMS": "root mean square", "PLC": "programmable logic controller", "NNRA": "Nigerian Nuclear Regulatory Authority", "SPDC": "Shell Petroleum Development Company of Nigeria", "NOK": "Norwegian kroner", "UNIVPM": "Università Politecnica delle Marche", "SPE": "Society of Petroleum Engineers", "ATCE": "Annual Technical Conference and Exhibition", "JPT": "Journal of Petroleum Technology", "LIC-102": "Level Indicating Controller 102", "GOR": "gas-oil ratio", "ISA": "International Society of Automation", "IEC": "International Electrotechnical Commission", "OPC UA": "Open Platform Communications Unified Architecture", "OPC": "Open Platform Communications", "DPT-101": "Differential Pressure Transmitter 101", "LT-101": "Level Transmitter 101", "PT-101": "Pressure Transmitter 101", "TT-101": "Temperature Transmitter 101", "LG-101": "Level Gauge 101", "V-101": "Vessel 101", "AI": "artificial intelligence", "DP": "differential pressure", "EST": "estimated", "UNACK": "unacknowledged", "ACKED": "acknowledged", "NEITI": "Nigeria Extractive Industries Transparency Initiative", "Q&A": "questions and answers", "CPU": "central processing unit", "HDMI": "High-Definition Multimedia Interface" };
function fullOf(m) {
  if (m === "ISA/IEC 62443") return "International Society of Automation and International Electrotechnical Commission 62443";
  if (m.startsWith("ISA-")) return "International Society of Automation " + m.slice(4);
  if (m.startsWith("IEC ")) return "International Electrotechnical Commission " + m.slice(4);
  if (m.startsWith("ADV-")) return "Advisory " + m.slice(4);
  if (m.startsWith("FT-101")) return "Flow Transmitter 101 " + FT[m.slice(-1)];
  return FULL[m];
}
const PAT = /ISA\/IEC 62443|ISA-\d+(?:\.\d+)?|IEC \d+|\bISA\b|\bIEC\b|\bOPC UA\b|\bOPC\b|\bADV-\d+|\bDPT-101\b|\bLT-101\b|\bPT-101\b|\bTT-101\b|\bFT-101[GOW]\b|\bLG-101\b|\bV-101\b|\bAI\b|\bDP\b|\bEST\b|\bUNACK\b|\bACKED\b|\bNEITI\b|Q&A|\bCPU\b|\bHDMI\b|\bEKF\b|\bML\b|\bRMS\b|\bPLC\b|\bNNRA\b|\bSPDC\b|\bNOK\b|\bUNIVPM\b|\bSPE\b|\bATCE\b|\bJPT\b|\bLIC-102\b|\bGOR\b/g;
function X(t) {
  t = t.replace("Open Platform Communications Unified Architecture (OPC UA)", "OPC UA");
  for (const [a, b] of [["Extended Kalman Filter (EKF)", "EKF"], ["extended Kalman filter (EKF)", "EKF"], ["machine learning (ML)", "ML"], ["Machine learning (ML)", "ML"], ["root mean square (RMS)", "RMS"], ["Root mean square (RMS)", "RMS"], ["programmable logic controller (PLC)", "PLC"], ["Programmable logic controller (PLC)", "PLC"], ["Nigerian Nuclear Regulatory Authority (NNRA)", "NNRA"], ["nigerian nuclear regulatory authority (NNRA)", "NNRA"], ["Shell Petroleum Development Company of Nigeria (SPDC)", "SPDC"], ["shell Petroleum Development Company of Nigeria (SPDC)", "SPDC"], ["Norwegian kroner (NOK)", "NOK"], ["norwegian kroner (NOK)", "NOK"], ["Universit\u00e0 Politecnica delle Marche (UNIVPM)", "UNIVPM"], ["universit\u00e0 politecnica delle marche (UNIVPM)", "UNIVPM"], ["Society of Petroleum Engineers (SPE)", "SPE"], ["society of petroleum engineers (SPE)", "SPE"], ["Annual Technical Conference and Exhibition (ATCE)", "ATCE"], ["annual technical conference and exhibition (ATCE)", "ATCE"], ["Journal of Petroleum Technology (JPT)", "JPT"], ["journal of petroleum technology (JPT)", "JPT"], ["Level Indicating Controller 102 (LIC-102)", "LIC-102"], ["level indicating controller 102 (LIC-102)", "LIC-102"], ["gas-oil ratio (GOR)", "GOR"], ["Gas-oil ratio (GOR)", "GOR"], ["International Society of Automation (ISA)", "ISA"], ["International Electrotechnical Commission (IEC)", "IEC"]]) t = t.split(a).join(b);
  return t.replace(PAT, (m, off, str) => { let f = fullOf(m); const b = str.slice(0, off).trimEnd(); if ((b === "" || /[.:"?]$/.test(b)) && /^[a-z]/.test(f)) f = f[0].toUpperCase() + f.slice(1); return f + " (" + m + ")"; });
}

function slide(bg) { const s = pres.addSlide(); s.background = { path: I + (bg || "bg.png") }; return s; }
function notes(s, say, david) { s.addNotes(X("GOODNESS:\n" + say + (david ? "\n\nDAVID: " + david : ""))); }
function big(s, text, o = {}) {
  s.addText(text, Object.assign({ x: M, y: 1.2, w: 6.4, h: 2.4, fontFace: TF, fontSize: 54, color: WHITE, valign: "top", margin: 0, lineSpacingMultiple: 0.95 }, o));
}
function line(s, text, o = {}) {
  s.addText(text, Object.assign({ x: M, y: 4.2, w: 6.2, h: 1.2, fontFace: BF, fontSize: 28, bold: true, color: GOLD, valign: "top", margin: 0 }, o));
}
function frame(s, path, x, y, w, h) {
  s.addShape(pres.shapes.RECTANGLE, { x: x - 0.07, y: y - 0.07, w: w + 0.14, h: h + 0.14, fill: { color: "0B2A72" }, line: { color: "3DA9FF", width: 1.5 },
    shadow: { type: "outer", color: "000000", blur: 14, offset: 5, angle: 90, opacity: 0.45 } });
  s.addImage({ path, x, y, w, h });
}
function box(s, x, y, w, h, text, o = {}) {
  s.addText(text, Object.assign({ x, y, w, h, fontFace: BF, fontSize: 24, bold: true, color: WHITE, align: "center", valign: "middle", margin: 0.1,
    shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.14, fill: { color: CARD, transparency: 15 }, line: { color: "3DA9FF", width: 1.5 } }, o));
}
const STD_ROWS = [
  ["ISA-18.2", "Alarms", "every advisory has a cause, consequence, priority and response time; it stays until cleared."],
  ["ISA-101", "Screens", "grey when normal, colour only when wrong, so problems stand out."],
  ["ISA/IEC 62443", "Cybersecurity", "three zones (control, twin, enterprise), one read-only link."],
  ["ISA-95", "Plant levels", "SepTwin sits at Level 3: it reads, never controls."],
  ["ISA-84", "Safety", "SepTwin stays outside the safety path; the plant is as safe without it."],
];
function scr(s, lines, o = {}) {
  const arr = lines.map((l, i) => { const t = typeof l === "string" ? { t: l } : l;
    return { text: t.t, options: { color: t.c || WHITE, bold: true, breakLine: i < lines.length - 1, paraSpaceAfter: 10 } }; });
  s.addText(arr, Object.assign({ x: M, y: 2.0, w: 12, h: 4.9, fontFace: BF, fontSize: 24, valign: "top", margin: 0 }, o));
}
function dim(s, t) { s.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: W, h: 7.5, fill: { color: "020A1F", transparency: t }, line: { color: "020A1F", transparency: 100 } }); }
const arrow = (s, x, y) => s.addShape(pres.shapes.RIGHT_ARROW, { x, y, w: 0.55, h: 0.55, fill: { color: GOLD }, line: { color: GOLD, width: 0 } });

// 1 Title
{ const s = slide("title.jpg");
  s.addText("SEPTWIN", { x: M, y: 1.6, w: 10, h: 1.5, fontFace: TF, fontSize: 96, color: WHITE, margin: 0 });
  s.addText("SEE THE HIDDEN OIL-WATER LINE", { x: M, y: 3.15, w: 11, h: 0.8, fontFace: TF, fontSize: 34, color: SKY, margin: 0 });
  s.addText("Goodness Oni  |  David Gilbert  |  University of Lagos", { x: M, y: 4.65, w: 11, h: 0.6, fontFace: BF, fontSize: 24, color: WHITE, margin: 0 });
  notes(s, "(No words on this slide.)", "Show while Goodness walks up. Move to slide 2 on his first word.");
}
// 2 Emeka
{ const s = slide("emeka.jpg");
  big(s, "2 AM.\nEMEKA.", { y: 0.6, fontSize: 60, h: 2.2, w: 5.6 });
  scr(s, ["Picture Emeka, an operator at an older flow station, at 2 AM.", "Pressure is fine. Level is fine.", { t: "Every number is green.", c: GOLD }], { y: 3.0, w: 5.6, h: 4.0, fontSize: 26 });
  notes(s, T(0), "Next slide on: \"Inside the separator...\"");
}
// 3 Hidden line
{ const s = slide("bg2.png");
  big(s, "THE LINE HE\nCAN'T SEE.", { y: 0.5, fontSize: 44, w: 5.4, h: 1.6 });
  scr(s, ["Inside the separator, the oil-water line is rising,", "but it is not on his screen, or he cannot trust the reading.", { t: "Water leaves with the oil, the crude goes off-specification (off-spec), and he only finds out after.", c: GOLD }], { y: 2.3, w: 5.4, h: 4.9 });
  const vx = 6.3, vy = 1.0, vw = 6.4, vh = 4.6;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: vx, y: vy, w: vw, h: vh, rectRadius: 2.0, fill: { color: "0A2462" }, line: { color: "9CC9FF", width: 2.5 } });
  s.addText("GAS", { x: vx + 0.8, y: vy + 0.4, w: 2, h: 0.6, fontFace: TF, fontSize: 24, color: "9CC9FF", margin: 0 });
  s.addShape(pres.shapes.RECTANGLE, { x: vx + 0.4, y: vy + 1.5, w: vw - 0.8, h: 1.3, fill: { color: "B9851F" }, line: { color: "B9851F", width: 0 } });
  s.addText("OIL", { x: vx + 0.8, y: vy + 1.6, w: 1.0, h: 0.6, fontFace: TF, fontSize: 24, color: "2A1C00", margin: 0 });
  s.addShape(pres.shapes.RECTANGLE, { x: vx + 0.4, y: vy + 2.8, w: vw - 0.8, h: 1.3, fill: { color: "1E6FE0" }, line: { color: "1E6FE0", width: 0 } });
  s.addText("WATER", { x: vx + 0.8, y: vy + 3.25, w: 2.5, h: 0.6, fontFace: TF, fontSize: 24, color: WHITE, margin: 0 });
  s.addShape(pres.shapes.LINE, { x: vx + 0.2, y: vy + 2.8, w: vw - 0.4, h: 0, line: { color: GOLD, width: 4, dashType: "dash" } });
  s.addText("NOT ON HIS SCREEN", { x: vx + 1.95, y: vy + 2.12, w: 4.25, h: 0.6, fontFace: TF, fontSize: 24, color: NAVY, fill: { color: GOLD }, align: "center", valign: "middle", margin: 0 });
  s.addShape(pres.shapes.UP_ARROW, { x: vx + 2.2, y: vy + 2.9, w: 0.5, h: 1.05, fill: { color: GOLD }, line: { color: GOLD, width: 0 } });
  notes(s, T(1) + "\n\nIf asked: At many older stations, the oil-water line is not on the control-room screen, or the local reading is not trusted, so the station finds out late.", "Next slide on: \"Emeka finds out at 8 AM...\"");
}
// 4 Found at 8 AM
{ const s = slide("station.jpg");
  dim(s, 25);
  big(s, "FOUND AT 8 AM.", { y: 0.4, fontSize: 44, h: 0.9, w: 8 });
  s.addText("0.5%", { x: 9.3, y: 0.3, w: 3.4, h: 1.1, fontFace: TF, fontSize: 60, color: GOLD, margin: 0, align: "right" });
  scr(s, ["Emeka finds out at 8 AM, when the lab sample comes back. By then, that water has been flowing for hours.",
    { t: "It matters. In Nigeria, crude has to leave the export terminals with no more than half a percent sediment and water. That's from the Nigeria Extractive Industries Transparency Initiative (NEITI) audit.", c: GOLD },
    "Every drop of water Emeka missed has to be taken out somewhere downstream.",
    { t: "At many older stations, Emeka's night is normal. The oil-water line is invisible.", c: SKY }], { y: 1.6, h: 5.6 });
  notes(s, T(2, 3, 4), "Next slide on: \"So we built SepTwin.\"");
}
// 5 What SepTwin is
{ const s = slide();
  big(s, "SO WE BUILT\nSEPTWIN.", { y: 0.5, fontSize: 44, w: 5.9, h: 1.6 });
  scr(s, [{ t: "SepTwin is a read-only digital twin for the three-phase separators already running in older, brownfield flow stations.", c: GOLD },
    "It reads the plant's existing signals and tells the operator where the hidden oil-water line is and what to do,",
    "before the oil goes off specification."], { y: 2.3, w: 5.9, h: 5.0 });
  frame(s, I + "separator.png", 6.95, 2.3, 5.75, 5.75 * 700 / 1366);
  notes(s, T(5, 6), "Next slide on: \"SepTwin is an AI-powered digital twin of the separator.\"");
}
// 6 How it works
{ const s = slide("bg2.png");
  big(s, "AN ARTIFICIAL INTELLIGENCE (AI) POWERED DIGITAL TWIN.", { y: 0.4, w: 12, h: 1.1, fontSize: 28 });
  scr(s, ["SepTwin is an AI-powered digital twin of the separator.",
    { t: "It uses the instruments the station already has, plus a differential pressure (DP) transmitter, which measures the pressure difference from the top to the bottom of the tank.", c: GOLD },
    "It runs a physics model alongside an extended Kalman filter, a math engine that keeps correcting itself as new readings arrive,",
    { t: "then calculates the oil-water line every second and tells Emeka how sure it is, so he knows when to trust it.", c: SKY },
    "On top of that physics sits a machine learning model that sharpens the estimate of water in the oil."], { y: 1.6, h: 5.7 });
  notes(s, T(7, 8) + "\n\nIn the demo: This is a soft sensor: SepTwin calculates the line from the readings the station already has, pressure, level and flows, and shows how sure it is. The real transmitters are hard sensors; the soft sensor is the physics model inside the Extended Kalman Filter (EKF), with machine learning (ML) refining water in oil. It is an estimate with an uncertainty band, never perfect.", "Next slide on: \"Now replay Emeka's night with SepTwin.\"");
}
// 7 Warning
{ const s = slide();
  big(s, "23 MINUTES\nOF WARNING.", { y: 0.4, fontSize: 44, w: 6.0, h: 1.6 });
  scr(s, ["Now replay Emeka's night with SepTwin.",
    "At 2:20 AM, his screen shows an advisory: water carry-over predicted, with the reason.",
    { t: "Dump valve at full capacity. Act now.", c: GOLD },
    "That's 23 minutes of warning, before the water leaves: our median across every test case.",
    { t: "It warned in 12 out of 12.", c: SKY }], { y: 2.15, w: 5.9, h: 5.2 });
  frame(s, I + "why.png", 6.75, 2.2, 5.9, 5.9 * 640 / 1350);
  notes(s, T(9, 10), "Next slide on: \"Then Emeka asks, what can I do about it?\"");
}
// 8 What-if
{ const s = slide("bg2.png");
  big(s, "WHAT CAN I DO ABOUT IT?", { y: 0.4, w: 12, h: 0.9, fontSize: 42 });
  scr(s, [{ t: "SepTwin tries each option on a copy of the plant and shows him that cutting the inflow keeps the oil clean, before he touches anything.", c: GOLD }], { y: 1.4, h: 1.3 });
  const iw = 10.0, ih = iw * 470 / 1350;
  frame(s, I + "whatif.png", (W - iw) / 2, 2.95, iw, ih);
  notes(s, T(11), "Next slide on: \"And SepTwin never writes to the plant.\"");
}
// 9 Read-only
{ const s = slide();
  big(s, "SEPTWIN NEVER WRITES TO THE PLANT.", { y: 0.7, w: 12, h: 0.9, fontSize: 33 });
  const y = 2.3, h = 1.7, bw = 3.3;
  box(s, M, y, bw, h, "The plant", { fontSize: 30 });
  box(s, 5.02, y, bw, h, "SepTwin", { fontSize: 30 });
  box(s, 9.33, y, bw, h, "Emeka", { fontSize: 30 });
  arrow(s, 4.2, y + 0.58); arrow(s, 8.5, y + 0.58);
  s.addText("READ-ONLY", { x: M, y: 4.45, w: 12, h: 0.8, fontFace: TF, fontSize: 36, color: GOLD, margin: 0, align: "center" });
  notes(s, TALK[12].split(". ")[0] + ".\n\nStandards line (spoken in the demo security block, not in the talk): The code has no write path, and a test proves it. As a second layer, we built it to follow ISA/IEC 62443, the industrial cybersecurity standard of zones and conduits: three security zones (control, twin, enterprise), with one read-only link over OPC UA into SepTwin's zone, so far tested against a simulated server. Following ISA-84, the standard for the plant's separate safety systems (the last line of defence that trips the plant automatically), it stays outside the safety path: the plant is as safe without SepTwin as with it. We are built to follow these standards, not certified to them.", "Next slide on: \"It connects over OPC Unified Architecture...\"");
}
// 9b Standards
{ const s = slide("bg2.png");
  s.addText("BUILT TO FOLLOW THESE STANDARDS.", { x: M, y: 0.3, w: 12, h: 0.6, fontFace: TF, fontSize: 28, color: WHITE, margin: 0 });
  s.addText("International Society of Automation (ISA), with the International Electrotechnical Commission (IEC).", { x: M, y: 0.9, w: 12, h: 0.8, fontFace: BF, fontSize: 24, bold: true, color: SKY, margin: 0, valign: "top" });
  scr(s, [{ t: "It connects over Open Platform Communications (OPC) Unified Architecture, the industry's standard data link, read-only. Emeka stays in charge.", c: GOLD }], { y: 1.75, h: 1.2 });
  const rows = STD_ROWS;
  rows.forEach((r, i) => { const y = 3.02 + i * 0.885;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: M, y, w: 12, h: 0.82, rectRadius: 0.1, fill: { color: CARD, transparency: 15 }, line: { color: "3DA9FF", width: 1 } });
    s.addText(r[0], { x: M + 0.15, y, w: 2.65, h: 0.82, fontFace: TF, fontSize: 24, color: GOLD, margin: 0, valign: "middle" });
    s.addText([{ text: r[1] + ": ", options: { color: GOLD } }, { text: r[2], options: { color: WHITE } }], { x: M + 2.85, y, w: 9.05, h: 0.82, fontFace: BF, fontSize: 24, bold: true, margin: 0, valign: "middle" });
  });
  notes(s, TALK[12].split(". ").slice(1).join(". ") + "\n\nOn the slide, each standard: what it is, then how we applied it.\n" + STD_ROWS.map(r => "- " + r[0] + " (" + r[1].toLowerCase() + "): " + r[2]).join("\n") + "\n\nReference for Q&A (not part of the talk). Each standard: what it is, then what it made us do.\n- ISA-18.2: The alarm management standard: a life cycle for alarms, from an alarm philosophy through rationalising each alarm, design, operation, monitoring and change control, so operators get few, meaningful alarms. Made us: Every advisory has a cause, consequence, operator action, priority and time to respond, with on-delays and deadbands; designed suppression when confidence is low; related advisories grouped under the main one (consequential suppression); 0 advisories in 144 simulated quiet hours after the final fix.\n- ISA-101: The operator screen standard: how to design control-room screens (human-machine interfaces) so problems stand out, with a hierarchy of displays and calm colours. Made us: Screens go Overview, Separator, Trends, Diagnostics; grey when normal, colour only when something is wrong; estimates drawn with their own dashed marker and band.\n- ISA/IEC 62443: The industrial cybersecurity standard: split the control system into zones and allow traffic between them only through defined conduits, each with a target security level. Made us: three security zones (control, twin, enterprise); SepTwin sits in the twin zone with one read-only conduit over OPC UA; no write path in the code, and write attempts are refused and tested (against a simulated server); no inbound internet.\n- ISA-95: Splits a plant into five levels: 0 the process, 1 sensors and valves, 2 control, 3 operations software, 4 business systems. Made us: SepTwin sits at Level 3, reads Levels 0 to 2 through the control system, never controls, and sends only summaries up to Level 4; tag names follow the equipment hierarchy.\n- ISA-84 / IEC 61511: Functional safety: the plant's last line of defence, separate safety instrumented systems that trip or shut the plant down automatically. Made us: SepTwin stays outside the safety path: advisory only, it takes no risk-reduction credit, and the plant is as safe without it as with it.\n- ISA-88: Batch control: how to structure processes that run in batches, step by step. Made us: Not applicable: a separator is a continuous process. We say so rather than force it.\nWe are built to follow these standards, not audited or certified.", "Show this on \"It connects over OPC Unified Architecture...\" Next slide on: \"We checked our fluid numbers against DWSIM...\"");
}
// 10 Evidence
{ const s = slide("bg2.png");
  s.addText("1.4 cm", { x: M, y: 0.45, w: 3.7, h: 1.3, fontFace: TF, fontSize: 72, color: GOLD, margin: 0, valign: "middle" });
  s.addText("We checked our fluid numbers against DWSIM, a professional process simulator, and came within 1.4 centimetres.", { x: 4.5, y: 0.4, w: 8.2, h: 1.45, fontFace: BF, fontSize: 24, bold: true, color: WHITE, margin: 0, valign: "middle" });
  const card = (y, h) => s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: M, y, w: 12.0, h, rectRadius: 0.12, fill: { color: CARD, transparency: 20 }, line: { color: "3DA9FF", width: 1.5 } });
  card(2.0, 1.45);
  s.addText([{ text: "SIMULATED", options: { fontFace: TF, fontSize: 28, color: GOLD, breakLine: true } },
             { text: "Mean error 0.039 m, worst 0.102 m. No real separator data yet.", options: { fontFace: BF, fontSize: 24, bold: true, color: WHITE } }],
    { x: M + 0.3, y: 2.1, w: 11.4, h: 1.25, margin: 0, valign: "middle" });
  card(3.7, 2.55);
  s.addText([{ text: "STRESS-TESTED WITH REAL PUBLIC DATA", options: { fontFace: TF, fontSize: 28, color: GOLD, breakLine: true } },
             { text: "Petrobras 3W well slugging. Equinor Volve water cut and gas-oil ratio.", options: { fontFace: BF, fontSize: 24, bold: true, color: WHITE, breakLine: true } },
             { text: "Cranfield University PRONTO and Università Politecnica delle Marche (UNIVPM) level signals.", options: { fontFace: BF, fontSize: 24, bold: true, color: WHITE } }],
    { x: M + 0.3, y: 3.8, w: 11.4, h: 2.35, margin: 0, valign: "middle", paraSpaceAfter: 4 });
  s.addText("None has a real oil-water line.", { x: M, y: 6.45, w: 12, h: 0.6, fontFace: BF, fontSize: 24, bold: true, color: SKY, margin: 0 });
  notes(s, T(13) + "\n\nIf asked about evidence: Our accuracy results are simulated: mean error 0.039 m, worst 0.102 m, and there is no real separator data yet. We stress-tested SepTwin with real public data: Petrobras 3W real well slugging, replayed as inflow (periods 47 to 104 minutes); Equinor Volve real water-cut and gas-oil ratio changes; and Cranfield University PRONTO and UNIVPM laboratory level signals. None has a real oil-water line. DWSIM is a free, open-source chemical process simulator. Say \"no real separator data\", never \"no real data\".", "Next slide on: \"What we need now is one real station.\"");
}
// 11 Ask
{ const s = slide("ask.jpg");
  s.addText("ONE REAL STATION.", { x: M, y: 1.4, w: 12, h: 1.2, fontFace: TF, fontSize: 64, color: WHITE, margin: 0 });
  s.addText("What we need now is one real station. One separator's data, to take SepTwin from simulation to the field.", { x: M, y: 2.7, w: 12, h: 1.2, fontFace: BF, fontSize: 28, bold: true, color: INK, margin: 0 });
  s.addText("Because Emeka shouldn't find out at 8 AM what SepTwin can tell him at 2.", { x: M, y: 4.2, w: 12, h: 1.6, fontFace: TF, fontSize: 36, color: GOLD, margin: 0, valign: "middle" });
  notes(s, T(14, 15), "Next slide on: \"Let me show you.\"");
}
// 12 Demo
{ const s = slide();
  s.addText("LET ME\nSHOW YOU.", { x: M, y: 1.6, w: 5.4, h: 2.6, fontFace: TF, fontSize: 52, color: WHITE, margin: 0, valign: "top" });
  frame(s, I + "overview0120.png", 6.2, 1.6, 6.5, 6.5 * 700 / 1350);
  notes(s, T(16), "On \"Let me show you\", press Alt+Tab to the SepTwin board (Overview, paused at 01:20:00). Follow the DAVID CLICKS column in SEPTWIN_PITCH_AND_DEMO. At demo 4:05 (\"So, to sum up\") come back to the deck: slide 14.");
}
// 14 What we ask (end of the demo)
{ const s = slide("bg2.png");
  s.addText("WHAT WE ASK.", { x: M, y: 0.3, w: 12, h: 0.8, fontFace: TF, fontSize: 44, color: WHITE, margin: 0 });
  scr(s, ["At many older stations the oil-water line is not on the control-room screen, so the station finds out at 8 AM.",
    { t: "SepTwin estimates that line from the instruments already there plus one differential pressure (DP) transmitter, warned about 20 minutes early on this run and in 12 of 12 simulated cases, and never writes to the plant.", c: SKY }], { y: 1.15, h: 2.45 });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: M, y: 3.82, w: 12, h: 2.4, rectRadius: 0.12, fill: { color: CARD, transparency: 15 }, line: { color: "3DA9FF", width: 1.5 } });
  s.addText([{ text: "Every number you saw is simulated.", options: { color: WHITE, breakLine: true } },
    { text: "1  ", options: { color: GOLD } }, { text: "Real station data.", options: { color: WHITE, breakLine: true } },
    { text: "2  ", options: { color: GOLD } }, { text: "Mentors to review our alarm design and security zones.", options: { color: WHITE, breakLine: true } },
    { text: "3  ", options: { color: GOLD } }, { text: "A pilot: one DP transmitter at one station, read-only beside the operators. Pilot kit \u20A67,015,000: our estimate, not a quote.", options: { color: WHITE } }],
    { x: M + 0.25, y: 3.9, w: 11.5, h: 2.25, fontFace: BF, fontSize: 24, bold: true, margin: 0, valign: "top", paraSpaceAfter: 6 });
  s.addText("I am Goodness Oni, and with David Gilbert, this is SepTwin.", { x: M, y: 6.45, w: 12.2, h: 0.75, fontFace: TF, fontSize: 24, color: GOLD, margin: 0 });
  notes(s, "(Demo block 4:05, spoken while this slide is up.)\nSo, to sum up. At many older stations the oil-water line is not on the control-room screen, so the station finds out at 8 AM. SepTwin estimates that line from the instruments already there plus one DP transmitter, warned about 20 minutes early on this run and in 12 of 12 simulated cases, and never writes to the plant.\nEvery number you saw is simulated. So first, we ask for real station data. Second, mentors to review our alarm design and security zones. Third, a pilot: one DP transmitter at one station, read-only beside the operators. We estimate the pilot kit at 7,015,000 naira: our estimate, not a quote.\nI am Goodness Oni, and with David Gilbert, this is SepTwin.\n\nCost breakdown if asked (SEPTWIN_MASTER 4.6, planning estimates, not vendor quotes): industrial fanless edge PC 1,500,000; industrial firewall or one-way gateway 1,200,000; uninterruptible power supply, enclosure, cabling and switch 600,000; control-room monitor 300,000; DP transmitter with manifold 2,500,000; contingency 15% 915,000; total 7,015,000 naira. Installation labour not included. Never call it cheap.", "On \"So, to sum up\" (demo 4:05), Alt+Tab from the SepTwin board back to the deck and show this slide. When the questions start, go to slide 15.");
}
// 15 Summary (during questions)
{ const s = slide("thanks.jpg");
  s.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: W, h: 7.5, fill: { color: "020A1F", transparency: 22 }, line: { color: "020A1F", transparency: 100 } });
  s.addText("SUMMARY", { x: M, y: 0.35, w: 12, h: 0.85, fontFace: TF, fontSize: 44, color: WHITE, margin: 0 });
  const chunks = [["SEES ", "the hidden oil-water line, from the instruments already there plus one transmitter."],
    ["WARNS ", "about 20 minutes early, in 12 of 12 simulated cases, as one grouped problem, not a flood."],
    ["ONLY READS: ", "it never writes to the plant. Built to follow International Society of Automation (ISA) standards."],
    ["SIMULATED SO FAR: ", "mean error 0.039 m, worst 0.102 m; stress-tested with real public data (Petrobras 3W, Equinor Volve, Cranfield PRONTO, UNIVPM)."],
    ["NEXT: ", "real station data, mentors, and a pilot kit we estimate at \u20A67,015,000."]];
  chunks.forEach((c, i) => s.addText([{ text: c[0], options: { bold: true, color: GOLD } }, { text: c[1], options: { bold: true, color: WHITE } }],
    { x: M, y: [1.35, 2.35, 3.35, 4.35, 5.8][i], w: 12.0, h: i === 3 ? 1.35 : 0.92, fontFace: BF, fontSize: 24, margin: 0, valign: "middle" }));
  notes(s, "(No script. Leave this slide up for all questions; point at the chunk that answers.)\n\nHidden map, question to chunk:\n- How accurate is it? Is it real? -> SIMULATED SO FAR (mean 0.039 m, worst 0.102 m; no real separator data yet).\n- Did you use any real data? -> SIMULATED SO FAR, \"stress-tested with real public data\" (Petrobras 3W, Equinor Volve, Cranfield University PRONTO, UNIVPM; none has a real oil-water line).\n- How early does it warn? -> WARNS (about 20 minutes on the demo run; median 23 minutes, 12 of 12 simulated).\n- Won't operators drown in alarms? -> WARNS, \"one grouped problem, not a flood\" (ten advisories defined; 0 in 144 simulated quiet hours after the final fix; ADV-101, ADV-103 and ADV-105 grouped under ADV-102, following ISA-18.2 consequential suppression).\n- Why not radar, a nucleonic profiler or a commercial twin? -> SEES, \"instruments already there plus one transmitter\" (radar and nucleonic need new nozzles and hot work, nucleonic needs an NNRA licence; commercial options exist and are more proven; SepTwin targets the low-instrument case).\n- Is it safe? Can it affect the plant? -> ONLY READS (the code has no write path and a test proves it; three security zones are a second layer; OPC UA tested only against a simulated server).\n- Doesn't Acknowledge control the plant? -> ONLY READS (No. It only records that Emeka has seen it; it changes nothing in the plant and the advisory stays until the problem clears. No write path in the code, and a test proves it. On top of that, built to follow ISA/IEC 62443: three security zones with a read-only connection.)\n- What is consequential alarm grouping? -> WARNS (under ISA-18.2, alarms caused by the same root problem are shown under the main one, so the operator sees one problem; each is still logged with its own time).\n- What else can it catch? -> SEES/WARNS (the scenario menu also has a stuck dump valve, foaming, level transmitter drift, DP drift, slugging and a communications freeze (comms freeze); all simulated).\n- Why 0.85 m on, 0.80 m off? -> WARNS (a deadband so ADV-101 does not flicker; 0.80 m is a margin below the trigger, not a safe level).\n- Which standards? -> ONLY READS, \"Built to follow ISA standards\" (ISA-18.2, ISA-101, ISA/IEC 62443, ISA-95, ISA-84; not audited or certified).\n- What does it cost? -> NEXT, \"pilot kit we estimate at 7,015,000 naira\" (our estimate, not a quote; never call it cheap).\n- What is the next step? What do you need? -> NEXT, \"real station data\" first.\n\nOn the slide, the SIMULATED SO FAR line names the four public datasets: Petrobras 3W, Equinor Volve, Cranfield University PRONTO and UNIVPM.\n\nPhoto credits are in the rehearsal document (Image credits, at the end) and in docs/deck_assets/CREDITS.md.", "Show this slide when the questions start, after \"this is SepTwin.\" Leave it up. Hands off.");
}
pres.writeFile({ fileName: OUT }).then(f => console.log("wrote", f));
