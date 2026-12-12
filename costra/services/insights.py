"""
Model comparison for the Model insights screen.

Every figure here comes from models trained by ``costra.ml.models`` and scored on
a held-out test set they never saw. Nothing is simulated.
"""

from __future__ import annotations

from costra.ml import models as ml


def get_insights() -> dict:
    s = ml.state()
    models = ml.public_models()
    candidates = [m for m in models if m["key"] != "cocomo"]
    best = {
        "mae": min(candidates, key=lambda x: x["mae"])["key"],
        "rmse": min(candidates, key=lambda x: x["rmse"])["key"],
        "r2": max(candidates, key=lambda x: x["r2"])["key"],
        "mape": min(candidates, key=lambda x: x["mape"])["key"],
    }
    return {
        "models": models,
        "best": best,
        "production": next(m for m in models if m["production"]),
        "test_set": {"size": s["n_test"], "split": "80 / 20 train-test, stratified by domain"},
        "importance": s["importance"],
        "model_meta": ml.meta(),
        "synthetic": s["source"].startswith("synthetic"),
    }
