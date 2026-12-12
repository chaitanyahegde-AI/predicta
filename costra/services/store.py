"""
Saved estimates and the lookup of anything that can be predicted ("subjects").

Estimates live in SQLite (``instance/costra.db``), created on first run. An older
``instance/estimates.json`` is imported once. Swap for your own database later.
"""

from __future__ import annotations

import json
import sqlite3
import threading
from datetime import date
from pathlib import Path

from costra.data import mock_data as mock
from costra.services.estimator import EstimateInputs, inputs_from_project

_lock = threading.Lock()
_db: Path | None = None


def _connect() -> sqlite3.Connection:
    con = sqlite3.connect(_db)
    con.row_factory = sqlite3.Row
    return con


def init(instance_path: str) -> None:
    global _db
    Path(instance_path).mkdir(parents=True, exist_ok=True)
    _db = Path(instance_path) / "costra.db"
    with _lock, _connect() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS estimates (
            seq INTEGER PRIMARY KEY AUTOINCREMENT,
            id TEXT UNIQUE NOT NULL,
            created TEXT NOT NULL,
            inputs TEXT NOT NULL,      -- EstimateInputs as JSON
            p50 INTEGER NOT NULL,
            scale REAL NOT NULL DEFAULT 1.0,
            source TEXT,               -- project or estimate it was re-estimated from
            model TEXT                 -- which model produced it, as JSON
        )""")
        legacy = Path(instance_path) / "estimates.json"
        if legacy.exists() and con.execute("SELECT COUNT(*) FROM estimates").fetchone()[0] == 0:
            try:
                for r in json.loads(legacy.read_text(encoding="utf-8")):
                    con.execute("INSERT OR IGNORE INTO estimates(id, created, inputs, p50, scale, source) VALUES (?,?,?,?,?,?)",
                                (r["id"], r["created"], json.dumps(r["inputs"]), r["p50"], r.get("scale", 1.0), r.get("source")))
                legacy.rename(legacy.with_suffix(".json.imported"))
            except (OSError, ValueError, KeyError):
                pass


def _row(r: sqlite3.Row) -> dict:
    return {"id": r["id"], "created": r["created"], "inputs": json.loads(r["inputs"]), "p50": r["p50"],
            "scale": r["scale"], "source": r["source"], "model": json.loads(r["model"]) if r["model"] else None}


def list_estimates() -> list[dict]:
    if _db is None:
        return []
    with _connect() as con:
        return [_row(r) for r in con.execute("SELECT * FROM estimates ORDER BY seq")]


def save_estimate(inputs: EstimateInputs, p50: int, scale: float = 1.0, source: str | None = None,
                  model: dict | None = None) -> str:
    with _lock, _connect() as con:
        next_no = 1001 + con.execute("SELECT COUNT(*) FROM estimates").fetchone()[0]
        est_id = f"EST-{next_no}"
        con.execute("INSERT INTO estimates(id, created, inputs, p50, scale, source, model) VALUES (?,?,?,?,?,?,?)",
                    (est_id, date.today().isoformat(), json.dumps(inputs.to_dict()), int(p50), round(scale, 6),
                     source, json.dumps(model) if model else None))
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
                "scale": row.get("scale", 1.0), "source": row.get("source"), "model": row.get("model"),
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
