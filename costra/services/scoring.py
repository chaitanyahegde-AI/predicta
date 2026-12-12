"""
Which model prices a new estimate.

- Re-estimating a portfolio project keeps that project's calibration, so the new
  figure sits on the same footing as its live forecast.
- Otherwise the trained production model (see ``costra.ml.models``) sets the cost.
  The parametric model keeps supplying the shape: phase and role split, cost
  drivers, schedule check and savings ideas, all scaled to the trained model's figure.
- Inputs outside what the models were trained on fall back to the parametric model,
  with the reason shown, because trained models extrapolate poorly.
"""

from __future__ import annotations

from costra.ml import models as ml
from costra.services import store
from costra.services.estimator import EstimateInputs, _core

TRAINING_MAX_COMPRESSION = 1.6  # tighter plans were not in the training data


def score(i: EstimateInputs, source: str | None = None) -> tuple[float, dict]:
    """(scale for ``estimator.predict``, description of the model used)."""
    subject = store.get_subject(source) if source else None
    if subject and subject["kind"] == "project":
        return store.source_scale(source), {"kind": "calibrated", "project": subject["name"]}

    core = _core(i)
    reason = ml.out_of_range(i)
    if reason is None and core["compression"] > TRAINING_MAX_COMPRESSION:
        reason = "the plan is far tighter than any project in the training data"
    if reason:
        return 1.0, {"kind": "parametric", "reason": reason}

    meta = ml.meta()
    return ml.predict_cost(i) / core["total"], {"kind": "ml", "name": meta["name"], "r2": round(meta["r2"], 3)}
