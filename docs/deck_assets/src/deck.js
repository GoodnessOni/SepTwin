const pptxgen = require("pptxgenjs");
const fs = require("fs");
const TALK = JSON.parse(fs.readFileSync("/workspace/deck_work/talk_fixed.json"));
const OUT = "/workspace/septwin-sim/docs/SEPTWIN_PITCH_DECK.pptx";
const I = "/workspace/deck_work/img/";
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; pres.author = "Goodness Oni"; pres.title = "SepTwin final pitch";
const TF = "Archivo Black", BF = "Montserrat";
const WHITE = "FFFFFF", SKY = "7CC4FF", GOLD = "FFC928", NAVY = "041030", INK = "E3ECFF", CARD = "0E3A9E", RED = "E8344E";
const W = 13.333, M = 0.7;
const T = (...ix) => ix.map(i => TALK[i]).join(" ");
const FT = { G: "Gas", O: "Oil", W: "Water" };
const FULL = { "ISA": "International Society of Automation", "IEC": "International Electrotechnical Commission", "OPC UA": "Open Platform Communications Unified Architecture", "OPC": "Open Platform Communications", "DPT-101": "Differential Pressure Transmitter 101", "LT-101": "Level Transmitter 101", "PT-101": "Pressure Transmitter 101", "TT-101": "Temperature Transmitter 101", "LG-101": "Level Gauge 101", "V-101": "Vessel 101", "AI": "artificial intelligence", "DP": "differential pressure", "EST": "estimated", "UNACK": "unacknowledged", "ACKED": "acknowledged", "NEITI": "Nigeria Extractive Industries Transparency Initiative", "Q&A": "questions and answers", "CPU": "central processing unit", "HDMI": "High-Definition Multimedia Interface" };
function fullOf(m) {
  if (m === "ISA/IEC 62443") return "International Society of Automation and International Electrotechnical Commission 62443";
  if (m.startsWith("ISA-")) return "International Society of Automation " + m.slice(4);
  if (m.startsWith("IEC ")) return "International Electrotechnical Commission " + m.slice(4);
  if (m.startsWith("ADV-")) return "Advisory " + m.slice(4);
  if (m.startsWith("FT-101")) return "Flow Transmitter 101 " + FT[m.slice(-1)];
  return FULL[m];
}
const PAT = /ISA\/IEC 62443|ISA-\d+(?:\.\d+)?|IEC \d+|\bISA\b|\bIEC\b|\bOPC UA\b|\bOPC\b|\bADV-\d+|\bDPT-101\b|\bLT-101\b|\bPT-101\b|\bTT-101\b|\bFT-101[GOW]\b|\bLG-101\b|\bV-101\b|\bAI\b|\bDP\b|\bEST\b|\bUNACK\b|\bACKED\b|\bNEITI\b|Q&A|\bCPU\b|\bHDMI\b/g;
function X(t) {
  t = t.replace("Open Platform Communications Unified Architecture (OPC UA)", "OPC UA");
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
const arrow = (s, x, y) => s.addShape(pres.shapes.RIGHT_ARROW, { x, y, w: 0.55, h: 0.55, fill: { color: GOLD }, line: { color: GOLD, width: 0 } });

// 1 Title
{ const s = slide("title.jpg");
  s.addText("SEPTWIN", { x: M, y: 1.6, w: 10, h: 1.5, fontFace: TF, fontSize: 96, color: WHITE, margin: 0 });
  s.addText("SEE THE HIDDEN OIL-WATER LINE", { x: M, y: 3.15, w: 11, h: 0.8, fontFace: TF, fontSize: 34, color: SKY, margin: 0 });
  s.addShape(pres.shapes.RECTANGLE, { x: M, y: 4.35, w: 1.1, h: 0.08, fill: { color: GOLD }, line: { color: GOLD, width: 0 } });
  s.addText("Goodness Oni  |  David Gilbert  |  University of Lagos", { x: M, y: 4.65, w: 11, h: 0.6, fontFace: BF, fontSize: 24, color: WHITE, margin: 0 });
  notes(s, "(No words on this slide.)", "Show while Goodness walks up. Move to slide 2 on his first word.");
}
// 2 Emeka
{ const s = slide("emeka.jpg");
  big(s, "2 AM.\nEMEKA.", { y: 1.4, fontSize: 72, h: 2.6 });
  line(s, "Every number is green.", { y: 4.3, fontSize: 32, color: GOLD });
  notes(s, T(0), "Next slide on: \"But inside the separator...\"");
}
// 3 Hidden line
{ const s = slide("bg2.png");
  big(s, "THE LINE HE\nCAN'T SEE.", { y: 1.3, fontSize: 52, w: 5.4, h: 2.0 });
  line(s, "Water starts leaving with the oil.", { y: 3.6, w: 5.0, h: 1.5 });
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
  big(s, "FOUND AT 8 AM.", { y: 0.9, fontSize: 44, h: 0.9, w: 6.5 });
  s.addText("0.5%", { x: M, y: 1.9, w: 6, h: 1.9, fontFace: TF, fontSize: 120, color: GOLD, margin: 0 });
  s.addText("Half a percent sediment and water. That's the limit.", { x: M, y: 3.85, w: 5.8, h: 1.0, fontFace: BF, fontSize: 24, bold: true, color: WHITE, margin: 0 });
  s.addText("The oil-water line is invisible.", { x: M, y: 4.95, w: 5.8, h: 0.6, fontFace: TF, fontSize: 24, color: SKY, margin: 0 });
  notes(s, T(2, 3, 4), "Next slide on: \"So we built SepTwin.\"");
}
// 5 What SepTwin is
{ const s = slide();
  big(s, "SO WE BUILT\nSEPTWIN.", { y: 1.1, fontSize: 52, w: 5.8, h: 1.95 });
  line(s, "A read-only digital twin for the separators already running.", { y: 3.2, w: 5.6, h: 1.6, fontSize: 26 });
  s.addText("Before the oil goes off specification.", { x: M, y: 4.85, w: 5.6, h: 1.0, fontFace: BF, fontSize: 24, bold: true, color: WHITE, margin: 0 });
  frame(s, I + "separator.png", 6.85, 1.6, 5.85, 5.85 * 9 / 16);
  notes(s, T(5, 6), "Next slide on: \"SepTwin is an AI-powered digital twin of the separator.\"");
}
// 6 How it works
{ const s = slide("bg2.png");
  big(s, "AN ARTIFICIAL INTELLIGENCE (AI) POWERED DIGITAL TWIN.", { y: 0.6, w: 12, h: 1.5, fontSize: 36 });
  const bw = 3.6, gap = 0.65, y = 2.5, h = 2.4;
  const items = ["The instruments it already has", "Physics + extended Kalman filter", "Machine learning sharpens the estimate"];
  items.forEach((t, i) => { const x = M + i * (bw + gap); box(s, x, y, bw, h, t, { fontSize: 26 }); if (i < 2) arrow(s, x + bw + 0.05, y + h / 2 - 0.27); });
  s.addText("Where the oil-water line is.", { x: M, y: 5.4, w: 12, h: 0.7, fontFace: TF, fontSize: 28, color: GOLD, margin: 0 });
  notes(s, T(7, 8) + "\n\nIn the demo: This is a soft sensor: SepTwin calculates the line from the readings the station already has, pressure, level and flows, and shows how sure it is. The real transmitters are hard sensors; the soft sensor is the physics model inside the Extended Kalman Filter (EKF), with machine learning (ML) refining water in oil. It is an estimate with an uncertainty band, never perfect.", "Next slide on: \"Now replay Emeka's night with SepTwin.\"");
}
// 7 Warning
{ const s = slide();
  big(s, "23 MINUTES\nOF WARNING.", { y: 1.0, fontSize: 52, w: 6.0, h: 1.95 });
  line(s, "Dump valve at full capacity. Act now.", { y: 3.1, w: 5.6, h: 1.3, fontSize: 28 });
  s.addText("Warned in 12 out of 12.", { x: M, y: 4.6, w: 5.8, h: 0.7, fontFace: TF, fontSize: 28, color: SKY, margin: 0 });
  frame(s, I + "why.png", 6.75, 1.3, 5.9, 5.9 * 700 / 1010);
  notes(s, T(9, 10), "Next slide on: \"Then Emeka asks, what can I do about it?\"");
}
// 8 What-if
{ const s = slide("bg2.png");
  big(s, "WHAT CAN I DO ABOUT IT?", { y: 0.7, w: 12, h: 0.9, fontSize: 42 });
  s.addText("Cut the inflow. The oil stays clean.", { x: M, y: 1.65, w: 12, h: 0.7, fontFace: BF, fontSize: 30, bold: true, color: GOLD, margin: 0 });
  const iw = 11.0, ih = iw * 600 / 1920;
  frame(s, I + "whatif.png", (W - iw) / 2, 2.75, iw, ih);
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
  notes(s, TALK[12].split(". ")[0] + ".\n\nStandards line (spoken in the demo security block, not in the talk): Following ISA/IEC 62443 and ISA-84, SepTwin sits outside the control and safety systems and can never write to the plant.", "Next slide on: \"It connects over OPC Unified Architecture...\"");
}
// 9b Standards
{ const s = slide("bg2.png");
  big(s, "BUILT TO FOLLOW INTERNATIONAL SOCIETY OF AUTOMATION (ISA) STANDARDS.", { y: 0.5, w: 12, h: 1.3, fontSize: 30 });
  const tiles = [["ISA-18.2", "ALARMS"], ["ISA-101", "SCREENS"], ["ISA/IEC 62443", "SECURITY"], ["ISA-95", "PLANT LEVELS"], ["ISA-84", "SAFETY"]];
  const tw = 3.75, th = 1.5, gx = 0.425;
  tiles.forEach((t, i) => {
    const row = i < 3 ? 0 : 1, col = i < 3 ? i : i - 3;
    const x0 = row === 0 ? M : M + (tw + gx) / 2;
    const x = x0 + col * (tw + gx), y = 1.95 + row * (th + 0.3);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: tw, h: th, rectRadius: 0.14, fill: { color: CARD, transparency: 15 }, line: { color: "3DA9FF", width: 1.5 } });
    s.addText(t[0], { x, y: y + 0.15, w: tw, h: 0.7, fontFace: TF, fontSize: 26, color: GOLD, align: "center", valign: "middle", margin: 0 });
    s.addText(t[1], { x, y: y + 0.85, w: tw, h: 0.5, fontFace: BF, fontSize: 24, bold: true, color: WHITE, align: "center", valign: "middle", margin: 0 });
  });
  s.addText("ISA/IEC: with the International Electrotechnical Commission (IEC)", { x: M, y: 5.4, w: 12, h: 0.6, fontFace: BF, fontSize: 24, bold: true, color: SKY, align: "center", margin: 0 });
  notes(s, TALK[12].split(". ").slice(1).join(". ") + "\n\nReference for Q&A (not part of the talk): We built SepTwin to follow five ISA standards. ISA-18.2 for the advisories: cause, consequence, action, priority and time to respond, with an on-delay and a deadband. ISA-101 for the screens: Overview, Separator, Trends, Diagnostics; grey when normal, colour only when something is wrong. ISA-95: the twin sits at Level 3, reads Levels 0 to 2, sends only summaries up, and uses tag names from the equipment hierarchy. ISA/IEC 62443: zones with one read-only conduit, read-only OPC UA, no write path. ISA-84 with IEC 61511: advisory only, outside the safety system, takes no risk-reduction credit; stopping the twin changes nothing. ISA-88 is not applicable because the separator is a continuous process. Built to follow, not audited or certified.", "Show this on \"It connects over OPC Unified Architecture...\" Next slide on: \"We checked our fluid numbers against DWSIM...\"");
}
// 10 Evidence
{ const s = slide("bg2.png");
  s.addText("1.4 cm", { x: M, y: 1.0, w: 6, h: 1.6, fontFace: TF, fontSize: 96, color: GOLD, margin: 0 });
  s.addText("Within 1.4 centimetres of DWSIM.", { x: M, y: 2.75, w: 5.8, h: 1.1, fontFace: BF, fontSize: 28, bold: true, color: WHITE, margin: 0 });
  s.addText("Real field data: Petrobras and Equinor's Volve.", { x: M, y: 4.1, w: 5.8, h: 1.2, fontFace: BF, fontSize: 24, bold: true, color: SKY, margin: 0 });
  frame(s, I + "trends.png", 6.85, 1.6, 5.85, 5.85 * 9 / 16);
  notes(s, T(13), "Next slide on: \"What we need now is one real station.\"");
}
// 11 Ask
{ const s = slide("ask.jpg");
  s.addText("ONE REAL STATION.", { x: M, y: 1.4, w: 12, h: 1.2, fontFace: TF, fontSize: 64, color: WHITE, margin: 0 });
  s.addText("One separator's data. From simulation to the field.", { x: M, y: 2.75, w: 12, h: 0.8, fontFace: BF, fontSize: 28, bold: true, color: INK, margin: 0 });
  s.addShape(pres.shapes.RECTANGLE, { x: M, y: 3.95, w: 0.1, h: 1.4, fill: { color: GOLD }, line: { color: GOLD, width: 0 } });
  s.addText("Not at 8 AM. At 2.", { x: M + 0.35, y: 3.95, w: 9, h: 1.4, fontFace: TF, fontSize: 44, color: GOLD, margin: 0, valign: "middle" });
  notes(s, T(14, 15), "Next slide on: \"Let me show you.\"");
}
// 12 Demo
{ const s = slide();
  s.addText("LET ME\nSHOW YOU.", { x: M, y: 1.6, w: 5.4, h: 2.6, fontFace: TF, fontSize: 52, color: WHITE, margin: 0, valign: "top" });
  frame(s, I + "overview0120.png", 6.2, 1.5, 6.5, 6.5 * 9 / 16);
  notes(s, T(16), "On \"Let me show you\", press Alt+Tab to the SepTwin board (Overview, paused at 01:20:00). Follow the DAVID CLICKS column in SEPTWIN_PITCH_AND_DEMO.");
}
// 13 Thanks
{ const s = slide("thanks.jpg");
  s.addText("THANK YOU.", { x: M, y: 1.3, w: 11, h: 1.3, fontFace: TF, fontSize: 80, color: WHITE, margin: 0 });
  s.addText("QUESTIONS?", { x: M, y: 2.65, w: 11, h: 0.9, fontFace: TF, fontSize: 44, color: SKY, margin: 0 });
  s.addShape(pres.shapes.RECTANGLE, { x: 0, y: 4.15, w: W, h: 2.5, fill: { color: "020A1F", transparency: 25 }, line: { color: "020A1F", transparency: 100 } });
  s.addText([{ text: "Photos via Wikimedia Commons, Creative Commons (CC) licences:", options: { breakLine: true } },
             { text: "W.carter (CC0, public domain); Glen Dillon (CC BY 3.0, Attribution);", options: { breakLine: true } },
             { text: "Program Executive Office, Assembled Chemical Weapons Alternatives (PEO ACWA) (CC BY 2.0, Attribution);", options: { breakLine: true } },
             { text: "Windfallengprojectsltd (CC BY-SA 4.0, Attribution-ShareAlike)" }],
    { x: M, y: 4.35, w: 12.3, h: 2.1, fontFace: BF, fontSize: 18, color: WHITE, margin: 0, paraSpaceAfter: 4, valign: "top" });
  notes(s, "Happy to take your questions.", "Only show this slide during Q&A if Goodness asks. Otherwise stay on the SepTwin board.");
}
pres.writeFile({ fileName: OUT }).then(f => console.log("wrote", f));
