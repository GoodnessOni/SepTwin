"""Train the carry-over and carry-under regressors on simulated runs and save them.

Usage: .venv/bin/python scripts/train_ml.py
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from septwin.training import train_and_validate  # noqa: E402
from septwin.twin import ml  # noqa: E402

if __name__ == "__main__":
    t0 = time.time()
    model = train_and_validate()
    ml.save(model)
    print(json.dumps(model.meta["validation"], indent=2))
    print("selected:", model.meta["selected"], f"({time.time() - t0:.0f} s)")
