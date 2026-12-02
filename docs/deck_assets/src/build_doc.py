import json, sys
sys.path.insert(0,'/workspace/deck_work')
from content import TALK_FIXED, NEW_SENTENCE, DEMO
from docx import Document
from docx.shared import Pt, RGBColor, Cm, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

NAVY=RGBColor(0x12,0x2A,0x4A); BLUE=RGBColor(0x0B,0x3B,0xA8); GOLD=RGBColor(0xB5,0x7A,0x00); GREY=RGBColor(0x55,0x5F,0x6D)
doc=Document()
sec=doc.sections[0]; sec.page_width=Cm(21); sec.page_height=Cm(29.7)
for m in ('left_margin','right_margin'): setattr(sec,m,Cm(1.8))
sec.top_margin=Cm(1.6); sec.bottom_margin=Cm(1.6)
st=doc.styles['Normal']; st.font.name='Calibri'; st.font.size=Pt(10.5)
st.element.rPr.rFonts.set(qn('w:eastAsia'),'Calibri')
st.paragraph_format.space_after=Pt(4)

def shade(cell,hexcol):
    tcPr=cell._tc.get_or_add_tcPr(); sh=OxmlElement('w:shd')
    sh.set(qn('w:val'),'clear'); sh.set(qn('w:color'),'auto'); sh.set(qn('w:fill'),hexcol); tcPr.append(sh)
def borders(tbl,color='C9D3E0'):
    tblPr=tbl._tbl.tblPr; b=OxmlElement('w:tblBorders')
    for e in ('top','left','bottom','right','insideH','insideV'):
        el=OxmlElement(f'w:{e}'); el.set(qn('w:val'),'single'); el.set(qn('w:sz'),'4'); el.set(qn('w:color'),color); b.append(el)
    tblPr.append(b)
def para(text='',size=None,bold=False,color=None,italic=False,after=None,before=None,align=None,cont=None):
    p=cont.add_paragraph() if cont is not None else doc.add_paragraph()
    if text:
        r=p.add_run(text); r.bold=bold; r.italic=italic
        if size: r.font.size=Pt(size)
        if color: r.font.color.rgb=color
    if after is not None: p.paragraph_format.space_after=Pt(after)
    if before is not None: p.paragraph_format.space_before=Pt(before)
    if align: p.alignment=align
    return p
def h1(t): return para(t,16,True,NAVY,before=12,after=4)
def h2(t): return para(t,12.5,True,NAVY,before=8,after=3)
def bullet(t,style='List Bullet'):
    p=doc.add_paragraph(style=style); p.add_run(t); p.paragraph_format.space_after=Pt(2); return p
def cell_text(cell,lines,size=10,bold_first=False,color=None):
    cell.paragraphs[0].text=''
    for i,l in enumerate(lines):
        p=cell.paragraphs[0] if i==0 else cell.add_paragraph()
        r=p.add_run(l); r.font.size=Pt(size); r.bold=(bold_first and i==0)
        if color: r.font.color.rgb=color
        p.paragraph_format.space_after=Pt(3)

def set_widths(t,widths):
    t.autofit=False
    grid=t._tbl.tblGrid
    for gc,w in zip(grid.findall(qn('w:gridCol')),widths): gc.set(qn('w:w'),str(int(w.twips if hasattr(w,'twips') else w/635)))
    for row in t.rows:
        for c,w in zip(row.cells,widths): c.width=w
        trPr=row._tr.get_or_add_trPr(); cs=OxmlElement('w:cantSplit'); trPr.append(cs)

def table(rows,widths,header_fill='122A4A',size=9.5):
    t=doc.add_table(rows=len(rows),cols=len(rows[0])); borders(t); t.alignment=WD_TABLE_ALIGNMENT.CENTER
    for i,row in enumerate(rows):
        for j,v in enumerate(row):
            c=t.cell(i,j); c.width=widths[j]
            cell_text(c,[v] if isinstance(v,str) else v,size=size)
            if i==0:
                shade(c,header_fill)
                for r in c.paragraphs[0].runs: r.bold=True; r.font.color.rgb=RGBColor(255,255,255)
    set_widths(t,widths)
    doc.add_paragraph().paragraph_format.space_after=Pt(2)
    return t

# ---------- cover ----------
para('ISA NIGERIA NEXT-GEN AUTOMATION CHALLENGE  ·  FINAL',9,True,GOLD,after=2)
para('SepTwin: 3-minute talk and 5-minute demo',22,True,NAVY,after=2)
para('Rehearsal script  ·  Thursday 3 December 2026  ·  Four Points by Sheraton Lagos, check-in 8 AM  ·  Goodness Oni speaks, David Gilbert drives the laptop',10,False,GREY,after=8)
para('How to read this document: text in a GOODNESS SAYS box is spoken out loud. Text in a DAVID CLICKS box, and everything in the setup section, is never spoken. Times in the demo are wall-clock from "Let me show you." Plant times (01:20:00, 01:34:55) are on the board header, on the test station clock.',10,italic=True,after=6)

h1('How the slot fits together')
table([['Part','Length','What','Who'],
       ['Talk','3 min','The Emeka story with the deck, ending "Let me show you."','Goodness speaks. David advances the slides.'],
       ['Demo','5 min','Emeka\'s night continues, live on the laptop at http://127.0.0.1:8000','Goodness speaks. David clicks.'],
       ['Questions','2 min','Short answers from the Q&A list at the end','Goodness answers. David stays on the board, hands off.']],
      [Cm(2.2),Cm(1.8),Cm(7.6),Cm(5.8)])
para('What changed in this version (3 December 2026, after midnight): three short standards lines added to the demo and a "Which standards?" answer added to the Q&A. Earlier (2 December, evening): one sentence added to the talk saying what SepTwin is; the demo is now one story with a GOODNESS SAYS and DAVID CLICKS column; a new section says what runs where and in what order. The approved talk is otherwise word for word the same.',9.5,color=GREY)

# ---------- what runs where ----------
h1('What runs where and in what order (setup, never spoken)')
h2('The two copies of SepTwin')
table([['','Laptop (primary)','septwin.onrender.com (backup)'],
 ['What it is','The SepTwin dashboard from the repo, started on the laptop at http://127.0.0.1:8000. Same app as Render: uvicorn septwin.demo.app:app.','The same dashboard, deployed from the repo main branch with render.yaml: Render Free plan, Frankfurt, start command uvicorn septwin.demo.app:app.'],
 ['Needs internet?','No. Everything runs on the laptop.','Yes. Venue Wi-Fi or a phone hotspot.'],
 ['Start-up','A few seconds after you start it.','Free instances sleep after 15 minutes with no visitors. Waking took about 58 seconds when we checked tonight (2 December, about 8:55 PM West Africa Time). A wake also resets the board to the start.'],
 ['Jump to 01:20:00','Yes. The start command sets SEPTWIN_SESSION_FALLBACK=1, so the curl 4799-second step moves the board in the browser.','Not with the curl line: Render keeps each visitor in a separate session and does not set that fallback. Instead press Start at 60x and Pause near 01:20:00 (about 80 seconds of wall time).'],
 ['Grafana and InfluxDB','Optional, local only (127.0.0.1 ports 3000 and 8086), from the tools in C:\\septwin-tools. The Grafana view button opens the live dashboard if the stack is up.','Not on Render. The Grafana view button can at most show the saved, not-live picture. Never present it as live.'],
 ['Open Platform Communications Unified Architecture (OPC UA) server','Optional add-on on the laptop (port 8001 demo). Off for the judged path.','Not on Render.'],
 ['Speed','Laptop CPU. What-if takes about 20 seconds on the build computer.','0.1 CPU on the free plan, so the what-if can be slower.']],
 [Cm(3.2),Cm(7.1),Cm(7.1)],size=9)
h2('Which one to demo on')
para('Demo on the laptop. Keep Render as the backup, and the fallback video as the last resort. Evidence from the repo: docs/HOSTING.md and docs/DEMO_SCRIPT.md both say the judged walk-through should be the local laptop; scripts/run_demo.sh sets SEPTWIN_SESSION_FALLBACK=1 so the 01:20:00 jump works, while the Render start command in render.yaml does not; Render Free sleeps and resets the board; Grafana, InfluxDB and the OPC Unified Architecture server only exist on the laptop; and venue internet may be poor. Note: docs/HOSTING.md still says "not deployed", but septwin.onrender.com is live and answered tonight.',10)
h2('Pre-show order')
para('Tonight (2 December), on the presentation laptop:',10,True)
for t in ['In the repo folder: git pull, so the laptop has main with these documents.',
          'Do two timed run-throughs: talk with the deck, then the demo, Goodness speaking and David clicking. Phone timer visible to you, not the judges.',
          'Copy SEPTWIN_PITCH_DECK.pptx (his lines are in the speaker notes, not on the slides), SEPTWIN_PITCH_DECK.pdf and demo/septwin-fallback.mp4 onto the laptop desktop. Charge the laptop and bring the charger and an HDMI adapter.',
          'The deck uses the free fonts Archivo Black and Montserrat. If they are not installed on the laptop, PowerPoint will swap fonts; present from SEPTWIN_PITCH_DECK.pdf instead, or install both fonts from Google Fonts tonight.']:
    bullet(t,'List Number')
para('At the venue. T is the start of your slot. Start in this order:',10,True,before=4)
steps=[
 ('T minus 60 min','Laptop on the charger. Open PowerShell in the repo folder.'),
 ('T minus 50 min','Optional Grafana only: powershell -ExecutionPolicy Bypass -File addons\\windows\\start-grafana-stack.ps1 (uses C:\\septwin-tools; this Windows script has not been tested on the build box). Skip it if anything is unclear; Grafana is not on the required path.'),
 ('T minus 45 min','Start SepTwin:  $env:SEPTWIN_SESSION_FALLBACK=1   $env:SEPTWIN_GRAFANA_AUTO=1   .venv\\Scripts\\python -m uvicorn septwin.demo.app:app --host 127.0.0.1 --port 8000'),
 ('T minus 40 min','Open http://127.0.0.1:8000 in the browser, full screen (F11). Check that Overview, Separator, Trends, Why it flagged, What-if and Diagnostics all load. Scenario Inflow surge, seed 2, speed 60x. Click Reset (plant time 00:00:01).'),
 ('T minus 35 min','Optional: click Grafana view. Only if it says "Grafana dashboard is ready", click Open, glance, and come back to the SepTwin tab. If not ready in about 90 seconds, forget Grafana.'),
 ('T minus 30 min','Jump to 01:20:00:  curl.exe -s -X POST http://127.0.0.1:8000/api/session/step -H "content-type: application/json" -d "{\\"seconds\\": 4799}"   Check: header 01:20:00, Overview, "No active advisories", QUIET, speed 60x. Do not touch the board again until the demo.'),
 ('T minus 20 min','Wake the Render backup: open https://septwin.onrender.com in a second browser window (venue Wi-Fi or phone hotspot). Wait up to a minute for it to load. Click a tab on it every 10 minutes so it does not fall asleep again.'),
 ('T minus 15 min','Open the deck in presentation mode on slide 1. Open demo/septwin-fallback.mp4 in a video player, paused.'),
 ('T minus 5 min','Window order: deck in front, the SepTwin tab one Alt+Tab away. David has the mouse. Phone timer ready.'),
 ('At T','Goodness gives the 3-minute talk; David advances the slides on the cues below. On "Let me show you", David presses Alt+Tab to the SepTwin tab (Overview, paused at 01:20:00).')]
table([['When','Do this']]+[[a,b] for a,b in steps],[Cm(3.0),Cm(14.4)],size=9)

# ---------- talk ----------
h1('The 3-minute talk (Goodness)')
para('About 459 words, about 3 minutes at a calm pace. The one new sentence is in bold. Every other word is the approved talk.',9.5,color=GREY)
t=doc.add_table(rows=1,cols=1); borders(t,'E3D9B8'); c=t.cell(0,0); shade(c,'FBF7EC'); c.width=Cm(17.4)
c.paragraphs[0].text=''
for i,ptxt in enumerate(TALK_FIXED):
    p=c.paragraphs[0] if i==0 else c.add_paragraph()
    r=p.add_run(ptxt); r.font.size=Pt(11); r.bold=(ptxt==NEW_SENTENCE)
    p.paragraph_format.space_after=Pt(6)
doc.add_paragraph()
h2('Slide cues for David during the talk')
cues=[('1  SepTwin (title)','On screen while Goodness walks up. Move to slide 2 as he starts speaking.'),
 ('2  2 AM. Emeka.','"It\'s 2 AM at a flow station in the Niger Delta."'),
 ('3  The line he can\'t see','"But inside the separator, something he can\'t see is changing."'),
 ('4  Found at 8 AM. 0.5%','"Emeka finds out at 8 AM..."'),
 ('5  So we built SepTwin','"So we built SepTwin."'),
 ('6  An AI-powered digital twin','"SepTwin is an AI-powered digital twin of the separator."'),
 ('7  23 minutes of warning','"Now replay Emeka\'s night with SepTwin."'),
 ('8  What can I do about it?','"Then Emeka asks, what can I do about it?"'),
 ('9  SepTwin never writes to the plant','"And SepTwin never writes to the plant."'),
 ('10  Built to follow ISA standards','"It connects over OPC Unified Architecture..."'),
 ('11  1.4 cm','"We checked our fluid numbers against DWSIM..."'),
 ('12  One real station','"What we need now is one real station."'),
 ('13  Let me show you','"Let me show you." Then Alt+Tab to the SepTwin board.'),
 ('14  Thank you. Questions?','Optional, during the 2-minute Q&A, only if Goodness asks.')]
table([['Slide','Move to this slide when Goodness says']]+[[a,b] for a,b in cues],[Cm(4.2),Cm(13.2)],size=9)

# ---------- demo ----------
h1('The 5-minute demo: Emeka\'s night, continued')
para('One story, one path. It is 1:20 AM at the flow station (test station clock). The surge comes, SepTwin warns, Emeka asks why, checks the estimate, acknowledges, asks what he can do, sees that SepTwin is safe and checks its own health, and morning comes with the ask. About 740 spoken words. If you are behind, use the cuts in "If something breaks" below.',10)
h2('Verified plant times on this run (Inflow surge, seed 2, 60x, re-run on main on 2 December 2026)')
table([['Event','Plant time','Notes'],
 ['Pre-show pause','01:20:00','No advisories. LT-101 about 1.41 m. Estimated interface about 0.62 m. Estimated water in oil about 0.12%.'],
 ['Inflow surge begins','01:30:00','Inlet from 100 to 150 cubic metres per hour; water cut from 0.40 to 0.60.'],
 ['Water dump at 95% of 80 m3/h','01:33:45','About one second of wall time at 60x; do not try to pause here.'],
 ['ADV-102 first appears','01:34:55','Water carry-over predicted. Interface 0.75 m, rising 1.0 cm/min; water in oil about 0.2% (EST tile about 0.17%).'],
 ['True water in oil crosses 2%','01:55:10','20.2 minutes after ADV-102 on this run. Median across the 12 test cases: 23 minutes; warned in 12 of 12.']],
 [Cm(4.2),Cm(2.4),Cm(10.8)],size=9)
h2('Standards named in the demo')
para('SepTwin is built to follow standards from the International Society of Automation (ISA) and the International Electrotechnical Commission (IEC). It is not audited or certified against any of them. Say "built to follow", never "compliant" or "certified".',10)
table([['Standard','What it covers','How SepTwin follows it'],
 ['ISA-101','Operator screen design','Display hierarchy: Overview, Separator, Trends, Diagnostics. Grey background; colour only for abnormal states.'],
 ['ISA-18.2','Alarm management','Every advisory has a cause, consequence, operator action, priority and time to respond, with an on-delay and a deadband.'],
 ['ISA/IEC 62443','Industrial cybersecurity','Zones with one read-only conduit; read-only Open Platform Communications Unified Architecture (OPC UA); no write path.'],
 ['ISA-95','Plant levels','The twin sits at Level 3, reads Levels 0 to 2 and sends only summaries up; tag names come from the equipment hierarchy.'],
 ['ISA-84 / IEC 61511','Functional safety','Advisory only, outside the safety system, takes no risk-reduction credit; stopping the twin changes nothing.'],
 ['ISA-88','Batch control','Marked not applicable: the separator is a continuous process.']],
 [Cm(3.2),Cm(3.6),Cm(10.6)],size=9)
para('Where the three spoken standards lines sit: ISA-101 in the 0:00 block (Separator screen), ISA-18.2 in the 1:15 block (Why it flagged), ISA/IEC 62443 and ISA-84 in the 3:50 block (read-only point).',9.5,color=GREY)
for b in DEMO:
    bar=doc.add_table(rows=1,cols=1); c=bar.cell(0,0); shade(c,'122A4A'); c.width=Cm(17.4)
    cell_text(c,[f"{b['t']}   {b['title']}   (screen: {b['screen']})"],size=11)
    for r in c.paragraphs[0].runs: r.bold=True; r.font.color.rgb=RGBColor(255,255,255)
    c.paragraphs[0].paragraph_format.keep_with_next=True
    tt=doc.add_table(rows=3,cols=2); borders(tt)
    hdr=[('GOODNESS SAYS','FBF0D0'),('DAVID CLICKS','DCE6F5')]
    for j,(h,f) in enumerate(hdr):
        cc=tt.cell(0,j); shade(cc,f); cell_text(cc,[h],size=9.5); cc.paragraphs[0].runs[0].bold=True
        cc.width=Cm(9.4) if j==0 else Cm(8.0)
    cs=tt.cell(1,0); cell_text(cs,b['says'],size=10.5); cs.width=Cm(9.4)
    cd=tt.cell(1,1); cell_text(cd,[f"{i+1}. {x}" for i,x in enumerate(b['clicks'])],size=9.5); cd.width=Cm(8.0)
    set_widths(tt,[Cm(9.4),Cm(8.0)])
    m=tt.cell(2,0).merge(tt.cell(2,1)); shade(m,'F2F4F7'); cell_text(m,['Move on when: '+b['cue']],size=9.5)
    m.paragraphs[0].runs[0].bold=True
    doc.add_paragraph().paragraph_format.space_after=Pt(2)

# ---------- fallbacks ----------
h1('If something breaks (setup, never spoken)')
for t in ['Wrong scenario, seed or time before you start: Reset, run the 4799-second curl step again, and start the first block again.',
 'Laptop board will not load or freezes: switch to the Render window. Reset, Inflow surge, seed 2, 60x, press Start and Pause near 01:20:00 (about 80 seconds), then carry on. Goodness bridges: "Same night, on the hosted copy."',
 'Render also fails: play demo/septwin-fallback.mp4 and narrate the same story over it. That recording is from the 24 November build, so ADV-102 appears later (about 01:39); say "about 20 minutes of warning on our current build" and do not quote the old 16-minute figure.',
 'ADV-102 has not appeared by 01:42: pause, check Inflow surge and seed 2; if wrong, go to the fallback video.',
 'What-if still computing at 3:50: leave it and carry on with the security block; Goodness has already said it runs on a copy.',
 'Behind at 3:30: skip Trends. Behind at 4:00: do not wait for the what-if table. Behind at 4:30: one sentence on read-only, one on Diagnostics, then the ask. Behind at 4:50: cut the DWSIM sentence and go straight to the ask.']:
    bullet(t)
h2('Optional 15-second Grafana look (only if "Grafana dashboard is ready" already showed in pre-show)')
table([['GOODNESS SAYS','DAVID CLICKS'],
 ['This is the same twin, shown in Grafana, a dashboard tool many plants already use. It is still read-only. Because SepTwin never writes, a view like this could never send a command to the plant.',
  'Click Grafana view. A new tab opens "SepTwin V-101 (simulated)" at http://127.0.0.1:3000. Point at the estimated interface and water-in-oil plots for about 15 seconds, then return to the SepTwin tab. If it says "Starting Grafana..." or shows a saved picture, close it and stay on SepTwin.']],
 [Cm(9.4),Cm(8.0)],header_fill='0B3BA8',size=9.5)
h2('What not to show live')
for t in ['Grafana during the required 5 minutes, unless it was already ready in pre-show.',
 'Comms freeze, DP drift or any other scenario in the dropdown. They are there if a judge asks afterwards.',
 'The OPC UA demo on port 8001.',
 'The fallback video as the planned path.']:
    bullet(t)

# ---------- Q&A and facts (verbatim from the approved document) ----------
tail=json.load(open('/workspace/deck_work/qa_tail.json'))
for style,text in tail[:-1]:
    if text=='Facts to keep honest':
        h2('10. Which standards?')
        para('We built SepTwin to follow five International Society of Automation (ISA) standards. ISA-18.2 for the advisories: cause, consequence, action, priority and time to respond. ISA-101 for the screens: grey when normal, colour only when something is wrong. ISA-95 for where it sits: Level 3, reading Levels 0 to 2 and sending only summaries up. ISA/IEC 62443 for security: zones with one read-only conduit, and no write path. And ISA-84, with IEC 61511, for safety: it sits outside the safety path, takes no risk-reduction credit, and stopping it changes nothing. ISA-88 does not apply, because a separator is a continuous process, not a batch. We are built to follow these standards; we have not been audited or certified.',10)
    if text in ('Q&A: likely questions','Facts to keep honest'): h1(text)
    elif text in ('Machine learning','Security and network (repo only)') or (text[:2].rstrip('.').isdigit() and text[1:3] in ('. ',)) : h2(text)
    elif style.startswith('List'): bullet(text)
    else: para(text,10)
bullet('Not ISA/IEC 62443 certified. We claim the design direction only.')
para('Sources: docs/DEMO_SCRIPT.md on main (verified 2 December 2026 timings), render.yaml, scripts/run_demo.sh, docs/HOSTING.md, addons/windows. All numbers on the screens are simulated.',9,italic=True,color=GREY,before=6)

# footer page numbers
from docx.oxml import OxmlElement as OE
fp=sec.footer.paragraphs[0]; fp.alignment=WD_ALIGN_PARAGRAPH.RIGHT
r=fp.add_run('SepTwin  ·  talk and demo rehearsal script  ·  page '); r.font.size=Pt(8); r.font.color.rgb=GREY
for kind,txt in (('begin',None),(None,'PAGE'),('end',None)):
    run=fp.add_run(); run.font.size=Pt(8)
    if kind: el=OE('w:fldChar'); el.set(qn('w:fldCharType'),kind)
    else: el=OE('w:instrText'); el.set(qn('xml:space'),'preserve'); el.text=txt
    run._r.append(el)
out='/workspace/septwin-sim/docs/SEPTWIN_PITCH_AND_DEMO.docx'
doc.save(out); print('saved',out)
