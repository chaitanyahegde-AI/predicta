"""
Training records for the cost models.

Real data first: if ``instance/training_data.csv`` exists it is used as-is. It needs
one row per completed project with the columns in ``COLUMNS`` (``actual_cost`` is
the final cost in rupees). Use a documented dataset (your organisation's history,
or a properly licensed public set such as ISBSG) for any results you report.

Otherwise a synthetic set is generated so the app works out of the box. Each
synthetic project gets plausible inputs, its cost comes from a COCOMO-style
process, and then it gets effects that process does not model (team-chemistry
noise, interaction between volatility and complexity, rate overruns). The
models therefore learn a real relationship with real noise, but the accuracy
figures describe synthetic data only and must not be reported as real-world
accuracy.
"""

from __future__ import annotations

import csv
import math
import random
from dataclasses import replace
from pathlib import Path

from costra.data import mock_data as mock
from costra.services.estimator import EstimateInputs, _core

NUMERIC = ["function_points", "team_size", "duration_months", "complexity", "dev_experience",
           "volatility", "integrations", "blended_rate"]
CATEGORICAL = ["domain", "methodology", "stack", "delivery"]
COLUMNS = NUMERIC + CATEGORICAL + ["actual_cost"]

SYNTHETIC_SIZE = 600
SEED = 20261130


def _synthetic(n: int = SYNTHETIC_SIZE, seed: int = SEED) -> list[dict]:
    rng = random.Random(seed)
    stacks = [s["key"] for s in mock.TECH_STACKS]
    deliveries = [d["key"] for d in mock.DELIVERY_LEVELS]
    vol = [v["share"] for v in mock.VOLATILITY_LEVELS]
    rows = []
    while len(rows) < n:
        fp = int(min(max(math.exp(rng.gauss(math.log(420), 0.85)), 40), 4000))
        base = EstimateInputs(
            name="synthetic", domain=rng.choice(mock.DOMAINS),
            methodology=rng.choices(mock.METHODOLOGIES, weights=[5, 3, 2])[0],
            stack=rng.choice(stacks), start="2024-01", function_points=fp,
            integrations=min(15, int(rng.expovariate(1 / 3.5))), volatility=rng.choices(vol, weights=[2, 5, 3, 1])[0],
            team_size=5, duration_months=6, dev_experience=round(rng.uniform(0.5, 12), 1),
            complexity=rng.choices([1, 2, 3, 4, 5], weights=[1, 3, 5, 3, 1])[0],
            blended_rate=int(min(max(math.exp(rng.gauss(math.log(1.3e5), 0.45)), 50_000), 3_00_000)),
            delivery=rng.choices(deliveries, weights=[2, 3, 5, 1])[0],
        )
        # Plan a team and timeline the way a PM might: roughly matched to the work, imperfectly.
        work = _core(base)["effort"]
        duration = int(min(max(round(math.sqrt(work) * rng.uniform(0.9, 1.6)), 2), 36))
        team = int(min(max(round(work / duration * rng.uniform(0.75, 1.35)), 2), 60))
        i = replace(base, team_size=team, duration_months=duration)

        c = _core(i)
        if c["compression"] > 1.6:  # nobody signs off a plan this short; resample
            continue
        # Effects the parametric model does not know about.
        interaction = 1 + 0.06 * (i.complexity - 3) * (i.volatility - 0.2) * 10
        chemistry = math.exp(rng.gauss(0, 0.10))
        rate_drift = 1 + max(0.0, rng.gauss(0.02, 0.04))
        actual = c["total"] * interaction * chemistry * rate_drift
        row = {k: getattr(i, k) for k in NUMERIC + CATEGORICAL}
        row["actual_cost"] = round(actual)
        rows.append(row)
    return rows


def _from_csv(path: Path) -> list[dict]:
    rows = []
    with path.open(newline="", encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            row = {k: float(r[k]) for k in NUMERIC + ["actual_cost"]}
            row.update({k: r[k].strip() for k in CATEGORICAL})
            rows.append(row)
    if len(rows) < 50:
        raise ValueError(f"{path.name} has {len(rows)} rows; at least 50 are needed to train and test.")
    return rows


def load(instance_path: str | None) -> tuple[list[dict], str]:
    """Records and a short description of where they came from."""
    if instance_path:
        path = Path(instance_path) / "training_data.csv"
        if path.exists():
            return _from_csv(path), f"{path.name} (your data)"
    return _synthetic(), "synthetic demonstration data"
