"""
Training data for the models, and how each kind maps onto an estimate's inputs.

Two kinds of data are supported:

``effort`` (default): the bundled China dataset, 499 real completed projects from the
    PROMISE repository (see ``costra/data/datasets/README.md``). The models learn
    *effort* in person-months from size, duration, project type and resource level.
    Costra then prices that effort with the estimate's rate and its adjustment factors.

``cost``: your own ``instance/training_data.csv`` with one row per completed project
    and the columns in ``COST_COLUMNS``; ``actual_cost`` is the final cost in rupees.
    When this file exists it is used instead, and the models learn cost directly.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

HOURS_PER_PM = 152  # COCOMO convention
CHINA_CSV = Path(__file__).resolve().parent.parent / "data" / "datasets" / "china.csv"

COST_NUMERIC = ["function_points", "team_size", "duration_months", "complexity", "dev_experience",
                "volatility", "integrations", "blended_rate"]
COST_CATEGORICAL = ["domain", "methodology", "stack", "delivery"]
COST_COLUMNS = COST_NUMERIC + COST_CATEGORICAL + ["actual_cost"]


@dataclass
class Spec:
    kind: str                       # "effort" or "cost"
    numeric: list[str]
    categorical: list[str]
    labels: dict[str, str]
    unit: str                       # "pm" (person-months) or "inr"
    stratify: str
    from_inputs: Callable           # EstimateInputs -> feature dict
    engineered: bool = False        # add planned labour spend (cost data only)
    loc_per_fp: dict = field(default_factory=dict)


def _effort_features(i) -> dict:
    # New development, effort of the development team only (Costra adds PM overhead itself).
    return {"afp": i.function_points, "duration": i.duration_months, "dev_type": "NewDev", "resource": "1"}


EFFORT_SPEC = Spec(
    kind="effort", numeric=["afp", "duration"], categorical=["dev_type", "resource"],
    labels={"afp": "Function points", "duration": "Project duration", "dev_type": "New build vs enhancement",
            "resource": "Resource level recorded"},
    unit="pm", stratify="dev_type", from_inputs=_effort_features,
)

COST_SPEC = Spec(
    kind="cost", numeric=COST_NUMERIC, categorical=COST_CATEGORICAL,
    labels={"function_points": "Function points / KLOC", "team_size": "Team size", "duration_months": "Planned duration",
            "complexity": "Complexity", "dev_experience": "Developer experience",
            "volatility": "Requirements volatility", "integrations": "Integrations",
            "blended_rate": "Cost per person-month", "domain": "Domain", "methodology": "Methodology",
            "stack": "Tech stack", "delivery": "Delivery level"},
    unit="inr", stratify="domain", engineered=True,
    from_inputs=lambda i: {k: getattr(i, k) for k in COST_NUMERIC + COST_CATEGORICAL},
)


def _china() -> list[dict]:
    rows = []
    with CHINA_CSV.open(newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            rows.append({"afp": float(r["AFP"]), "duration": float(r["Duration"]), "dev_type": r["DevType"],
                         "resource": r["Resource"], "target": float(r["Effort"]) / HOURS_PER_PM})
    return rows


def _cost_csv(path: Path) -> list[dict]:
    rows = []
    with path.open(newline="", encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            row = {k: float(r[k]) for k in COST_NUMERIC}
            row.update({k: r[k].strip() for k in COST_CATEGORICAL})
            row["target"] = float(r["actual_cost"])
            rows.append(row)
    if len(rows) < 50:
        raise ValueError(f"{path.name} has {len(rows)} rows; at least 50 are needed to train and test.")
    return rows


def load(instance_path: str | None) -> tuple[list[dict], str, Spec]:
    """Records (each with a ``target``), where they came from, and how to read them."""
    if instance_path:
        path = Path(instance_path) / "training_data.csv"
        if path.exists():
            return _cost_csv(path), f"{path.name} (your data)", COST_SPEC
    return _china(), "China dataset, PROMISE repository", EFFORT_SPEC
