import json, sys
import os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from content import TALK_FIXED, NEW_SENTENCE, DEMO
from abbrev import segments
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
INS=RGBColor(0x6B,0x72,0x80)
RAW=[False]
def add_runs(p,text,size=None,bold=False,italic=False,color=None):
    segs=[(text,False)] if RAW[0] else segments(text)
    first=None
    for t,ins in segs:
        r=p.add_run(t); r.bold=bold; r.italic=italic or ins
        if size: r.font.size=Pt(size)
        if ins: r.font.color.rgb=INS
        elif color: r.font.color.rgb=color
        first=first or r
    return first
def para(text='',size=None,bold=False,color=None,italic=False,after=None,before=None,align=None,cont=None):
    p=cont.add_paragraph() if cont is not None else doc.add_paragraph()
    if text:
        add_runs(p,text,size,bold,italic,color)
    if after is not None: p.paragraph_format.space_after=Pt(after)
    if before is not None: p.paragraph_format.space_before=Pt(before)
    if align: p.alignment=align
    return p
def _kwn(p): p.paragraph_format.keep_with_next=True; return p
def h1(t): return _kwn(para(t,16,True,NAVY,before=12,after=4))
def h2(t): return _kwn(para(t,12.5,True,NAVY,before=8,after=3))
def bullet(t,style='List Bullet'):
    p=doc.add_paragraph(style=style); add_runs(p,t); p.paragraph_format.space_after=Pt(2); return p
def cell_text(cell,lines,size=10,bold_first=False,color=None):
    cell.paragraphs[0].text=''
    for i,l in enumerate(lines):
        p=cell.paragraphs[0] if i==0 else cell.add_paragraph()
        add_runs(p,l,size,(bold_first and i==0),False,color)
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
para('Abbreviations: every abbreviation in this document is printed as Full Name (ABBR). The grey italic words are the full meaning. In the 3-minute talk, say only the dark words (the approved wording). In the demo, say the grey full name out loud the first time each abbreviation comes up, then the short form after that. All of them are listed at the end, in "Every abbreviation, in full". Time abbreviations (AM, PM) and units (m, cm, m3/h) are listed there but not expanded in the text.',10,italic=True,after=6)
para('How to read this document: text in a GOODNESS SAYS box is spoken out loud. Text in a DAVID CLICKS box, and everything in the setup section, is never spoken. Times in the demo are wall-clock from "Let me show you." Plant times (01:20:00, 01:34:55) are on the board header, on the test station clock.',10,italic=True,after=6)

h1('How the slot fits together')
table([['Part','Length','What','Who'],
       ['Talk','3 min','The Emeka story with the deck, ending "Let me show you."','Goodness speaks. David advances the slides.'],
       ['Demo','5 min','Emeka\'s night continues, live on the laptop at http://127.0.0.1:8000','Goodness speaks. David clicks.'],
       ['Questions','2 min','Short answers from the Q&A list at the end','Goodness answers. David stays on the board, hands off.']],
      [Cm(2.2),Cm(1.8),Cm(7.6),Cm(5.8)])
from cue_rows import ROWS as _CR
h1('The whole 8 minutes at a glance (then 2 minutes of questions)').paragraph_format.page_break_before=True
para('Talk 0:00 to 3:00 by slide, demo 3:00 to 8:00 by step (demo clock in brackets), then questions 8:00 to 10:00. Talk times are approximate: move on the cue words, not the clock.',10,False,GREY,after=4)
_tl=[['Start','End','Part','On screen / step','Goodness starts with']]
for _r in _CR:
    _t=_r[0].split('\n')[0]
    if ' to ' in _t: _s,_e=_t.split(' to ')
    else: _s,_e=_t,''
    if _s.startswith('Before'): continue
    _m=_s.split(':'); _mm=int(_m[0])*60+int(_m[1])
    _part='Talk' if _mm<180 else ('Demo' if _mm<480 else 'Questions')
    _d=_r[0].split('\n')[1].strip('()') if '\n' in _r[0] else ''
    _scr=_r[1]+((' ('+_d+')') if _d else '')
    _cue=_r[2].split(' / ')[0]
    _tl.append([_s,_e,_part,_scr,_cue])
_tt=table(_tl,[Cm(1.5),Cm(1.5),Cm(2.0),Cm(6.4),Cm(6.6)],size=9.5)
for _i,_row in enumerate(_tt.rows[1:],1):
    _f={'Talk':'EAF2FB','Demo':'FFF6E0','Questions':'EEEEEE'}[_tl[_i][2]]
    for _c in _row.cells: shade(_c,_f)
doc.add_page_break()
para('Previous version (3 December 2026, about 3 AM): the demo is rewritten as one story with every scored element inside it (screens, soft sensor, surge, ADV-102, grouped advisories, Why it flagged, Acknowledge, what-if, read-only, Diagnostics) and ends with a two-sentence recap, the ask and the closing line; the deck has a stronger evidence slide, a new What we ask slide and a Summary slide for the questions; the Q&A is extended with lesson corrections, lesson questions, round-by-round test questions and likely ISA judge questions. The approved 3-minute talk was unchanged in that version.',9.5,color=GREY)
para('What changed in this version (3 December 2026, about 3:30 AM): ADV-102 is raised at 01:34:55 everywhere; the talk opening (slides 2 and 3) is Goodness\'s tightened version (older flow station, oil-water line, off-specification (off-spec)); the slide 6 line now names the DP transmitter and what it measures; the demo order is Why it flagged, then Acknowledge, then What-if, then the grouping run to 01:45:00, then never writes (proof first, then three security zones), then Diagnostics; the deck shows the new responsive screens; the Q&A adds rounds 10 to 14 and two judge questions (consequential alarm grouping, what else it can catch).',9.5,color=GREY)
para('Then, about 8:30 AM: the standards slide (slide 10) now says, for each standard, what it is and how we applied it; the Grafana saved view is a fixed 10-second step at demo 3:40 (no longer optional), with the other demo blocks rebalanced; an 8-minute timeline is added below; and a large-print demo prompt card is in SEPTWIN_DEMO_PROMPT_CARD.pdf.',9.5,color=GREY)
para('Earlier, about 3:45 AM: the Grafana look was changed to use only the saved view (live Grafana is not installed on the laptop), and the Grafana pre-show steps are gone; the photo credit line and the yellow accent bars are removed from the slides (credits are now in "Image credits" at the end); the Summary slide names the four public datasets.',9.5,color=GREY)

# ---------- what runs where ----------
h1('What runs where and in what order (setup, never spoken)')
h2('The two copies of SepTwin')
table([['','Laptop (primary)','septwin.onrender.com (backup)'],
 ['What it is','The SepTwin dashboard from the repo, started on the laptop at http://127.0.0.1:8000. Same app as Render: uvicorn septwin.demo.app:app.','The same dashboard, deployed from the repo main branch with render.yaml: Render Free plan, Frankfurt, start command uvicorn septwin.demo.app:app.'],
 ['Needs internet?','No. Everything runs on the laptop.','Yes. Venue Wi-Fi or a phone hotspot.'],
 ['Start-up','A few seconds after you start it.','Free instances sleep after 15 minutes with no visitors. Waking took about 58 seconds when we checked tonight (2 December, about 8:55 PM West Africa Time). A wake also resets the board to the start.'],
 ['Jump to 01:20:00','Yes. The start command sets SEPTWIN_SESSION_FALLBACK=1, so the curl 4799-second step moves the board in the browser.','Not with the curl line: Render keeps each visitor in a separate session and does not set that fallback. Instead press Start at 60x and Pause near 01:20:00 (about 80 seconds of wall time).'],
 ['Grafana','Live Grafana is not installed on the laptop and will not be. The Grafana view button shows the saved view (a picture, not live: results/grafana_dashboard.png).','Not on Render either. The Grafana view button can at most show the same saved, not-live picture. Never present it as live.'],
 ['Open Platform Communications Unified Architecture (OPC UA) server','Optional add-on on the laptop (port 8001 demo). Off for the judged path.','Not on Render.'],
 ['Speed','Laptop CPU. What-if takes about 20 seconds on the build computer.','0.1 CPU on the free plan, so the what-if can be slower.']],
 [Cm(3.2),Cm(7.1),Cm(7.1)],size=9)
h2('Which one to demo on')
para('Demo on the laptop. Keep Render as the backup, and the fallback video as the last resort. Evidence from the repo: docs/HOSTING.md and docs/DEMO_SCRIPT.md both say the judged walk-through should be the local laptop; scripts/run_demo.sh sets SEPTWIN_SESSION_FALLBACK=1 so the 01:20:00 jump works, while the Render start command in render.yaml does not; Render Free sleeps and resets the board; the OPC Unified Architecture server only exists on the laptop; and venue internet may be poor. Note: docs/HOSTING.md still says "not deployed", but septwin.onrender.com is live and answered tonight.',10)
h2('Pre-show order')
para('Tonight (2 December), on the presentation laptop:',10,True)
for t in ['In the repo folder: git pull, so the laptop has main with these documents.',
          'Do two timed run-throughs: talk with the deck, then the demo, Goodness speaking and David clicking. Phone timer visible to you, not the judges.',
          'Copy SEPTWIN_PITCH_DECK.pptx (his lines are in the speaker notes, not on the slides), SEPTWIN_PITCH_DECK.pdf and demo/septwin-fallback.mp4 onto the laptop desktop. Charge the laptop and bring the charger and a HDMI adapter.',
          'The deck uses the free fonts Archivo Black and Montserrat. If they are not installed on the laptop, PowerPoint will swap fonts; present from SEPTWIN_PITCH_DECK.pdf instead, or install both fonts from Google Fonts tonight.']:
    bullet(t,'List Number')
para('At the venue. T is the start of your slot. Start in this order:',10,True,before=4)
steps=[
 ('T minus 60 min','Laptop on the charger. Open PowerShell in the repo folder.'),
 ('T minus 45 min','Start SepTwin:  $env:SEPTWIN_SESSION_FALLBACK=1   .venv\\Scripts\\python -m uvicorn septwin.demo.app:app --host 127.0.0.1 --port 8000'),
 ('T minus 40 min','Open http://127.0.0.1:8000 in the browser, full screen (F11). Check that Overview, Separator, Trends, Why it flagged, What-if and Diagnostics all load. Scenario Inflow surge, seed 2, speed 60x. Click Reset (plant time 00:00:01).'),
 ('T minus 30 min','Jump to 01:20:00:  curl.exe -s -X POST http://127.0.0.1:8000/api/session/step -H "content-type: application/json" -d "{\\"seconds\\": 4799}"   Check: header 01:20:00, Overview, "No active advisories", QUIET, speed 60x. Do not touch the board again until the demo.'),
 ('T minus 20 min','Wake the Render backup: open https://septwin.onrender.com in a second browser window (venue Wi-Fi or phone hotspot). Wait up to a minute for it to load. Click a tab on it every 10 minutes so it does not fall asleep again.'),
 ('T minus 15 min','Open the deck in presentation mode on slide 1. Open demo/septwin-fallback.mp4 in a video player, paused.'),
 ('T minus 5 min','Window order: deck in front, the SepTwin tab one Alt+Tab away. David has the mouse. Phone timer ready.'),
 ('At T','Goodness gives the 3-minute talk; David advances the slides on the cues below. On "Let me show you", David presses Alt+Tab to the SepTwin tab (Overview, paused at 01:20:00).')]
table([['When','Do this']]+[[a,b] for a,b in steps],[Cm(3.0),Cm(14.4)],size=9)

# ---------- talk ----------
h1('The 3-minute talk (Goodness)')
para('About 453 words, about 3 minutes at a calm pace. The one new sentence is in bold. The opening (slides 2 and 3) and the slide 6 line are Goodness\'s tightened versions; every other word is the approved talk. Grey italic words are the meanings of abbreviations, printed for your memory only: in the talk, say only the dark words, so the timing stays at 3 minutes.',9.5,color=GREY)
t=doc.add_table(rows=1,cols=1); borders(t,'E3D9B8'); c=t.cell(0,0); shade(c,'FBF7EC'); c.width=Cm(17.4)
c.paragraphs[0].text=''
for i,ptxt in enumerate(TALK_FIXED):
    p=c.paragraphs[0] if i==0 else c.add_paragraph()
    add_runs(p,ptxt,11,ptxt==NEW_SENTENCE)
    p.paragraph_format.space_after=Pt(6)
doc.add_paragraph()
h2('Slide cues for David during the talk')
cues=[('1  SepTwin (title)','On screen while Goodness walks up. Move to slide 2 as he starts speaking.'),
 ('2  2 AM. Emeka.','"Picture Emeka, an operator at an older flow station..."'),
 ('3  The line he can\'t see','"Inside the separator, the oil-water line is rising..."'),
 ('4  Found at 8 AM. 0.5%','"Emeka finds out at 8 AM..."'),
 ('5  So we built SepTwin','"So we built SepTwin."'),
 ('6  An AI powered digital twin','"SepTwin is an AI-powered digital twin of the separator."'),
 ('7  23 minutes of warning','"Now replay Emeka\'s night with SepTwin."'),
 ('8  What can I do about it?','"Then Emeka asks, what can I do about it?"'),
 ('9  SepTwin never writes to the plant','"And SepTwin never writes to the plant."'),
 ('10  Built to follow ISA standards','"It connects over OPC Unified Architecture..."'),
 ('11  1.4 cm, simulated, stress-tested with real public data','"We checked our fluid numbers against DWSIM..."'),
 ('12  One real station','"What we need now is one real station."'),
 ('13  Let me show you','"Let me show you." Then Alt+Tab to the SepTwin board.'),
 ('14  What we ask','Demo block 4:05: on "So, to sum up", Alt+Tab back to the deck and show slide 14.'),
 ('15  Summary','When the 2-minute Q&A starts, after "this is SepTwin." Leave it on screen for all questions.')]
table([['Slide','Move to this slide when Goodness says']]+[[a,b] for a,b in cues],[Cm(4.2),Cm(13.2)],size=9)

# ---------- demo ----------
h1('The 5-minute demo: Emeka\'s night, continued')
para('One story, one path. Emeka is on the night shift at an older onshore flow station; the plant clock says 1:20 AM. His quiet Overview, the soft sensor, the surge, ADV-102 rising early, Why it flagged, Acknowledge, the what-if, the advisories grouped into one problem, read-only security, Diagnostics, and then the recap, the ask and the closing line. About 670 written words; about 700 spoken, with the full names said once (about 140 words a minute: keep the pace up, and pause only on the clicks). If you are behind, use the cuts in "If something breaks" below.',10)
h2('Verified plant times on this run (Inflow surge, seed 2, start 01:20:00, 60x)')
table([['Event','Plant time','Notes'],
 ['Pre-show pause','01:20:00','No advisories. Total level about 1.40 m. Estimated interface about 0.62 m.'],
 ['Inflow surge begins','01:30:00','More fluid and more water from the wells.'],
 ['ADV-102 first appears','01:34:55','Water carry-over predicted, High priority. About 15 seconds of wall time after Start. Pause here.'],
 ['ADV-103 appears','01:35:58','Water dump valve at limit or not responding (Medium). Grouping first appears: ADV-103 is shown under ADV-102.'],
 ['ADV-105 appears','01:37:26','Inflow surge (Low).'],
 ['ADV-101 appears','01:42:47','Estimated interface high (Medium). About 12 minutes before the 2% crossing.'],
 ['All three grouped','01:45:00','ADV-102 is the only top-level item; the banner reads "Related: ADV-101, ADV-103, ADV-105" (same root problem, still logged separately). Pause here in the grouping block.'],
 ['True water in oil crosses 2%','01:55:10','About 20 minutes after ADV-102 on this run. Across the 12 simulated test cases: warned in 12 of 12, median 23 minutes.']],
 [Cm(4.2),Cm(2.4),Cm(10.8)],size=9)
h2('Standards named in the demo')
para('SepTwin is built to follow standards from the International Society of Automation (ISA) and the International Electrotechnical Commission (IEC). It is not audited or certified against any of them. Say "built to follow", never "compliant" or "certified".',10)
from stds import STDS, qa_text
table([['Standard','What it is (plain words)','What it made us do']]+[[a,x,y] for a,x,y in STDS],[Cm(3.0),Cm(6.6),Cm(7.8)],size=9)
para('Where the standards are spoken: ISA-101 in the 0:00 block (Overview), ISA-18.2 in the 1:05 block (Why it flagged) and the 2:35 block (consequential suppression), ISA/IEC 62443 and ISA-84 in the 3:05 block (read-only).',9.5,color=GREY)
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
    for r_ in tt.rows[:2]:
        for c_ in r_.cells:
            for p_ in c_.paragraphs: p_.paragraph_format.keep_with_next=True
    doc.add_paragraph().paragraph_format.space_after=Pt(2)
    if b['title'].startswith('One problem'):
        pp=doc.add_paragraph(); pp.alignment=WD_ALIGN_PARAGRAPH.CENTER
        pp.add_run().add_picture(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','screens','fit_1366x700_why_it_flagged.png'),width=Cm(15.5))
        para('What David should see at 01:45:00 (Why it flagged, 1366 x 700 window): ADV-102 on top, and under Related advisories ADV-101, ADV-103 and ADV-105, each with its own raise time.',9,italic=True,color=GREY,align=WD_ALIGN_PARAGRAPH.CENTER)

# ---------- fallbacks ----------
h1('If something breaks (setup, never spoken)')
for t in ['Wrong scenario, seed or time before you start: Reset, run the 4799-second curl step again, and start the first block again.',
 'Laptop board will not load or freezes: switch to the Render window. Reset, Inflow surge, seed 2, 60x, press Start and Pause near 01:20:00 (about 80 seconds), then carry on. Goodness bridges: "Same night, on the hosted copy."',
 'Render also fails: play demo/septwin-fallback.mp4 and narrate the same story over it. That recording is from the 24 November build, so ADV-102 appears later (about 01:39); say "about 20 minutes of warning on our current build" and do not quote the old 16-minute figure.',
 'ADV-102 has not appeared by 01:38: pause, check Inflow surge and seed 2; if wrong, go to the fallback video.',
 'What-if still computing at 2:30: leave it and carry on with the grouping block; Goodness has already said it runs on a copy.',
 'Behind at 2:35: skip the grouping run; say "If nobody acts, more advisories come, and SepTwin shows them as related under ADV-102: one problem, not a flood." Behind at 3:40: one sentence on read-only, then Grafana and Diagnostics in one breath each. Never cut the recap, the ask or the closing line.',
 'Grouping list empty (grouping is on by default; it is off only if SEPTWIN_ALARM_GROUPING=0 was set): stay on Overview and point at the advisory list; Goodness says the same line.']:
    bullet(t)
h2('What not to show live')
for t in ['Live Grafana (not installed). Only the saved view, in the fixed 10-second step at 3:40.',
 'Communications freeze (Comms freeze), DP drift or any other scenario in the dropdown. They are there if a judge asks afterwards. If a judge asks "what else can it catch?", Goodness answers in words: the scenario menu also has a stuck dump valve, foaming, level transmitter drift, DP drift, slugging and a comms freeze; see J12.',
 'The OPC UA demo on port 8001.',
 'The fallback video as the planned path.']:
    bullet(t)

# ---------- Q&A and facts (verbatim from the approved document) ----------
tail=json.load(open('/workspace/deck_work/qa_tail.json'))
for style,text in tail[:-1]:
    if text=='Facts to keep honest':
        h2('10. Which standards?')
        para('We built SepTwin to follow five International Society of Automation (ISA) standards. For each, first what it is, then what it made us do. '+qa_text(),10)
        h2('11. Do brownfield stations really have no interface instrument?')
        para('Many do have one: a local displacer or radar on the vessel that drives the water dump valve. The problem is that this reading is often not on the control-room screen, or it is not trusted, so the station finds out late. We do not have a count of how many Nigerian stations are like this, and we will not invent one. What we can show: some Nigerian fields are old and still producing (a Society of Petroleum Engineers (SPE) Annual Technical Conference and Exhibition (ATCE) 2024 abstract says Ughelli East, Ughelli West and Utorogu, discovered in 1959 to 1964, are still producing); at least one contractor describes upgrading a flow station from pneumatic to electric operation (Lee Engineering project page, Odidi and Jones Creek); and the Society of Petroleum Engineers (SPE) Journal of Petroleum Technology (JPT) "Savvy Separator" article (2017) says poor separator performance gives water in the oil that misses sales specification. That is why we say "many older stations", never "most".',10)
        h2('12. What is a soft sensor, and how accurate is it?')
        para('A soft sensor is a value the software calculates instead of measuring with its own instrument. The pressure, temperature, level and flow transmitters on the vessel are hard sensors: real instruments. SepTwin is a soft sensor for the oil-water line: its physics model of the vessel, inside an Extended Kalman Filter (EKF), turns those readings into an estimate with an uncertainty band. A machine learning (ML) regressor then refines the water-in-oil estimate, and is used only when it beats the physics. How accurate: on simulated quiet and hidden-hazard runs, the oil-water line estimate had a mean root mean square (RMS) error of 0.039 metres and a worst maximum error of 0.102 metres (latest committed test round; the first campaign on 24 November gave 0.048 metres and 0.138 metres). The target was at most 0.08 metres, with a maximum of at most 0.15 metres. It is not met with foaming, a drifting level transmitter or a drifting DP transmitter; there SepTwin raises ADV-106 (low confidence) instead of a firm advisory. All of these numbers are from simulation, not a real station. It is an estimate, never perfect.',10)
    if text in ('Q&A: likely questions','Facts to keep honest'): h1(text)
    elif text in ('Machine learning','Security and network (repo only)') or (text[:2].rstrip('.').isdigit() and text[1:3] in ('. ',)) : h2(text)
    elif style.startswith('List'): bullet(text)
    else: para(text,10)
bullet('Not ISA/IEC 62443 certified. We claim the design direction only.')
para('Sources: docs/DEMO_SCRIPT.md on main (verified 2 December 2026 timings), render.yaml, scripts/run_demo.sh, docs/HOSTING.md, addons/windows. All numbers on the screens are simulated.',9,italic=True,color=GREY,before=6)

from qa_new import CORRECTIONS, LESSON_QA, ROUNDS, JUDGE_INTRO, JUDGE_QA
h1('Lesson corrections')
para('Things we said wrongly in practice, and the safe version. Learn the right-hand side of each.',10,italic=True,color=GREY)
for t in CORRECTIONS: bullet(t)
h1('Questions from our lessons')
for n,(qq,aa) in enumerate(LESSON_QA,1):
    h2(f'L{n}. {qq}'); para(aa,10)
h1('Test questions by round, with model answers')
for title,items in ROUNDS:
    h2(title)
    for qq,aa in items:
        _kwn(para('Q: '+qq,10,True,after=1)); para('A: '+aa,10)
h1('Likely ISA judge questions')
para(JUDGE_INTRO,9.5,italic=True,color=GREY)
for n,(qq,aa) in enumerate(JUDGE_QA,1):
    h2(f'J{n}. {qq}'); para(aa,10)


# ---------- glossary ----------
RAW[0]=True
h1('Every abbreviation, in full').paragraph_format.page_break_before=True
para('Alphabetical. Checked against docs/SEPTWIN_MASTER.md (section 13 glossary and section 12 sources) and the official names of each organisation or standard. Entries marked "not in this pitch" are not used in the talk, demo or deck, but a judge may ask.',9.5,color=GREY)
GL=[
 ('3W','Not an abbreviation: the name of the Petrobras dataset','Petrobras public dataset of real oil-well events; we replayed its real slugging as inflow (periods 47 to 104 min).'),
 ('LIC-102','Level Indicating Controller 102','The local interface controller on the water dump valve in our model; its reading is not sent to the control room.'),
 ('mA','milliamp','Unit of the 4 to 20 milliamp electronic instrument signal.'),
 ('NGN, ₦','Nigerian naira','Currency of the pilot kit estimate (7,015,000 naira).'),
 ('NNRA','Nigerian Nuclear Regulatory Authority','Licenses radioactive sources, such as those in nucleonic interface profilers.'),
 ('NOK','Norwegian kroner','Currency of the Shell Nyhamna twin figure (about 100 million).'),
 ('PRONTO','Name of the Cranfield University benchmark; no expansion used in our sources','Real laboratory rig data (air and water) whose level signals we used for checks.'),
 ('psi','pounds per square inch','Unit of the 3 to 15 pounds per square inch pneumatic signal.'),
 ('SPDC','Shell Petroleum Development Company of Nigeria','Shell company in Nigeria; put out a 2024 brownfield facilities upgrade tender.'),
 ('UNIVPM','Università Politecnica delle Marche','Italian university whose public laboratory level recordings we used for checks.'),
 ('ACKED','acknowledged','The advisory state after the operator presses Acknowledge on SepTwin.'),
 ('ADV','Advisory','SepTwin\'s ten operator messages, ADV-101 to ADV-110 (for example ADV-102, water carry-over predicted).'),
 ('AI','artificial intelligence','Here: the machine learning model that sharpens the water-in-oil estimate.'),
 ('AM / PM','ante meridiem / post meridiem (Latin)','Before noon / after noon.'),
 ('BS&W','basic sediment and water','The water and solids left in crude oil; buyers set a limit on it (not in this pitch; appears in an industry source in the master file).'),
 ('ATCE','Annual Technical Conference and Exhibition','The Society of Petroleum Engineers yearly conference; source of the Ughelli and Utorogu abstract (Q&A 11).'),
 ('JPT','Journal of Petroleum Technology','The Society of Petroleum Engineers magazine; source of the Savvy Separator article (Q&A 11).'),
 ('CC, CC0, CC BY, CC BY-SA','Creative Commons; CC0 = public domain dedication; BY = Attribution; SA = ShareAlike','The free licences of the deck photos (credits on the last slide).'),
 ('CPU','central processing unit','The computer\'s processor.'),
 ('DCS','distributed control system','The plant\'s main control system (not in this pitch).'),
 ('DP','differential pressure','The pressure difference between a bottom and a top nozzle; heavier water raises it, so it tracks the oil-water line.'),
 ('DPT-101','Differential Pressure Transmitter 101','The DP transmitter SepTwin adds (tag name); it measures the pressure difference from the top to the bottom of the tank.'),
 ('Off-spec','off-specification','Crude that no longer meets its limit, for example more than half a percent sediment and water at the export terminals.'),
 ('Comms freeze','communications freeze','A demo scenario in which the published instrument values stop updating while the local control loops keep running; stale tags raise ADV-106.'),
 ('DWSIM','No official expansion','An open-source chemical process simulator by Daniel Wagner Oliveira de Medeiros. The name is often read as "Daniel Wagner simulator", but the project does not publish an official expansion; say "DWSIM, a free, open-source chemical process simulator".'),
 ('EKF','extended Kalman filter','A method that blends a physics model with noisy readings to estimate hidden values with an uncertainty band (written in full in the pitch).'),
 ('EST','estimated','Marks a SepTwin estimate on the screen, not a station instrument.'),
 ('FT-101G / FT-101O / FT-101W','Flow Transmitter 101 Gas / Oil / Water','Tag names of the three outlet flow meters on the separator.'),
 ('GOR','gas-oil ratio','Gas volume per oil volume (Q&A 4 says it in full).'),
 ('HDMI','High-Definition Multimedia Interface','The cable that connects the laptop to the projector.'),
 ('HMI','human-machine interface','The operator\'s screens; ISA-101 is the standard for them (not in this pitch).'),
 ('IEC','International Electrotechnical Commission','International standards body; co-publishes 62443 with ISA and publishes 61511.'),
 ('IEC 61511','International Electrotechnical Commission 61511','Functional safety standard for safety instrumented systems; ISA-84 is the matching ISA standard.'),
 ('ISA','International Society of Automation','The standards body and organiser of this challenge (ISA Nigeria Section).'),
 ('ISA-18.2','International Society of Automation 18.2','Alarm management: cause, consequence, operator action, priority, time to respond.'),
 ('ISA-84','International Society of Automation 84','Functional safety; SepTwin is advisory only and outside the safety system.'),
 ('ISA-88','International Society of Automation 88','Batch control; not applicable, because a separator is a continuous process.'),
 ('ISA-95','International Society of Automation 95','How plant and business systems connect, in Levels 0 to 4; SepTwin sits at Level 3.'),
 ('ISA-101','International Society of Automation 101','Operator screen (human-machine interface) design: grey when normal, colour only when abnormal.'),
 ('ISA/IEC 62443 (also written ISA-62443)','International Society of Automation and International Electrotechnical Commission 62443','Industrial cybersecurity: zones, conduits, security levels; SepTwin uses one read-only conduit.'),
 ('LG-101','Level Gauge 101','The operator-entered sight-glass or try-cock reading of the oil-water line (asked for by ADV-110).'),
 ('LT-101','Level Transmitter 101','Tag name of the total liquid level instrument on the separator.'),
 ('ML','machine learning','Software that learns a pattern from examples; here, from 40 simulated runs (written in full in the pitch).'),
 ('MP4','MPEG-4 Part 14 (MPEG = Moving Picture Experts Group)','The video file format of the fallback recording.'),
 ('NEITI','Nigeria Extractive Industries Transparency Initiative','Source of the 0.5% sediment and water limit at the export terminals (2017 audit).'),
 ('NEMA','National Electrical Manufacturers Association','A United States standards body for electrical equipment and enclosures (not in this pitch; listed because a judge asked before).'),
 ('NNPC','Nigerian National Petroleum Company Limited (formerly Nigerian National Petroleum Corporation)','Nigeria\'s national oil company (not in this pitch; appears in a master-file source).'),
 ('NUPRC','Nigerian Upstream Petroleum Regulatory Commission','Regulator of upstream oil and gas in Nigeria under the Petroleum Industry Act 2021 (not in this pitch).'),
 ('OPC','Open Platform Communications','Family of industrial data-exchange standards from the OPC Foundation.'),
 ('OPC UA','Open Platform Communications Unified Architecture','The standard data link SepTwin uses, read-only.'),
 ('PDF','Portable Document Format','The file type of the deck and script exports.'),
 ('PEO ACWA','Program Executive Office, Assembled Chemical Weapons Alternatives','United States Army office that published one of the deck photos (photo credit).'),
 ('PLC','programmable logic controller','A small industrial control computer (not in this pitch).'),
 ('PT-101','Pressure Transmitter 101','Tag name of the separator pressure instrument.'),
 ('Q&A','questions and answers','The 2-minute question time after the demo.'),
 ('RMS','root-mean-square','A way of averaging errors (not in this pitch).'),
 ('SHA (in Basic256Sha256)','Secure Hash Algorithm','Part of the name of the OPC UA security policy in the optional sign-and-encrypt mode.'),
 ('SL','security level','ISA/IEC 62443 target strength of protection (not in this pitch; the proposal assumed SL 2).'),
 ('Soft sensor','Not an abbreviation: a term','A value calculated from other instruments instead of measured by its own instrument. In SepTwin: the oil-water line (physics model inside the Extended Kalman Filter (EKF)) and water in oil (refined by the machine learning (ML) regressor), each with an uncertainty band. The real transmitters are hard sensors. See Q&A 12.'),
 ('SPE','Society of Petroleum Engineers','Professional body; two sources in Q&A 11 are from its conference and journal.'),
 ('SR','system requirement','Numbered requirement in ISA/IEC 62443-3-3, for example SR 1.1 (not in this pitch).'),
 ('TT-101','Temperature Transmitter 101','Tag name of the separator temperature instrument.'),
 ('UNACK','unacknowledged','The advisory state before the operator responds.'),
 ('V-101','Vessel 101','Tag name of the separator itself.'),
 ('WAT','West Africa Time','Nigeria\'s time zone, one hour ahead of Coordinated Universal Time.'),
 ('Wi-Fi','No expansion','A trademark of the Wi-Fi Alliance; it is not short for anything.'),
]
GL.sort(key=lambda g:g[0].lower())
from abbrev import plain
table([['Abbreviation','Full meaning','In plain words']]+[[g[0],g[1],plain(g[2])] for g in GL],[Cm(3.6),Cm(5.6),Cm(8.2)],size=9)
RAW[0]=False

# ---------- image credits ----------
h1('Image credits')
para('The deck photos come from Wikimedia Commons under Creative Commons (CC) licences. They were tinted blue and cropped for the deck. The credits are kept here and in docs/deck_assets/CREDITS.md, not on the slides.',10).paragraph_format.keep_with_next=True
RAW[0]=True
table([['Photo','Used on','Author','Licence','Source']]+[
 ['night_refinery.jpg','Slides 1 and 15','W.carter','CC0 1.0','commons.wikimedia.org/wiki/File:Preemraff_Lysekil_oil_refinery_on_a_foggy_night.jpg'],
 ['control_room2.jpg','Slide 2','Program Executive Office, Assembled Chemical Weapons Alternatives (PEO ACWA)','CC BY 2.0','commons.wikimedia.org/wiki/File:Blue_Grass_Chemical_Agent-Destruction_Pilot_Plant_Control_Room_Operator_(39487147175).jpg'],
 ['thevenard.jpg','Slide 4','Glen Dillon','CC BY 3.0','commons.wikimedia.org/wiki/File:Thevenard_Island_Facilities.jpg'],
 ['windfall_nigeria.jpg','Slide 12','Windfallengprojectsltd','CC BY-SA 4.0','commons.wikimedia.org/wiki/File:WINDFALL_ENGINEERING_AT_WORK_OFFSHORE_NIGERIA.jpg']],
 [Cm(2.8),Cm(2.2),Cm(3.6),Cm(2.0),Cm(6.8)],size=8.5)
RAW[0]=False
para('The tinted version of the CC BY-SA 4.0 photo is shared under CC BY-SA 4.0. SepTwin screenshots are our own captures of the simulated app.',9.5,color=GREY)

# ---------- appendix: David's cue sheet (landscape) ----------
from docx.enum.section import WD_SECTION
from build_cue import add_sheet, landscape
landscape(doc.add_section(WD_SECTION.NEW_PAGE))
add_sheet(doc)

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
