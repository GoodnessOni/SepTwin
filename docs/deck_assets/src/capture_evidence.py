"""Screenshot the DWSIM and OPC UA evidence overlays at 1280x650 and 1366x700."""
import json, os, subprocess, sys, time, urllib.request, base64, socket
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
from record_fallback import CDP

OUT = ROOT / "docs" / "deck_assets" / "screens"
HOST = "127.0.0.1"
PORT = int(os.environ.get("SEPTWIN_EVIDENCE_PORT", "8150"))
DBG = int(os.environ.get("SEPTWIN_EVIDENCE_CDP", "9335"))
BASE = f"http://{HOST}:{PORT}"


def port_free(port):
    with socket.socket() as s:
        try:
            s.bind((HOST, port))
            return True
        except OSError:
            return False


def wait_http(timeout=30):
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        try:
            urllib.request.urlopen(BASE + "/api/scenarios", timeout=2).read()
            return
        except Exception as e:
            last = e
            time.sleep(0.3)
    raise RuntimeError(f"demo did not start: {last}")


def shot(cdp, name):
    time.sleep(1.2)
    d = cdp.call("Page.captureScreenshot", {"format": "png"}, timeout=30)["data"]
    path = OUT / (name + ".png")
    path.write_bytes(base64.b64decode(d))
    print("shot", path, "bytes", path.stat().st_size, flush=True)


def overflow_report(cdp, label):
    info = cdp.js("""
    (() => {
      const doc = document.documentElement;
      const body = document.body;
      const ov = document.querySelector('.evidence-overlay.show');
      const card = ov ? ov.querySelector('.card') : null;
      return {
        docScrollWidth: doc.scrollWidth,
        docClientWidth: doc.clientWidth,
        bodyScrollWidth: body.scrollWidth,
        ovScrollWidth: ov ? ov.scrollWidth : null,
        ovClientWidth: ov ? ov.clientWidth : null,
        cardScrollWidth: card ? card.scrollWidth : null,
        cardClientWidth: card ? card.clientWidth : null,
        cardScrollHeight: card ? card.scrollHeight : null,
        cardClientHeight: card ? card.clientHeight : null,
        headlineFont: (document.querySelector('.evidence-overlay.show .hi .n') || {}).textContent
          ? getComputedStyle(document.querySelector('.evidence-overlay.show .hi .n')).fontSize
          : null,
        bodyFont: (document.querySelector('.evidence-overlay.show p') || {})
          ? (document.querySelector('.evidence-overlay.show p')
             ? getComputedStyle(document.querySelector('.evidence-overlay.show p')).fontSize
             : null)
          : null
      };
    })()
    """)
    print(label, json.dumps(info), flush=True)
    return info


def capture_size(w, h):
    chrome = subprocess.Popen([
        "google-chrome", "--headless=new",
        f"--user-data-dir=/tmp/septwin-ev-{w}",
        "--no-first-run", "--disable-gpu", "--no-sandbox",
        f"--remote-debugging-port={DBG}",
        f"--window-size={w},{h}",
        "--force-device-scale-factor=1",
        BASE + "/",
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(5)
        tabs = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{DBG}/json/list").read())
        page = [t for t in tabs if t.get("type") == "page"][0]
        cdp = CDP(page["webSocketDebuggerUrl"])
        cdp.call("Emulation.setDeviceMetricsOverride", {
            "width": w, "height": h, "deviceScaleFactor": 1, "mobile": False,
        })
        time.sleep(2)
        cdp.click("#btn-dwsim-evidence")
        time.sleep(0.8)
        overflow_report(cdp, f"{w}x{h} dwsim")
        shot(cdp, f"evidence_dwsim_{w}x{h}")
        cdp.js("document.getElementById('dwsim-overlay-close').click()")
        time.sleep(0.4)
        cdp.click("#btn-opcua-evidence")
        time.sleep(1.0)
        overflow_report(cdp, f"{w}x{h} opcua")
        shot(cdp, f"evidence_opcua_{w}x{h}")
        cdp.js("document.getElementById('opcua-overlay-close').click()")
        cdp.close()
    finally:
        chrome.terminate()
        try:
            chrome.wait(timeout=5)
        except Exception:
            chrome.kill()


def main():
    if not port_free(PORT):
        raise SystemExit(f"port {PORT} is busy")
    env = os.environ.copy()
    env["OMP_NUM_THREADS"] = "1"
    env["SEPTWIN_SESSION_FALLBACK"] = "1"
    srv = subprocess.Popen(
        [str(ROOT / ".venv" / "bin" / "python"), "-m", "uvicorn",
         "septwin.demo.app:app", "--host", HOST, "--port", str(PORT)],
        cwd=str(ROOT), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )
    try:
        wait_http()
        capture_size(1280, 650)
        capture_size(1366, 700)
    finally:
        srv.terminate()
        try:
            srv.wait(timeout=5)
        except Exception:
            srv.kill()


if __name__ == "__main__":
    main()
