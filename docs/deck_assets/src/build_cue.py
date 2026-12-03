import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cue_rows import TITLE, SUB, SETUP, HEAD, ROWS, BREAKS
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.section import WD_ORIENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
NAVY = RGBColor(0x12, 0x2A, 0x4A)
W = [2.7, 4.5, 6.3, 8.8, 5.0]
def shade(cell, fill):
    p = cell._tc.get_or_add_tcPr(); s = OxmlElement('w:shd'); s.set(qn('w:val'), 'clear'); s.set(qn('w:color'), 'auto'); s.set(qn('w:fill'), fill); p.append(s)
def borders(t):
    b = OxmlElement('w:tblBorders')
    for e in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        el = OxmlElement(f'w:{e}'); el.set(qn('w:val'), 'single'); el.set(qn('w:sz'), '6'); el.set(qn('w:color'), '8899AA'); b.append(el)
    t._tbl.tblPr.append(b)
def put(cell, text, size, bold=False, color=None):
    cell.text = ''
    for i, line in enumerate(text.split('\n')):
        p = cell.paragraphs[0] if i == 0 else cell.add_paragraph()
        r = p.add_run(line); r.font.size = Pt(size); r.bold = bold
        if color: r.font.color.rgb = color
        p.paragraph_format.space_after = Pt(0)
def tight(t):
    m = OxmlElement('w:tblCellMar')
    for side, v in (('top', 20), ('bottom', 20), ('left', 70), ('right', 70)):
        el = OxmlElement(f'w:{side}'); el.set(qn('w:w'), str(v)); el.set(qn('w:type'), 'dxa'); m.append(el)
    t._tbl.tblPr.append(m)
def landscape(sec):
    sec.orientation = WD_ORIENT.LANDSCAPE; sec.page_width = Cm(29.7); sec.page_height = Cm(21)
    for m in ('left_margin', 'right_margin'): setattr(sec, m, Cm(1.2))
    sec.top_margin = Cm(1.0); sec.bottom_margin = Cm(1.0)
    sec.header_distance = Cm(0.4); sec.footer_distance = Cm(0.4)
def add_sheet(doc, size=11):
    h = doc.add_paragraph(); r = h.add_run(TITLE); r.bold = True; r.font.size = Pt(18); r.font.color.rgb = NAVY
    h.paragraph_format.space_after = Pt(2)
    p = doc.add_paragraph(); r = p.add_run(SUB); r.font.size = Pt(size); p.paragraph_format.space_after = Pt(4)
    box = doc.add_table(rows=1, cols=1); borders(box); c = box.cell(0, 0); shade(c, 'FFF4D6'); c.width = Cm(sum(W))
    put(c, "BEFORE YOU START (setup, never spoken)", size, True)
    for s in SETUP:
        q = c.add_paragraph(); rr = q.add_run("\u2022 " + s); rr.font.size = Pt(size); q.paragraph_format.space_after = Pt(1)
    sp = doc.add_paragraph(); sp.paragraph_format.space_after = Pt(0); sp.paragraph_format.space_before = Pt(0); sp.runs or sp.add_run('').font.size
    t = doc.add_table(rows=1 + len(ROWS) + 1, cols=5); borders(t); tight(t)
    for j, hd in enumerate(HEAD):
        cc = t.cell(0, j); shade(cc, '122A4A'); put(cc, hd, size + 1, True, RGBColor(255, 255, 255))
    trPr = t.rows[0]._tr.get_or_add_trPr(); th = OxmlElement('w:tblHeader'); th.set(qn('w:val'), 'true'); trPr.append(th)
    for i, row in enumerate(ROWS, 1):
        for j, v in enumerate(row):
            cc = t.cell(i, j); put(cc, v, size, bold=(j == 0))
            if row[1].startswith('Board'): shade(cc, 'EAF1FB')
            if row[0].startswith('Optional'): shade(cc, 'F2F2F2')
    last = t.rows[-1]; m = last.cells[0].merge(last.cells[4]); shade(m, 'FDE7E9')
    put(m, "IF SOMETHING BREAKS", size, True)
    for s in BREAKS:
        q = m.add_paragraph(); rr = q.add_run("\u2022 " + s); rr.font.size = Pt(size); q.paragraph_format.space_after = Pt(1)
    for row in t.rows:
        if row is not t.rows[-1]:
            trPr = row._tr.get_or_add_trPr(); cs = OxmlElement('w:cantSplit'); trPr.append(cs)
        for c2, w in zip(row.cells, W): c2.width = Cm(w)
    grid = t._tbl.tblGrid
    for gc, w in zip(grid.findall(qn('w:gridCol')), W): gc.set(qn('w:w'), str(int(Cm(w).twips)))
if __name__ == '__main__':
    doc = Document(); st = doc.styles['Normal']; st.font.name = 'Calibri'; st.font.size = Pt(11)
    landscape(doc.sections[0]); add_sheet(doc)
    out = '/workspace/septwin-sim/docs/SEPTWIN_DAVID_CUE_SHEET.docx'; doc.save(out); print('saved', out)
