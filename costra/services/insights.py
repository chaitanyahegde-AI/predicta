"""
Model comparison for the Model insights screen.

Mock: a deterministic held-out test set is generated from ``mock_data.TEST_SET``
and each candidate model's predictions are simulated from its noise profile.
Metrics are then *computed* from those points, so the table and the scatter
plot always agree. Swap ``get_insights()`` for your evaluation pipeline output.
"""

from __future__ import annotations

import math
import random

from costra.data import mock_data as mock


def _test_actuals() -> list[float]:
    rng = random.Random(mock.TEST_SET["seed"])
    out = []
    for _ in range(mock.TEST_SET["size"]):
        v = math.exp(rng.gauss(math.log(1.6e7), 0.62))
        out.append(min(max(v, 3.0e6), 9.0e7))
    return out


def get_insights() -> dict:
    actuals = _test_actuals()
    mean_log = sum(math.log(a) for a in actuals) / len(actuals)
    mean_actual = sum(actuals) / len(actuals)
    ss_tot = sum((a - mean_actual) ** 2 for a in actuals)

    models = []
    for idx, m in enumerate(mock.MODEL_CANDIDATES):
        rng = random.Random(mock.TEST_SET["seed"] + 101 * (idx + 1))
        preds = []
        for a in actuals:
            log_pred = math.log(a) * (1 - m["shrink"]) + m["shrink"] * mean_log + rng.gauss(m["bias"], m["noise"])
            preds.append(math.exp(log_pred))
        errs = [p - a for p, a in zip(preds, actuals)]
        mae = sum(abs(e) for e in errs) / len(errs)
        rmse = math.sqrt(sum(e * e for e in errs) / len(errs))
        r2 = 1 - sum(e * e for e in errs) / ss_tot
        mape = sum(abs(e) / a for e, a in zip(errs, actuals)) / len(errs) * 100
        within10 = sum(1 for e, a in zip(errs, actuals) if abs(e) / a <= 0.10) / len(errs) * 100
        models.append({
            "key": m["key"], "name": m["name"], "notes": m["notes"], "production": m.get("production", False),
            "train_seconds": m["train_seconds"], "mae": mae, "rmse": rmse, "r2": r2, "mape": mape,
            "within10": within10,
            "points": [[round(a), round(p)] for a, p in zip(actuals, preds)],
        })

    best = {
        "mae": min(models, key=lambda x: x["mae"])["key"],
        "rmse": min(models, key=lambda x: x["rmse"])["key"],
        "r2": max(models, key=lambda x: x["r2"])["key"],
        "mape": min(models, key=lambda x: x["mape"])["key"],
    }
    production = next(m for m in models if m["production"])
    return {
        "models": models,
        "best": best,
        "production": production,
        "test_set": mock.TEST_SET,
        "importance": [{"feature": f, "share": s} for f, s in mock.FEATURE_IMPORTANCE],
        "model_meta": {"version": mock.MODEL["version"], "trained_on": mock.MODEL["trained_on"],
                       "trained_date": mock.MODEL["trained_date"]},
    }
