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

Measured on this machine after per-visitor sessions were added, the running
demo used about 150 MB of RAM at start-up (model loaded, no visitors), about
151 MB with five paused sessions, about 152 MB after those five had been
running at 60x for eight seconds, and about 155 MB after a what-if comparison
on one of them. Peak resident memory was 155 MB, well inside 512 MB. The
carry-over model is loaded once and shared, so extra visitors add very little
RAM. No database or disk is needed.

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

## Visitor sessions (built)

Each browser gets its own board: Start/Pause, scenario, speed, what-if and
acknowledgements are isolated. The session id is a `septwin_sid` cookie, and
can also be passed as the `X-SepTwin-Session` header or a `sid` query
parameter. At most 20 sessions can be live at once (`SEPTWIN_SESSION_CAP`).
A session that has had no traffic for 15 minutes is dropped
(`SEPTWIN_SESSION_IDLE_S`, default 900). If the cap is reached, the visitor
sees a short message asking them to try again in a few minutes.

The judged walk-through should still be the local laptop
(`scripts/run_demo.sh` at `http://127.0.0.1:8000`). That script turns on a
single-session fallback so a cookie-less curl, run after the page is open,
still steps the same board as the rehearsal script. The Render start command
does not set that fallback, so a public service keeps visitors isolated.

## Remaining notes before a public deploy (not blockers)

1. **Keep-alive pings.** Free web services sleep after 15 minutes with no
   *inbound* HTTP request and no *inbound* WebSocket message. The dashboard
   currently receives snapshots from the server. Those outbound heartbeats may
   not count as inbound traffic, so an open tab might still let the service
   sleep. A small client ping (or a timed HTTP fetch) would keep it awake
   during a showing.
2. **Optional `/health`.** `/api/scenarios` is a light GET and is enough for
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
  which has no cold start. Keep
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
   slot from the laptop. Share the public link for other people to try; each
   visitor gets their own session (up to 20 at once).
6. If the first deploy is tight on RAM or too slow at 60x, stop and discuss a
   paid 0.5 CPU / 512 MB plan (currently $7/month) before changing anything.
