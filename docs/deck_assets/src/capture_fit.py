import json, subprocess, time, urllib.request, base64, sys
sys.path.insert(0, "/workspace/septwin-sim/scripts")
from record_fallback import CDP
BASE="http://127.0.0.1:8150"; DBG=9334; OUT="/workspace/deck_work/shots_fit/"; W,H=1366,700
def post(path, body=None):
    req=urllib.request.Request(BASE+path, data=json.dumps(body or {}).encode(), headers={"content-type":"application/json"}, method="POST")
    return json.loads(urllib.request.urlopen(req, timeout=120).read())
chrome=subprocess.Popen(["google-chrome","--headless=new","--user-data-dir=/tmp/septwin-cap2","--no-first-run","--disable-gpu","--no-sandbox",
  f"--remote-debugging-port={DBG}",f"--window-size={W},{H}","--force-device-scale-factor=1",BASE+"/"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
time.sleep(5)
tabs=json.loads(urllib.request.urlopen(f"http://127.0.0.1:{DBG}/json/list").read())
cdp=CDP([t for t in tabs if t["type"]=="page"][0]["webSocketDebuggerUrl"])
cdp.call("Emulation.setDeviceMetricsOverride",{"width":W,"height":H,"deviceScaleFactor":1,"mobile":False})
time.sleep(4)
def shot(name):
    time.sleep(2.5)
    d=cdp.call("Page.captureScreenshot",{"format":"png"},timeout=30)["data"]
    open(OUT+name+".png","wb").write(base64.b64decode(d)); print("shot",name)
def tab(s): cdp.js(f"document.querySelector('.tab[data-screen=\"{s}\"]').click()")
cdp.click("#btn-reset"); time.sleep(2)
r=post("/api/session/step",{"seconds":4799}); print(r.get("t_label"))
tab("overview"); shot("fit_1366x700_overview_0120")
r=post("/api/session/step",{"seconds":895}); print(r.get("t_label"))
tab("overview"); shot("fit_1366x700_overview_adv102")
tab("why-it-flagged"); shot("fit_1366x700_why_it_flagged_0134")
cdp.click("#btn-ack"); shot("fit_1366x700_acked_0134")
tab("what-if"); cdp.click("#btn-whatif"); time.sleep(50); shot("fit_1366x700_what_if_results")
cdp.close(); chrome.terminate()
