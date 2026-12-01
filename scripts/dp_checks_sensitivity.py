"""DPT-101 slow drift (+30 Pa/h, 24 h) with operator interface checks (LG-101), SIMULATED.

Sensitivity to the routine check interval (none, 24 h, 12 h, 8 h), with and without the
operator answering ADV-110 requests within 15 min. Writes results/dp_checks_sensitivity.md.
Usage: .venv/bin/python scripts/dp_checks_sensitivity.py [n_seeds]
"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from septwin import scenarios as sc  # noqa: E402
from septwin.runner import run, interface_errors  # noqa: E402
from septwin.twin import ml  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CASES = [(None, False), (24.0, False), (12.0, False), (8.0, False),
         (None, True), (24.0, True), (12.0, True), (8.0, True)]


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    model = ml.load()
    lines = ["# DPT-101 drift with operator interface checks (SIMULATED)", "",
             f"Scenario: DPT-101 zero drifts +30 Pa/h for 24 h (assumed). Reading error 5 cm (1 sigma, assumed: no "
             f"published sight-glass reading accuracy was found). Seeds: {n}.", "",
             "| Routine check every | Operator answers ADV-110 | Interface RMS (m) | Worst error (m) | ADV-101 | "
             "ADV-102 | ADV-108 | ADV-110 requests | Readings | Verdict DPT-101 wrong |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for h, rq in CASES:
        rms, mx, c = [], [], {k: 0 for k in ("ADV-101", "ADV-102", "ADV-108", "ADV-110")}
        nread = nwrong = 0
        for seed in range(n):
            scen = sc.dp_drift_slow(h, rq)
            verdicts = []
            from septwin.twin import engine
            orig = engine.SepTwin._sight_glass_check

            def wrap(self, z, t, v, ok, orig=orig):
                orig(self, z, t, v, ok)
                verdicts.append(self._sg["verdict"])
            engine.SepTwin._sight_glass_check = wrap
            try:
                log = run(scen, seed=seed, ml=model, log_every=10)
            finally:
                engine.SepTwin._sight_glass_check = orig
            r, m = interface_errors(log)
            rms.append(r); mx.append(m)
            for e in log.events:
                if e.get("event") == "raise" and e.get("id") in c:
                    c[e["id"]] += 1
            nread += len(verdicts); nwrong += sum(1 for x in verdicts if x == "DPT-101 wrong")
        lines.append(f"| {'none' if h is None else f'{h:g} h'} | {'yes' if rq else 'no'} | {np.mean(rms):.3f} | "
                     f"{max(mx):.3f} | {c['ADV-101']} | {c['ADV-102']} | {c['ADV-108']} | {c['ADV-110']} | "
                     f"{nread} | {nwrong} |")
        print(lines[-1], flush=True)
    lines += ["", "ADV-101 / ADV-102 here are false: the real interface stays at its setpoint (the dump loop holds "
              "it); only the DP cell drifts. ADV-108 here would be a false emulsion advisory.", ""]
    (ROOT / "results" / "dp_checks_sensitivity.md").write_text("\n".join(lines))


if __name__ == "__main__":
    main()
