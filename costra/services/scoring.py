"""
Which model prices a new estimate.

- Re-estimating a portfolio project keeps that project's calibration, so the new
  figure sits on the same footing as its live forecast.
- Otherwise the trained production model (see ``costra.ml.models``) sets the figure.
  Trained on effort data (the default, real China dataset), it predicts the
  development effort of a nominal project; Costra's adjustment factors (complexity,
  volatility, experience, delivery level, stack, domain, team coordination) are
  applied to it, and the estimate's rate turns it into rupees. Trained on your own
  cost data, it predicts the cost directly.
- The parametric model keeps supplying the shape: phase and role split, cost
  drivers, schedule check and savings ideas, all scaled to the trained model's figure.
- Inputs outside what the models were trained on fall back to the parametric model,
  with the reason shown, because trained models extrapolate poorly.
"""

from __future__ import annotations

from costra.ml import models as ml
from costra.services import store
import math

from costra.services.estimator import EstimateInputs, _core, scale_for_total

def score(i: EstimateInputs, source: str | None = None) -> tuple[float, dict]:
    """(scale for ``estimator.predict``, description of the model used)."""
    subject = store.get_subject(source) if source else None
    if subject and subject["kind"] == "project":
        return store.source_scale(source), {"kind": "calibrated", "project": subject["name"]}

    core = _core(i)
    reason = ml.out_of_range(i)
    if reason:
        return 1.0, {"kind": "parametric", "reason": reason}

    meta = ml.meta()
    info = {"kind": "ml", "name": meta["name"], "r2": round(meta["r2"], 3), "target": meta["kind"]}
    if meta["kind"] == "effort":
        nominal_pm = ml.predict(i)
        adjusted_pm = nominal_pm * math.prod(core["mult"].values()) * core["coordination"]
        info["nominal_pm"] = round(nominal_pm, 1)
        return adjusted_pm / core["effort"], info
    return scale_for_total(core, ml.predict(i)), info
