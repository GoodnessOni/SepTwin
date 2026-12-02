import json, subprocess, time, urllib.request, base64, sys, shutil
sys.path.insert(0, "/workspace/septwin-sim/scripts")
from record_fallback import CDP
BASE="http://127.0.0.1:8150"; DBG=9333; OUT="/workspace/deck_work/shots/"
def post(path, body=None):
    req=urllib.request.Request(BASE+path, data=json.dumps(body or {}).encode(), headers={"content-type":"application/json"}, method="POST")
    return json.loads(urllib.request.urlopen(req, timeout=120).read())
chrome=subprocess.Popen(["google-chrome","--headless=new","--user-data-dir=/tmp/septwin-cap","--no-first-run","--disable-gpu","--no-sandbox",
  f"--remote-debugging-port={DBG}","--window-size=1920,1080","--force-device-scale-factor=1",BASE+"/"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
time.sleep(5)
tabs=json.loads(urllib.request.urlopen(f"http://127.0.0.1:{DBG}/json/list").read())
cdp=CDP([t for t in tabs if t["type"]=="page"][0]["webSocketDebuggerUrl"])
cdp.call("Emulation.setDeviceMetricsOverride",{"width":1920,"height":1080,"deviceScaleFactor":1,"mobile":False})
time.sleep(4)
def shot(name):
    time.sleep(2.5)
    d=cdp.call("Page.captureScreenshot",{"format":"png"},timeout=30)["data"]
    open(OUT+name+".png","wb").write(base64.b64decode(d)); print("shot",name)
def tab(s): cdp.js(f"document.querySelector('.tab[data-screen=\"{s}\"]').click()")
cdp.click("#btn-reset"); time.sleep(2)
r=post("/api/session/step",{"seconds":4799}); print(r.get("t_label"))
tab("overview"); shot("01_overview_0120")
tab("separator"); shot("02_separator_0120")
r=post("/api/session/step",{"seconds":895}); print(r.get("t_label"))
tab("overview"); shot("03_overview_adv102")
tab("why-it-flagged"); shot("04_why_flagged")
tab("separator"); shot("05_separator_adv102")
tab("trends"); time.sleep(2); shot("06_trends")
tab("why-it-flagged"); time.sleep(1); cdp.click("#btn-ack"); shot("07_acked")
tab("what-if"); cdp.click("#btn-whatif"); time.sleep(45); shot("08_whatif")
tab("diagnostics"); shot("09_diagnostics")
cdp.close(); chrome.terminate()
