const pptxgen = require("pptxgenjs");
const fs = require("fs");
const TALK = JSON.parse(fs.readFileSync("/workspace/deck_work/talk_fixed.json"));
const CLEAN = process.env.CLEAN === "1";
const OUT = process.env.OUT || "/workspace/septwin-sim/docs/SEPTWIN_PITCH_DECK.pptx";
const I = "/workspace/deck_work/img/";
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; pres.author = "Goodness Oni"; pres.title = "SepTwin final pitch";
const TF = "Archivo Black", BF = "Montserrat";
const WHITE = "FFFFFF", SKY = "7CC4FF", GOLD = "FFC928", NAVY = "041030", INK = "D6E2FF", CARD = "0E3A9E", RED = "E8344E";
const W = 13.333, M = 0.6;

function strip(s, text, n) {
  if (CLEAN) { s.addText(String(n), { x: 12.3, y: 6.95, w: 0.5, h: 0.3, fontFace: BF, fontSize: 9, color: "8FA8D8", align: "right", margin: 0 }); return; }
  s.addShape(pres.shapes.RECTANGLE, { x: 0, y: 6.3, w: W, h: 1.2, fill: { color: "020A1F", transparency: 12 }, line: { color: "020A1F", transparency: 100 } });
  s.addShape(pres.shapes.RECTANGLE, { x: 0, y: 6.3, w: W, h: 0.03, fill: { color: GOLD }, line: { color: GOLD, width: 0 } });
  s.addText("GOODNESS SAYS", { x: M, y: 6.45, w: 1.5, h: 0.27, fontFace: BF, fontSize: 8, bold: true, color: NAVY, fill: { color: GOLD }, align: "center", valign: "middle", margin: 0 });
  s.addText(text, { x: 2.3, y: 6.38, w: 10.0, h: 1.05, fontFace: BF, fontSize: 10, italic: true, color: INK, valign: "top", margin: 0.02, paraSpaceAfter: 2 });
  s.addText(String(n), { x: 12.4, y: 6.45, w: 0.4, h: 0.27, fontFace: BF, fontSize: 9, color: "8FA8D8", align: "right", margin: 0 });
}
function kicker(s, text, y = 0.55, color = GOLD, x = M) {
  s.addText(text, { x, y, w: 7, h: 0.3, fontFace: BF, fontSize: 11, bold: true, color, charSpacing: 3, margin: 0 });
}
function title(s, text, opts = {}) {
  s.addText(text, Object.assign({ x: M, y: 0.9, w: 7.2, h: 1.4, fontFace: TF, fontSize: 36, color: WHITE, valign: "top", margin: 0, lineSpacingMultiple: 0.95 }, opts));
}
function frame(s, path, x, y, w, h) {
  s.addShape(pres.shapes.RECTANGLE, { x: x - 0.06, y: y - 0.06, w: w + 0.12, h: h + 0.12, fill: { color: "0B2A72" }, line: { color: "3DA9FF", width: 1.25 },
    shadow: { type: "outer", color: "000000", blur: 12, offset: 4, angle: 90, opacity: 0.45 } });
  s.addImage({ path, x, y, w, h });
}
function chip(s, text, x, y, w, opts = {}) {
  s.addText(text, Object.assign({ x, y, w, h: 0.46, fontFace: BF, fontSize: 13, bold: true, color: WHITE, align: "center", valign: "middle", margin: 0.05,
    shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.12, fill: { color: CARD, transparency: 15 }, line: { color: "3DA9FF", width: 1 } }, opts));
}
function stat(s, big, label, x, y, w, color = GOLD) {
  s.addText(big, { x, y, w, h: 0.8, fontFace: TF, fontSize: 40, color, margin: 0, valign: "bottom" });
  s.addText(label, { x, y: y + 0.82, w, h: 0.6, fontFace: BF, fontSize: 12, color: INK, margin: 0, valign: "top" });
}
function slide(bg) { const s = pres.addSlide(); s.background = { path: I + (bg || "bg.png") }; return s; }
function notes(s, say, david) { s.addNotes("GOODNESS SAYS:\n" + say + (david ? "\n\nDAVID: " + david : "")); }
const T = (...ix) => ix.map(i => TALK[i]).join(" ");
let n = 0;

// 1 Title
{ const s = slide("title.jpg"); n++;
  s.addText("DIGITAL TWIN FOR INDUSTRIAL OPERATIONS", { x: M, y: 1.0, w: 4.9, h: 0.38, fontFace: BF, fontSize: 11, bold: true, color: WHITE, fill: { color: RED }, align: "center", valign: "middle", margin: 0, charSpacing: 1 });
  s.addText("SEPTWIN", { x: M, y: 1.55, w: 9, h: 1.3, fontFace: TF, fontSize: 80, color: WHITE, margin: 0 });
  s.addText("SEE THE HIDDEN OIL-WATER LINE", { x: M, y: 2.9, w: 10, h: 0.7, fontFace: TF, fontSize: 30, color: SKY, margin: 0 });
  s.addText("A read-only digital twin for three-phase production separators", { x: M, y: 3.65, w: 9, h: 0.5, fontFace: BF, fontSize: 18, color: INK, margin: 0 });
  s.addShape(pres.shapes.RECTANGLE, { x: M, y: 4.55, w: 0.9, h: 0.06, fill: { color: GOLD }, line: { color: GOLD, width: 0 } });
  s.addText([{ text: "ISA Nigeria Next-Gen Automation Challenge  |  Final pitch  |  3 December 2026", options: { breakLine: true } },
             { text: "Goodness Oni and David Gilbert  |  University of Lagos" }],
    { x: M, y: 4.75, w: 10, h: 0.75, fontFace: BF, fontSize: 13, color: WHITE, margin: 0, paraSpaceAfter: 4 });
  const say = "(No words on this slide. David moves to slide 2 as Goodness begins.)";
  strip(s, say, n); notes(s, say, "Show this while Goodness walks up. Advance to slide 2 on his first word.");
}
// 2 Emeka
{ const s = slide("emeka.jpg"); n++;
  kicker(s, "2 AM  |  A FLOW STATION IN THE NIGER DELTA", 0.9);
  title(s, "EVERY NUMBER\nIS GREEN.", { y: 1.35, fontSize: 48, h: 1.9, w: 6.5 });
  chip(s, "Pressure: fine", M, 3.55, 2.6); chip(s, "Level: fine", M + 2.8, 3.55, 2.4);
  chip(s, "Oil-water line: not on his screen", M, 4.2, 5.2, { fill: { color: "3A2A00", transparency: 10 }, line: { color: GOLD, width: 1.5 }, color: GOLD });
  s.addText("Meet Emeka, the night-shift operator.", { x: M, y: 5.0, w: 6, h: 0.4, fontFace: BF, fontSize: 14, italic: true, color: INK, margin: 0 });
  strip(s, T(0), n); notes(s, T(0), "Next slide on: \"But inside the separator...\"");
}
// 3 Hidden line (diagram)
{ const s = slide("bg2.png"); n++;
  kicker(s, "INSIDE THE SEPARATOR", 0.9);
  title(s, "THE LINE HE\nCAN'T SEE.", { y: 1.35, fontSize: 44, h: 1.8, w: 5.4 });
  s.addText([{ text: "More water arrives from the wells.", options: { breakLine: true } }, { text: "The oil-water line rises.", options: { breakLine: true } }, { text: "Water starts leaving with the oil." }],
    { x: M, y: 3.35, w: 5.0, h: 1.4, fontFace: BF, fontSize: 16, color: INK, margin: 0, paraSpaceAfter: 8 });
  // vessel
  const vx = 6.4, vy = 1.55, vw = 6.1, vh = 3.6;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: vx, y: vy, w: vw, h: vh, rectRadius: 1.6, fill: { color: "0A2462" }, line: { color: "9CC9FF", width: 2 } });
  s.addText("GAS", { x: vx + 0.5, y: vy + 0.25, w: 2, h: 0.4, fontFace: BF, fontSize: 12, bold: true, color: "9CC9FF", margin: 0 });
  s.addShape(pres.shapes.RECTANGLE, { x: vx + 0.35, y: vy + 1.25, w: vw - 0.7, h: 0.95, fill: { color: "B9851F", transparency: 10 }, line: { color: "B9851F", width: 0 } });
  s.addText("OIL", { x: vx + 0.6, y: vy + 1.3, w: 2, h: 0.4, fontFace: BF, fontSize: 12, bold: true, color: "2A1C00", margin: 0 });
  s.addShape(pres.shapes.RECTANGLE, { x: vx + 0.35, y: vy + 2.2, w: vw - 0.7, h: 1.0, fill: { color: "1E6FE0" }, line: { color: "1E6FE0", width: 0 } });
  s.addText("WATER", { x: vx + 0.6, y: vy + 2.6, w: 2, h: 0.4, fontFace: BF, fontSize: 12, bold: true, color: WHITE, margin: 0 });
  s.addShape(pres.shapes.LINE, { x: vx + 0.2, y: vy + 2.2, w: vw - 0.4, h: 0, line: { color: GOLD, width: 3, dashType: "dash" } });
  s.addText("Oil-water line: no instrument", { x: vx + 2.4, y: vy + 1.78, w: 3.4, h: 0.36, fontFace: BF, fontSize: 12, bold: true, color: NAVY, fill: { color: GOLD }, align: "center", valign: "middle", margin: 0 });
  s.addShape(pres.shapes.UP_ARROW, { x: vx + 1.9, y: vy + 2.25, w: 0.38, h: 0.8, fill: { color: GOLD }, line: { color: GOLD, width: 0 } });
  s.addText("More water in", { x: vx - 0.05, y: vy + 3.75, w: 2.6, h: 0.35, fontFace: BF, fontSize: 12, color: INK, margin: 0 });
  s.addText("Oil out, now carrying water", { x: vx + 2.9, y: vy + 3.75, w: 3.2, h: 0.35, fontFace: BF, fontSize: 12, color: INK, align: "right", margin: 0 });
  s.addText("Simplified drawing of a three-phase separator", { x: vx, y: vy + 4.15, w: vw, h: 0.3, fontFace: BF, fontSize: 9, color: "8FA8D8", align: "center", margin: 0 });
  strip(s, T(1), n); notes(s, T(1), "Next slide on: \"Emeka finds out at 8 AM...\"");
}
// 4 Found at 8 AM
{ const s = slide("station.jpg"); n++;
  kicker(s, "FOUND AT 8 AM, WHEN THE LAB SAMPLE COMES BACK", 0.9);
  s.addText("0.5%", { x: M, y: 1.35, w: 6, h: 1.6, fontFace: TF, fontSize: 110, color: GOLD, margin: 0 });
  s.addText("the most sediment and water crude may carry when it leaves Nigeria's export terminals (NEITI audit)", { x: M, y: 3.05, w: 5.7, h: 0.9, fontFace: BF, fontSize: 15, color: WHITE, margin: 0 });
  s.addText("At many older stations, the oil-water line is invisible.", { x: M, y: 4.25, w: 5.7, h: 0.8, fontFace: TF, fontSize: 18, color: SKY, margin: 0 });
  s.addText("Photo: an oil production facility", { x: 9.75, y: 5.8, w: 3.0, h: 0.3, fontFace: BF, fontSize: 9, color: WHITE, align: "center", valign: "middle", margin: 0, fill: { color: "020A1F", transparency: 25 } });
  strip(s, T(2, 3, 4), n); notes(s, T(2, 3, 4), "Next slide on: \"So we built SepTwin.\"");
}
// 5 One-liner
{ const s = slide(); n++;
  kicker(s, "SO WE BUILT SEPTWIN", 0.9);
  s.addText("A read-only digital twin for the three-phase separators already running in older, brownfield flow stations.", { x: M, y: 1.35, w: 5.6, h: 2.2, fontFace: TF, fontSize: 24, color: WHITE, margin: 0, valign: "top" });
  s.addText([{ text: "Reads the signals the plant already has.", options: { breakLine: true } },
             { text: "Shows where the hidden oil-water line is.", options: { breakLine: true } },
             { text: "Says what to do, before the oil goes off specification." }],
    { x: M, y: 3.75, w: 5.6, h: 1.5, fontFace: BF, fontSize: 15, color: GOLD, bold: true, margin: 0, paraSpaceAfter: 8 });
  frame(s, I + "separator.png", 6.75, 1.45, 6.0, 3.375);
  s.addText("SepTwin separator screen, simulated run", { x: 6.75, y: 4.95, w: 6.0, h: 0.3, fontFace: BF, fontSize: 9, color: "8FA8D8", align: "center", margin: 0 });
  strip(s, T(5, 6), n); notes(s, T(5, 6), "Next slide on: \"SepTwin is an AI-powered digital twin of the separator.\"");
}
// 6 How it works
{ const s = slide("bg2.png"); n++;
  kicker(s, "HOW IT WORKS", 0.6);
  title(s, "PHYSICS FIRST. MACHINE LEARNING ON TOP.", { y: 0.95, w: 12, h: 0.8, fontSize: 32 });
  const cards = [
    ["01", "Existing signals", "Pressure, temperature, level and flows, plus one optional pressure sensor"],
    ["02", "Physics model + extended Kalman filter", "A math engine that keeps correcting itself to estimate the oil-water line"],
    ["03", "Machine learning", "A gradient-boosted model sharpens water in oil, used only when it beats physics"],
    ["04", "Advisory with the reason", "ADV-101 to ADV-110, in the style of the ISA-18.2 alarm standard"]];
  const cw = 2.75, gap = 0.37, y = 2.15;
  cards.forEach((c, i) => {
    const x = M + i * (cw + gap);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: cw, h: 2.75, rectRadius: 0.12, fill: { color: CARD, transparency: 20 }, line: { color: "3DA9FF", width: 1.25 } });
    s.addText(c[0], { x: x + 0.25, y: y + 0.2, w: 0.9, h: 0.55, fontFace: TF, fontSize: 24, color: GOLD, margin: 0 });
    s.addText(c[1], { x: x + 0.25, y: y + 0.85, w: cw - 0.45, h: 0.85, fontFace: BF, fontSize: 15, bold: true, color: WHITE, margin: 0, valign: "top" });
    s.addText(c[2], { x: x + 0.25, y: y + 1.75, w: cw - 0.45, h: 1.15, fontFace: BF, fontSize: 11.5, color: INK, margin: 0, valign: "top" });
    if (i < 3) s.addShape(pres.shapes.RIGHT_ARROW, { x: x + cw + 0.06, y: y + 1.3, w: 0.25, h: 0.36, fill: { color: GOLD }, line: { color: GOLD, width: 0 } });
  });
  s.addText("Machine learning trained on 40 simulated runs (47,960 samples) and validated on 12 runs (14,388 samples)", { x: M, y: 5.45, w: 12.1, h: 0.4, fontFace: BF, fontSize: 12, color: SKY, margin: 0 });
  strip(s, T(7, 8), n); notes(s, T(7, 8), "Next slide on: \"Now replay Emeka's night with SepTwin.\"");
}
// 7 Warning
{ const s = slide(); n++;
  kicker(s, "REPLAY EMEKA'S NIGHT", 0.75);
  title(s, "WARNED BEFORE\nTHE WATER LEFT.", { y: 1.15, fontSize: 36, w: 5.6, h: 1.5 });
  stat(s, "23 min", "median warning across all 12 test cases", M, 2.85, 2.7);
  stat(s, "12 of 12", "test cases warned", M + 2.85, 2.85, 2.7);
  s.addText("Advisory: water carry-over predicted. Dump valve at full capacity. Act now.", { x: M, y: 4.6, w: 5.5, h: 0.8, fontFace: BF, fontSize: 13, italic: true, color: WHITE, margin: 0 });
  frame(s, I + "why.png", 6.6, 1.0, 6.15, 6.15 * 700 / 1010);
  s.addText("Why it flagged screen: advisory ADV-102, simulated run", { x: 6.6, y: 5.4, w: 6.15, h: 0.3, fontFace: BF, fontSize: 9, color: "8FA8D8", align: "center", margin: 0 });
  strip(s, T(9, 10), n); notes(s, T(9, 10), "Next slide on: \"Then Emeka asks, what can I do about it?\"");
}
// 8 What-if
{ const s = slide("bg2.png"); n++;
  kicker(s, "WHAT CAN EMEKA DO?", 0.55);
  title(s, "TRY IT ON A COPY OF THE PLANT FIRST.", { y: 0.9, w: 12.1, h: 0.7, fontSize: 30 });
  chip(s, "Lower the setpoint: no help, the dump valve is at capacity", M, 1.75, 6.0, { fontSize: 12 });
  chip(s, "Cut the inflow 20%: the oil stays clean", M + 6.2, 1.75, 5.9, { fontSize: 12, fill: { color: "3A2A00", transparency: 10 }, line: { color: GOLD, width: 1.5 }, color: GOLD });
  const iw = 10.6, ih = iw * 600 / 1920;
  frame(s, I + "whatif.png", (W - iw) / 2, 2.5, iw, ih);
  s.addText("What-if screen: three options run on a copy of the simulated plant; nothing is written to the plant", { x: M, y: 2.5 + ih + 0.12, w: 12.1, h: 0.3, fontFace: BF, fontSize: 9, color: "8FA8D8", align: "center", margin: 0 });
  strip(s, T(11), n); notes(s, T(11), "Next slide on: \"And SepTwin never writes to the plant.\"");
}
// 9 Read-only
{ const s = slide(); n++;
  kicker(s, "SECURITY BY DESIGN", 0.55);
  title(s, "IT ONLY READS. EMEKA STAYS IN CHARGE.", { y: 0.9, w: 12.1, h: 0.7, fontSize: 30 });
  const by = 2.35, bh = 1.5;
  const box = (x, w, head, sub) => {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: by, w, h: bh, rectRadius: 0.12, fill: { color: CARD, transparency: 15 }, line: { color: "3DA9FF", width: 1.25 } });
    s.addText(head, { x: x + 0.2, y: by + 0.2, w: w - 0.4, h: 0.5, fontFace: BF, fontSize: 16, bold: true, color: WHITE, margin: 0, align: "center" });
    s.addText(sub, { x: x + 0.2, y: by + 0.75, w: w - 0.4, h: 0.6, fontFace: BF, fontSize: 11.5, color: INK, margin: 0, align: "center", valign: "top" });
  };
  box(M, 3.3, "The plant", "Existing instruments and control system");
  box(5.03, 3.3, "SepTwin", "Estimates, advisories, what-if on a copy");
  box(9.45, 3.3, "Emeka", "Reads the advice and decides");
  s.addShape(pres.shapes.RIGHT_ARROW, { x: 3.98, y: by + 0.5, w: 0.98, h: 0.5, fill: { color: GOLD }, line: { color: GOLD, width: 0 } });
  s.addShape(pres.shapes.RIGHT_ARROW, { x: 8.4, y: by + 0.5, w: 0.98, h: 0.5, fill: { color: GOLD }, line: { color: GOLD, width: 0 } });
  s.addText("read-only", { x: 3.93, y: by + 1.05, w: 1.08, h: 0.3, fontFace: BF, fontSize: 10, bold: true, color: GOLD, align: "center", margin: 0 });
  s.addText("No write path back to the plant", { x: M, y: by + bh + 0.3, w: 7.7, h: 0.45, fontFace: TF, fontSize: 18, color: SKY, margin: 0 });
  s.addText("Open Platform Communications Unified Architecture (OPC UA), the industry's standard data link, read-only. No write code; the server refuses writes.",
    { x: M, y: by + bh + 0.8, w: 12.1, h: 0.6, fontFace: BF, fontSize: 13, color: INK, margin: 0 });
  strip(s, T(12), n); notes(s, T(12), "Next slide on: \"We checked our fluid numbers against DWSIM...\"");
}
// 10 Evidence
{ const s = slide("bg2.png"); n++;
  kicker(s, "THE EVIDENCE SO FAR", 0.75);
  title(s, "CHECKED AGAINST\nA PROFESSIONAL\nSIMULATOR.", { y: 1.15, fontSize: 32, w: 5.8, h: 1.9 });
  stat(s, "1.4 cm", "agreement with DWSIM, a professional process simulator", M, 3.2, 5.6);
  s.addText("Stress-tested with real public oil field data: Petrobras and Equinor's Volve field", { x: M, y: 4.75, w: 5.6, h: 0.8, fontFace: BF, fontSize: 13, color: WHITE, margin: 0 });
  frame(s, I + "trends.png", 6.75, 1.3, 6.0, 3.375);
  s.addText("Trends screen: total level flat while the estimated oil-water line climbs, simulated run", { x: 6.75, y: 4.8, w: 6.0, h: 0.5, fontFace: BF, fontSize: 9, color: "8FA8D8", align: "center", margin: 0 });
  strip(s, T(13), n); notes(s, T(13), "Next slide on: \"What we need now is one real station.\"");
}
// 11 Ask
{ const s = slide("ask.jpg"); n++;
  kicker(s, "THE ASK", 1.0);
  s.addText("ONE REAL STATION.", { x: M, y: 1.45, w: 11, h: 1.0, fontFace: TF, fontSize: 54, color: WHITE, margin: 0 });
  s.addText("One separator's data, to take SepTwin from simulation to the field.", { x: M, y: 2.6, w: 8.5, h: 0.9, fontFace: BF, fontSize: 20, color: INK, margin: 0 });
  s.addShape(pres.shapes.RECTANGLE, { x: M, y: 3.85, w: 0.08, h: 1.15, fill: { color: GOLD }, line: { color: GOLD, width: 0 } });
  s.addText("Emeka shouldn't find out at 8 AM what SepTwin can tell him at 2.", { x: M + 0.3, y: 3.85, w: 8, h: 1.15, fontFace: TF, fontSize: 22, color: GOLD, margin: 0, valign: "middle" });
  strip(s, T(14, 15), n); notes(s, T(14, 15), "Next slide on: \"Let me show you.\"");
}
// 12 Live demo
{ const s = slide(); n++;
  kicker(s, "LIVE DEMO  |  5 MINUTES", 0.55);
  title(s, "EMEKA'S NIGHT, LIVE.", { y: 0.9, w: 7, h: 0.75, fontSize: 32 });
  frame(s, I + "overview0120.png", M + 0.06, 1.95, 6.9, 6.9 * 9 / 16);
  const steps = ["1:20 AM: the board looks quiet", "1:30 AM: the surge comes", "SepTwin warns: ADV-102", "Emeka asks why", "He checks the estimate", "He acknowledges", "What can he do? What-if", "Read-only, and a health check", "Morning, and the ask"];
  s.addText(steps.map((t, i) => ({ text: (i + 1) + ".  " + t, options: { breakLine: i < steps.length - 1 } })),
    { x: 7.95, y: 1.95, w: 4.8, h: 3.9, fontFace: BF, fontSize: 14, color: WHITE, margin: 0, paraSpaceAfter: 7, valign: "top" });
  strip(s, T(16), n); notes(s, T(16), "On \"Let me show you\", press Alt+Tab to the SepTwin board (Overview, paused at 01:20:00). Follow the DAVID CLICKS column in SEPTWIN_PITCH_AND_DEMO.");
}
// 13 Thanks
{ const s = slide("thanks.jpg"); n++;
  s.addText("THANK YOU.", { x: M, y: 1.5, w: 10, h: 1.2, fontFace: TF, fontSize: 64, color: WHITE, margin: 0 });
  s.addText("QUESTIONS?", { x: M, y: 2.7, w: 10, h: 0.8, fontFace: TF, fontSize: 34, color: SKY, margin: 0 });
  s.addShape(pres.shapes.RECTANGLE, { x: M, y: 3.8, w: 0.9, h: 0.06, fill: { color: GOLD }, line: { color: GOLD, width: 0 } });
  s.addText([{ text: "SepTwin: a read-only digital twin for three-phase separators", options: { breakLine: true } },
             { text: "We are looking for one real station's separator data", options: { breakLine: true } },
             { text: "Goodness Oni and David Gilbert  |  University of Lagos" }],
    { x: M, y: 4.0, w: 10, h: 1.3, fontFace: BF, fontSize: 15, color: WHITE, margin: 0, paraSpaceAfter: 6 });
  s.addText("Photos via Wikimedia Commons: W.carter (CC0); PEO ACWA (CC BY 2.0); Glen Dillon (CC BY 3.0); Windfallengprojectsltd (CC BY-SA 4.0). Photos tinted blue. SepTwin screens: simulated runs.",
    { x: M, y: 5.75, w: 12.1, h: 0.35, fontFace: BF, fontSize: 8, color: "B8C8E8", margin: 0 });
  strip(s, "Happy to take your questions.", n); notes(s, "Happy to take your questions.", "Only show this slide during Q&A if Goodness asks. Otherwise stay on the SepTwin board.");
}
pres.writeFile({ fileName: OUT }).then(f => console.log("wrote", f));
