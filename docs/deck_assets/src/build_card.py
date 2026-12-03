# Goodness's demo prompt card: one landscape A4 page, large print. Times match content.py DEMO. No em dashes.
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from build_cue import landscape
NAVY = RGBColor(0x0B, 0x1F, 0x3A); GOLD = RGBColor(0x9A, 0x6A, 0x00)
STEPS = [
 ("0:00", "Overview, quiet", "Same night, 01:20. Grey = normal (ISA-101)"),
 ("0:40", "Start at 60x", "Surge 1:30. ADV-102 at 01:34:55. Pause"),
 ("1:05", "Why it flagged", "Cause 0.75 m, consequence, time to 2%. High: 15 min"),
 ("1:40", "Acknowledge", "Seen, not cleared. No valve moves"),
 ("1:50", "What-if", "Do nothing: 1.08 m, 67.7 min. Choke 20%: 0.75 m, 0 min, 0.20%"),
 ("2:35", "Start again", "Grouping at about 01:45. One problem, not four"),
 ("3:05", "Never writes", "No write path, a test proves it. ISA/IEC 62443: three zones"),
 ("3:40", "Grafana", "Standard Grafana dashboard. Saved view"),
 ("3:50", "Diagnostics", "Unsure? It says so. ADV-106 low confidence"),
 ("4:05", "Back to slide 14", "Sum up. One real station. \"This is SepTwin.\""),
]
def borders(t):
    tblPr = t._tbl.tblPr; b = OxmlElement('w:tblBorders')
    for e in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        x = OxmlElement('w:' + e); x.set(qn('w:val'), 'single'); x.set(qn('w:sz'), '8'); x.set(qn('w:color'), '7F8FA6'); b.append(x)
    tblPr.append(b)
doc = Document(); st = doc.styles['Normal']; st.font.name = 'Calibri'; st.font.size = Pt(20)
sec = doc.sections[0]; landscape(sec)
p = doc.add_paragraph(); r = p.add_run('SepTwin demo: my prompt card (5 minutes)'); r.bold = True; r.font.size = Pt(24); r.font.color.rgb = NAVY
p.paragraph_format.space_after = Pt(0)
p = doc.add_paragraph(); r = p.add_run('International Society of Automation (ISA). International Electrotechnical Commission (IEC). Advisory number (ADV).'); r.font.size = Pt(16)
p.paragraph_format.space_after = Pt(4)
t = doc.add_table(rows=5, cols=2); borders(t)
for i, (tm, step, cue) in enumerate(STEPS):
    c = t.cell(i % 5, i // 5); c.width = Cm(13.6)
    q = c.paragraphs[0]; q.paragraph_format.space_after = Pt(0)
    a = q.add_run(f'{i+1}.  {tm}  {step}'); a.font.size = Pt(20); a.font.color.rgb = GOLD; a.bold = True
    q2 = c.add_paragraph(); q2.paragraph_format.space_after = Pt(0)
    b = q2.add_run(cue); b.bold = True; b.font.size = Pt(24); b.font.color.rgb = NAVY
out = '/workspace/septwin-sim/docs/SEPTWIN_DEMO_PROMPT_CARD.docx'; doc.save(out); print('saved', out)
