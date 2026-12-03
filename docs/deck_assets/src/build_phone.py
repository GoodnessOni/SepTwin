# Phone version of Goodness's demo script: one step per page, exact spoken words from content.py DEMO. No em dashes.
import re, html, subprocess, sys, os
from content import DEMO
from abbrev import segments
DOCS = '/workspace/septwin-sim/docs'
NUM = re.compile(r"(?<![-\w./])(?<!IEC )(\b\d{1,2}:\d{2}(?::\d{2})?(?:\s?AM)?|\b\d[\d,]*(?:\.\d+)?(?:\s?(?:percent|metres|minutes|centimetres|naira|of 12|%))?|\bADV-\d+)")
def esc_num(t):
    out = []; pos = 0
    for m in NUM.finditer(t):
        out.append(html.escape(t[pos:m.start()])); out.append('<b>' + html.escape(m.group(0)) + '</b>'); pos = m.end()
    out.append(html.escape(t[pos:])); return ''.join(out)
def render(text, seen):
    # stage directions like (Banner:) are not spoken
    pre = ''
    m = re.match(r'^\((\w+):\)\s*', text)
    if m: pre = f'<span class="dir">({m.group(1)} on screen:)</span> '; text = text[m.end():]
    segs = segments(text); out = []; i = 0
    while i < len(segs):
        t, isfull = segs[i]
        if isfull and t.endswith(' ('):
            ab = segs[i+1][0]
            key = re.sub(r'-\d+$', '-', ab) if ab.startswith('ADV-') else ab
            if key not in seen:
                seen.add(key); out.append(f'{esc_num(ab)} <span class="full">({html.escape(t[:-2])})</span>')
            else: out.append(esc_num(ab))
            i += 3; continue
        out.append(esc_num(t)); i += 1
    return pre + ''.join(out)
def plainlen(h): return len(re.sub('<[^>]+>', '', h))
def sentences(p): return re.split(r'(?<=[.?!"])\s+(?=[A-Z(])', p)
def overall(t):
    a, b = t.split(' to ')
    f = lambda x: '%d:%02d' % divmod(sum(int(v) * k for v, k in zip(x.split(':'), (60, 1))) + 180, 60)
    return f'{f(a)} to {f(b)}'
def build_pages(budget1, budget2):
    pages = []
    for n, d in enumerate(DEMO, 1):
        seen = set(); paras = []
        for s in d['says']:
            parts = sentences(s); paras.append([render(x, seen) for x in parts])
        chunks = [[]]; used = 0; first = True
        for para in paras:
            cur = []
            for sent in para:
                lim = budget1 if first else budget2
                if used + plainlen(sent) > lim and (cur or chunks[-1]):
                    if cur: chunks[-1].append(' '.join(cur)); cur = []
                    chunks.append([]); used = 0; first = False
                cur.append(sent); used += plainlen(sent) + 1
            if cur: chunks[-1].append(' '.join(cur)); used += 25
        for k, c in enumerate(chunks):
            pages.append(dict(n=n, title=d['title'], t=d['t'], o=overall(d['t']), screen=d.get('screen', ''), cont=k > 0, paras=c))
    return pages
CSS_PRINT = '''@page { size: 108mm 234mm; margin: 0 }
body { margin: 0; font-family: "Liberation Sans", Arial, sans-serif; background: #fff; color: #000 }
.pg { width: 108mm; height: 234mm; box-sizing: border-box; padding: 6mm 5mm; break-after: page; overflow: hidden; position: relative }
.h { font-size: 28pt; font-weight: 700; line-height: 1.1; margin: 0 0 2mm }
.tm { font-size: 18pt; font-weight: 700; background: #000; color: #fff; padding: 1mm 2mm; margin-bottom: 3mm; display: inline-block }
.cont { font-size: 18pt; font-style: italic; margin-bottom: 2mm }
p { font-size: 22pt; line-height: 1.22; margin: 0 0 3mm }
b { font-weight: 900; background: #FFE680 }
.full { font-style: italic; color: #333 }
.dir { font-style: italic; color: #444; font-size: 18pt }
.ft { position: absolute; bottom: 3mm; left: 5mm; right: 5mm; font-size: 12pt; color: #444 }
.pg.end { background: #0B1F3A; color: #fff }
'''
def page_html(p, total, idx):
    head = f'<div class="h">{p["n"]}. {html.escape(p["title"])}</div>'
    head += f'<div class="tm">Demo {p["t"]} | Overall {p["o"]}</div>'
    if p['cont']: head += '<div class="cont">(continued)</div>'
    body = ''.join(f'<p>{x}</p>' for x in p['paras'])
    return f'<div class="pg">{head}{body}<div class="ft">Page {idx} of {total}</div></div>'
def make_pdf(pages):
    total = len(pages)
    doc = f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS_PRINT}</style></head><body>' + ''.join(page_html(p, total, i + 1) for i, p in enumerate(pages)) + '</body></html>'
    open('/tmp/phone_print.html', 'w').write(doc)
    subprocess.run(['google-chrome', '--headless', '--no-sandbox', '--disable-gpu', '--no-pdf-header-footer', f'--print-to-pdf={DOCS}/SEPTWIN_DEMO_PHONE.pdf', 'file:///tmp/phone_print.html'], capture_output=True)
if __name__ == '__main__':
    b1, b2 = int(sys.argv[1]), int(sys.argv[2])
    pages = build_pages(b1, b2); make_pdf(pages); print('pages', len(pages))
    import json; json.dump(pages, open('/tmp/phone_pages.json', 'w'))

def make_html():
    secs = []
    for n, d in enumerate(DEMO, 1):
        seen = set()
        body = ''.join(f'<p>{render(s, seen)}</p>' for s in d['says'])
        secs.append(f'<section><div class="h">{n}. {html.escape(d["title"])}</div><div class="tm">Demo {d["t"]} | Overall {overall(d["t"])}</div>{body}<div class="ft">Step {n} of {len(DEMO)}. Swipe up for the next step.</div></section>')
    css = '''html,body{margin:0;background:#fff;color:#000;font-family:Arial,"Liberation Sans",sans-serif}
html{scroll-snap-type:y proximity}
section{min-height:100vh;box-sizing:border-box;padding:18px 16px 28px;scroll-snap-align:start;border-bottom:6px solid #000}
.h{font-size:36px;font-weight:700;line-height:1.1;margin-bottom:8px}
.tm{display:inline-block;background:#000;color:#fff;font-size:24px;font-weight:700;padding:4px 8px;margin-bottom:12px}
p{font-size:30px;line-height:1.3;margin:0 0 14px}
b{font-weight:900;background:#FFE680}
.full{font-style:italic;color:#333}
.dir{font-style:italic;color:#444;font-size:24px}
.ft{font-size:18px;color:#444;margin-top:10px}'''
    doc = f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SepTwin demo: what I say</title><style>{css}</style></head><body>{"".join(secs)}</body></html>'
    open(f'{DOCS}/SEPTWIN_DEMO_PHONE.html', 'w').write(doc)
make_html()
