# SepTwin hosting plan (not deployed)

This is a plan only. No Render service has been created. Do not apply the
Blueprint or click Deploy until Goodness approves a public demo.

## Recommendation

The dashboard can run as a public Render web service. It is a FastAPI app that
serves one HTML page and a WebSocket of live state, so a static site will not
work. The prepared Blueprint is `render.yaml` at the repository root.

The service would be free on Render's Free compute plan (0.1 CPU, 512 MB RAM,
plan id `free`). A Hobby workspace has no monthly fee. The GitHub Student Pack
is not required. Render is not currently listed as a Pack partner with credits,
and the public free tier already covers this demo.

Measured on this machine, the running demo used about 152 MB of RAM at idle and
about 156 MB after a 10-second what-if comparison and a short 60x run. That
leaves comfortable headroom in 512 MB. No database or disk is needed. The
trained model in `models/` is loaded at start-up (about 2.1 MB).

## Exact service settings

Use these if applying the Blueprint, or if creating the service by hand in the
Render Dashboard from the private `GoodnessOni/SepTwin` repository.

| Setting | Value |
| --- | --- |
| Type | Web Service |
| Runtime | Python |
| Region | Frankfurt (closer to Lagos than Oregon) |
| Branch | `main` |
| Plan | Free (`free`) |
| Build command | `pip install -r requirements.txt` |
| Start command | `uvicorn septwin.demo.app:app --host 0.0.0.0 --port $PORT` |
| Health check path | `/api/scenarios` |
| `PYTHON_VERSION` | `3.13.5` (fully qualified, matches the local venv) |
| `OMP_NUM_THREADS` | `1` |
| `PYTHONUNBUFFERED` | `1` |

The local demo script still binds to `127.0.0.1:8000`. The start command above
is what makes the process reachable on Render. No application code change is
required for port binding.

After a first deploy, the public URL will look like
`https://septwin.onrender.com` (the exact subdomain is assigned by Render).

Blueprint deeplink, only after approval and after `render.yaml` is on `main`:

`https://dashboard.render.com/blueprint/new?repo=https://github.com/GoodnessOni/SepTwin`

## Code changes to consider before a public deploy (not done yet)

1. **Shared session.** The app keeps one global `DemoSession`. Every visitor
   shares the same plant time, scenario, Start/Pause button and acknowledgements.
   If two people open the link, one person resetting the run will change the
   board for everyone else. For a judged live slot this is a real risk. A
   per-visitor (or per-tab) session should be added before the link is handed
   out widely. Until that change, treat the public URL as a single kiosk, or
   present from the laptop at `http://127.0.0.1:8000`.
2. **Keep-alive pings.** Free web services sleep after 15 minutes with no
   *inbound* HTTP request and no *inbound* WebSocket message. The dashboard
   currently receives snapshots from the server. Those outbound heartbeats may
   not count as inbound traffic, so an open tab might still let the service
   sleep. A small client ping (or a timed HTTP fetch) would keep it awake
   during a showing.
3. **Optional `/health`.** `/api/scenarios` is a light GET and is enough for
   Render's health check. A dedicated `/health` path is optional.

The screens are laid out for 1920x1080. Visitors on a phone or a smaller laptop
will need to zoom or scroll. That is acceptable for a first public look, but
worth saying when you share the link.

## Cold start and a live showing

A Free web service spins down after 15 minutes of inactivity. The next request
wakes it in about one minute. Render shows a loading page while it starts.
Official docs say "about one minute", not a fixed 50 seconds, so plan for a
full minute.

Implications:

- If you open a cold link in front of an audience, expect a wait of about a
  minute, and a reset of in-memory state (the run starts again from the default
  scenario).
- Before any public showing, open the URL yourself and wait until the
  dashboard loads. Then leave a tab open, or refresh it, so the service stays
  warm.
- The judged walk-through should still be the local laptop (`scripts/run_demo.sh`),
  which has no cold start and no shared-state surprises. Keep
  `demo/septwin-fallback.mp4` ready if the laptop or the hosted link fails.
- 750 free instance hours are granted per workspace per calendar month.
  Sleeping time does not count. One always-on service is 744 hours in a
  31-day month, so a keep-alive ping that never lets it sleep would use almost
  the whole monthly allowance. For a short showing, warming it by hand is
  enough and stays well inside the limit.

Render may also restart a Free service at any time. There is no persistent
disk on the free plan, which is fine here because the demo holds state only in
memory.

## Cost and billing risks

- Compute: $0 on the Free plan.
- Workspace: $0 on Hobby.
- Bandwidth and build minutes count against the workspace monthly included
  amounts. A quiet demo is unlikely to exhaust them. If a payment method is on
  the account and outbound bandwidth is exceeded, Render may bill a
  supplementary amount. If there is no payment method, Free services can be
  suspended for the rest of the month instead.
- Do not attach a paid plan, a database, or a disk unless you have approved
  that spend.

## Deploy steps (awaiting approval)

Do none of these until Goodness says to deploy.

1. Confirm `render.yaml` is on `main` in `https://github.com/GoodnessOni/SepTwin`.
2. In the Render Dashboard, connect the GitHub account that can read that
   private repository (GoodnessOni).
3. Either open
   `https://dashboard.render.com/blueprint/new?repo=https://github.com/GoodnessOni/SepTwin`
   and apply the Blueprint, or create a Web Service by hand with the settings
   in the table above.
4. Wait for the first build and deploy to go live. Open the `onrender.com` URL
   and check Overview, Separator, Trends, Why it flagged, What-if and
   Diagnostics. Run a what-if once to confirm memory stays healthy.
5. For a showing, warm the URL about two minutes early. Present the judged
   slot from the laptop. Share the public link for other people to try, and
   say that they all share one session until per-visitor sessions are built.
6. If the first deploy is tight on RAM or too slow at 60x, stop and discuss a
   paid 0.5 CPU / 512 MB plan (currently $7/month) before changing anything.
