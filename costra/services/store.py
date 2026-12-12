"""
Saved estimates and the lookup of anything that can be predicted ("subjects").

Estimates are kept in a small JSON file (``instance/estimates.json``) so they
survive a restart. Replace with your database or the model API's storage.
"""

from __future__ import annotations

import json
import threading
from datetime import date
from pathlib import Path

from costra.data import mock_data as mock
from costra.services.estimator import EstimateInputs, inputs_from_project

_lock = threading.Lock()
_path: Path | None = None


def init(instance_path: str) -> None:
    global _path
    Path(instance_path).mkdir(parents=True, exist_ok=True)
    _path = Path(instance_path) / "estimates.json"


def _load() -> list[dict]:
    if _path is None or not _path.exists():
        return []
    try:
        return json.loads(_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []


def _save(rows: list[dict]) -> None:
    if _path is None:
        return
    _path.write_text(json.dumps(rows, indent=2), encoding="utf-8")


def list_estimates() -> list[dict]:
    with _lock:
        return _load()


def save_estimate(inputs: EstimateInputs, p50: int, scale: float = 1.0, source: str | None = None) -> str:
    with _lock:
        rows = _load()
        next_no = 1001 + len(rows)
        est_id = f"EST-{next_no}"
        rows.append({"id": est_id, "created": date.today().isoformat(), "inputs": inputs.to_dict(), "p50": p50,
                     "scale": round(scale, 6), "source": source})
        _save(rows)
        return est_id


def get_subject(subject_id: str) -> dict | None:
    """A portfolio project or a saved estimate, with the model inputs for it."""
    for p in mock.PROJECTS:
        if p["id"] == subject_id:
            return {
                "kind": "project", "id": p["id"], "name": p["name"], "owner": p["owner"],
                "phase": p["phase"], "tech_stack_text": p["tech_stack"],
                "inputs": inputs_from_project(p),
                "calibration": {"p50": p["predicted"], "p10": p["p10"], "p90": p["p90"],
                                "overrun_prob": p["overrun_prob"]},
            }
    for row in list_estimates():
        if row["id"] == subject_id:
            return {
                "kind": "estimate", "id": row["id"], "name": row["inputs"]["name"], "owner": None,
                "phase": "Estimate", "created": row["created"], "tech_stack_text": None,
                "inputs": EstimateInputs(**row["inputs"]), "calibration": None,
                "scale": row.get("scale", 1.0), "source": row.get("source"),
            }
    return None


def source_scale(subject_id: str | None) -> float:
    """
    Calibration factor to carry over when a project is re-estimated, so the new
    estimate sits on the same footing as the project's own prediction.
    """
    if not subject_id:
        return 1.0
    from costra.services.estimator import predict  # local: avoids a cycle at import time
    subject = get_subject(subject_id)
    if subject is None:
        return 1.0
    if subject["kind"] == "estimate":
        return subject.get("scale", 1.0)
    return predict(subject["inputs"], calibration=subject["calibration"])["scale"]


def subject_choices() -> list[dict]:
    """Everything the result and optimizer screens can open, newest estimates first."""
    est = [{"id": r["id"], "name": r["inputs"]["name"], "kind": "estimate"} for r in reversed(list_estimates())]
    proj = [{"id": p["id"], "name": p["name"], "kind": "project"} for p in mock.PROJECTS]
    return est + proj
