"""One command for the SepTwin additions (the plain demo is still scripts/run_demo.sh).

    python -m septwin.addons.run --opcua              # plant OPC UA server + SepTwin reading via OPC UA
    python -m septwin.addons.run --grafana            # also copy data to InfluxDB for Grafana
    python -m septwin.addons.run --opcua --grafana    # both

Opens the same dashboard at http://127.0.0.1:8000. All values simulated; the twin is read only.
"""
from __future__ import annotations

import argparse
import os
import sys


def build(opcua: bool, grafana: bool, opc_endpoint: str | None = None, security: str | None = None,
          influx_url: str | None = None):
    """Patch the base app's registry factory (this process only) and return (app, link, sink)."""
    import septwin.demo.app as base
    from septwin.addons.session import make_registry
    link = sink = None
    if opcua:
        from septwin.addons.opcua.link import OpcUaLink
        from septwin.addons.opcua.security import LinkSecurity
        from septwin.addons.opcua.tags import DEFAULT_ENDPOINT
        link = OpcUaLink(endpoint=opc_endpoint or DEFAULT_ENDPOINT,
                         security=LinkSecurity.from_env(security)).start()
    if grafana:
        from septwin.addons.grafana.influx_sink import InfluxSink
        sink = InfluxSink(url=influx_url)
    base.SessionRegistry = make_registry(opc_link=link, sink=sink)

    base.app.state.addons = {"opcua": link, "timeseries": sink}
    if not any(getattr(r, "path", None) == "/api/addons" for r in base.app.routes):
        @base.app.get("/api/addons")
        def addons_status():
            cur = base.app.state.addons
            return {"simulated": True,
                    "opcua": cur["opcua"].stats() if cur["opcua"] else None,
                    "timeseries": cur["timeseries"].stats() if cur["timeseries"] else None}
    return base.app, link, sink


def main(argv=None):
    ap = argparse.ArgumentParser(description="SepTwin demo with optional additions")
    ap.add_argument("--opcua", action="store_true", help="read the plant over OPC UA (read only)")
    ap.add_argument("--grafana", action="store_true", help="copy data to InfluxDB for Grafana")
    ap.add_argument("--opc-endpoint", default=None, help="default opc.tcp://127.0.0.1:4840/septwin/")
    ap.add_argument("--security", choices=("none", "sign-encrypt"), default=None)
    ap.add_argument("--influx-url", default=None, help="default http://127.0.0.1:8086")
    ap.add_argument("--host", default=os.environ.get("SEPTWIN_HOST", "127.0.0.1"))
    ap.add_argument("--port", type=int, default=int(os.environ.get("SEPTWIN_PORT", "8000")))
    a = ap.parse_args(argv)
    if not (a.opcua or a.grafana):
        print("Nothing to add. Use --opcua and/or --grafana, or run the plain demo with scripts/run_demo.sh",
              file=sys.stderr)
        return 2
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    import uvicorn
    app, link, sink = build(a.opcua, a.grafana, a.opc_endpoint, a.security, a.influx_url)
    print(f"SepTwin demo at http://{a.host}:{a.port}  (all values simulated; the twin is read only)")
    if link:
        print(f"  OPC UA: plant server {link.endpoint}  security={link.security.mode}  "
              f"SepTwin reads every tag over OPC UA (no writes possible)")
    if sink:
        print(f"  Time series: {sink.url} database '{sink.db}'  Grafana: http://127.0.0.1:3000")
    try:
        uvicorn.run(app, host=a.host, port=a.port, log_level="warning")
    finally:
        if sink:
            sink.close()
        if link:
            link.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
