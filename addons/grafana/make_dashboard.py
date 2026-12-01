"""Generate dashboards/septwin.json (the provisioned Grafana dashboard). Run after edits:
    python addons/grafana/make_dashboard.py
"""
import json
from pathlib import Path

DS = {"type": "influxdb", "uid": "septwin-influx"}
_id = [0]


def q(sql, alias=None, ref="A", fmt="time_series"):
    t = {"refId": ref, "datasource": DS, "rawQuery": True, "query": sql, "resultFormat": fmt}
    if alias:
        t["alias"] = alias
    return t


def mean(meas, field, alias, ref):
    return q(f'SELECT mean("{field}") FROM "{meas}" WHERE $timeFilter GROUP BY time($__interval) fill(none)',
             alias, ref)


def last(meas, field, alias, ref):
    return q(f'SELECT last("{field}") FROM "{meas}" WHERE $timeFilter GROUP BY time($__interval) fill(none)',
             alias, ref)


def panel(kind, title, x, y, w, h, targets, **extra):
    _id[0] += 1
    p = {"id": _id[0], "type": kind, "title": title, "datasource": DS,
         "gridPos": {"x": x, "y": y, "w": w, "h": h}, "targets": targets}
    p.update(extra)
    return p


def ts_defaults(unit, minv=None, maxv=None, thresholds=None):
    d = {"unit": unit, "custom": {"lineWidth": 2, "fillOpacity": 0, "showPoints": "never", "spanNulls": True}}
    if minv is not None:
        d["min"] = minv
    if maxv is not None:
        d["max"] = maxv
    if thresholds:
        d["thresholds"] = {"mode": "absolute", "steps": thresholds}
        d["custom"]["thresholdsStyle"] = {"mode": "line"}
    return d


def ov(name, props):
    return {"matcher": {"id": "byName", "options": name},
            "properties": [{"id": k, "value": v} for k, v in props.items()]}


def color(c):
    return {"mode": "fixed", "fixedColor": c}


panels = []
panels.append(panel("text", "", 0, 0, 24, 2, [], options={"mode": "markdown", "content":
    "**SepTwin V-101, simulated flow station.** Read-only advisory twin: it never writes to the plant, "
    "the PLC or the safety system. **All values are simulated.** The time axis is plant time "
    "(00:00 = start of the run). Data path: plant OPC UA server, SepTwin, InfluxDB, Grafana."},
    datasource=None))
stats = [
    ("Estimated interface", "twin", "h_i", "lengthm", [{"color": "green", "value": None}, {"color": "orange", "value": 0.85}]),
    ("Predicted water in oil", "twin", "wio_pct", "percent", [{"color": "green", "value": None}, {"color": "orange", "value": 1}, {"color": "red", "value": 2}]),
    ("Time to 2% limit", "twin", "ttl_min", "m", [{"color": "red", "value": None}, {"color": "orange", "value": 15}, {"color": "green", "value": 35}]),
    ("Estimated inflow", "twin", "q_in_m3h", "none", [{"color": "green", "value": None}, {"color": "orange", "value": 125}]),
    ("Water dump FT-101W", "tags", "FT-101W", "none", [{"color": "green", "value": None}, {"color": "orange", "value": 76}]),
    ("Twin confidence low", "twin", "confidence_low", "none", [{"color": "green", "value": None}, {"color": "orange", "value": 1}]),
]
for i, (title, m, f, unit, th) in enumerate(stats):
    panels.append(panel("stat", title, 4 * i, 2, 4, 4, [last(m, f, title, "A")],
                        fieldConfig={"defaults": {"unit": unit, "decimals": 2 if unit in ("lengthm", "percent") else 0,
                                                  "thresholds": {"mode": "absolute", "steps": th},
                                                  "color": {"mode": "thresholds"},
                                                  "mappings": ([{"type": "value", "options": {"0": {"text": "No"}, "1": {"text": "Yes"}}}]
                                                               if f == "confidence_low" else [])},
                                     "overrides": []},
                        options={"reduceOptions": {"calcs": ["lastNotNull"]}, "colorMode": "background",
                                 "graphMode": "area", "textMode": "value"}))

lv = panel("timeseries", "Levels: measured total level, estimated interface with uncertainty band", 0, 6, 16, 10, [
    mean("tags", "LT-101", "LT-101 total level (measured)", "A"),
    mean("twin", "h_i", "Interface estimate (twin)", "B"),
    mean("twin", "h_i_hi", "Band high", "C"),
    mean("twin", "h_i_lo", "Band low", "D"),
    mean("twin", "h_i_limit", "Interface at 2% water in oil", "E"),
    mean("truth", "h_i", "Simulated true interface (not visible on a real plant)", "F"),
], fieldConfig={"defaults": ts_defaults("lengthm", 0, 2.4), "overrides": [
    ov("LT-101 total level (measured)", {"color": color("#73BF69")}),
    ov("Interface estimate (twin)", {"color": color("#5794F2"), "custom.lineWidth": 3}),
    ov("Band high", {"color": color("#5794F2"), "custom.lineWidth": 0, "custom.fillBelowTo": "Band low",
                     "custom.fillOpacity": 25, "custom.hideFrom": {"legend": True, "tooltip": False, "viz": False}}),
    ov("Band low", {"color": color("#5794F2"), "custom.lineWidth": 0,
                    "custom.hideFrom": {"legend": True, "tooltip": False, "viz": False}}),
    ov("Interface at 2% water in oil", {"color": color("#F2495C"), "custom.lineStyle": {"fill": "dash", "dash": [10, 10]}}),
    ov("Simulated true interface (not visible on a real plant)",
       {"color": color("#FF9830"), "custom.lineWidth": 2, "custom.lineStyle": {"fill": "dash", "dash": [6, 4]}}),
]}, options={"legend": {"displayMode": "list", "placement": "bottom"}, "tooltip": {"mode": "multi"}})
panels.append(lv)

panels.append(panel("table", "Advisory log (ISA-18.2 style, simulated)", 16, 6, 8, 10, [
    q('SELECT "id", "text" FROM "event" WHERE $timeFilter ORDER BY time DESC LIMIT 50', None, "A", "table")],
    fieldConfig={"defaults": {"custom": {"cellOptions": {"type": "auto"}, "inspect": True}}, "overrides": [
        ov("Time", {"custom.width": 150}), ov("id", {"custom.width": 80})]},
    options={"showHeader": True}))

panels.append(panel("state-timeline", "Advisories active (1 = annunciated)", 0, 16, 24, 7, [
    q('SELECT last("active") FROM "advisory" WHERE $timeFilter GROUP BY time($__interval), "id" fill(previous)',
      "$tag_id", "A")],
    fieldConfig={"defaults": {"color": {"mode": "thresholds"},
                              "thresholds": {"mode": "absolute", "steps": [{"color": "transparent", "value": None},
                                                                            {"color": "red", "value": 1}]},
                              "mappings": [{"type": "value", "options": {"0": {"text": "normal", "color": "transparent"},
                                                                           "1": {"text": "ACTIVE", "color": "red"}}}],
                              "custom": {"fillOpacity": 80, "lineWidth": 0}}, "overrides": []},
    options={"showValue": "never", "rowHeight": 0.8, "mergeValues": True, "legend": {"showLegend": False}}))

panels.append(panel("timeseries", "Predicted water in oil (carry-over), against the assumed 2% test limit", 0, 23, 12, 8, [
    mean("twin", "wio_pct", "Water in oil, twin (selected soft sensor)", "A"),
    mean("truth", "wio_pct", "Simulated true water in oil", "B")],
    fieldConfig={"defaults": ts_defaults("percent", 0, None, [{"color": "transparent", "value": None},
                                                             {"color": "red", "value": 2}]),
                 "overrides": [ov("Simulated true water in oil", {"color": color("#FF9830"), "custom.lineWidth": 2,
                                                                   "custom.lineStyle": {"fill": "dash", "dash": [6, 4]}})]}))

panels.append(panel("timeseries", "Outlet flows (FT-101O oil, FT-101W water dump) and estimated inflow, m3/h", 12, 23, 12, 8, [
    mean("tags", "FT-101O", "FT-101O oil", "A"), mean("tags", "FT-101W", "FT-101W water dump", "B"),
    mean("twin", "q_in_m3h", "Estimated inflow (twin)", "C")],
    fieldConfig={"defaults": ts_defaults("none", 0, None, [{"color": "transparent", "value": None},
                                                          {"color": "orange", "value": 80}]),
                 "overrides": []}))

panels.append(panel("timeseries", "Pressure PT-101 (kPa a) and gas FT-101G (Sm3/h)", 0, 31, 12, 8, [
    mean("tags", "PT-101", "PT-101", "A"), mean("tags", "FT-101G", "FT-101G", "B")],
    fieldConfig={"defaults": ts_defaults("none"), "overrides": [
        ov("FT-101G", {"custom.axisPlacement": "right"})]}))

panels.append(panel("timeseries", "Controller outputs (fraction open)", 12, 31, 12, 8, [
    mean("tags", "LIC-101.OP", "LIC-101.OP oil valve", "A"), mean("tags", "LIC-102.OP", "LIC-102.OP water dump", "B"),
    mean("tags", "PIC-101.OP", "PIC-101.OP gas valve", "C")],
    fieldConfig={"defaults": ts_defaults("percentunit", 0, 1), "overrides": []}))

dash = {
    "uid": "septwin-v101", "title": "SepTwin V-101 (simulated)", "tags": ["septwin", "simulated"],
    "timezone": "utc", "editable": False, "graphTooltip": 1, "schemaVersion": 39, "version": 1,
    "refresh": "5s", "time": {"from": "2026-12-03T00:00:00.000Z", "to": "2026-12-03T03:00:00.000Z"},
    "timepicker": {"refresh_intervals": ["5s", "10s", "30s", "1m"]},
    "annotations": {"list": [
        {"builtIn": 1, "datasource": {"type": "grafana", "uid": "-- Grafana --"}, "enable": True, "hide": True,
         "iconColor": "rgba(0, 211, 255, 1)", "name": "Annotations & Alerts", "type": "dashboard"},
        {"name": "Advisory raised", "datasource": DS, "enable": True, "iconColor": "red",
         "query": 'SELECT "text" FROM "event" WHERE "kind" = \'raised\' AND $timeFilter',
         "textColumn": "text", "tagsColumn": "id"}]},
    "panels": panels,
}
out = Path(__file__).resolve().parent / "dashboards" / "septwin.json"
out.write_text(json.dumps(dash, indent=1) + "\n")
print("wrote", out, len(panels), "panels")
