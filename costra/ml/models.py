"""
Train, evaluate and serve the cost models.

Candidates: linear regression, random forest and XGBoost (scikit-learn's gradient
boosting stands in when the xgboost package is missing). All predict log(cost),
which keeps big and small projects on an equal footing. An 80/20 split, stratified
by domain, gives the held-out figures on the Model insights screen; the test set
is used once. COCOMO II (published nominal formula) is scored on the same test
set as a reference. The candidate with the best R² serves predictions.

Training runs once per process, on first use, and takes a few seconds.
"""

from __future__ import annotations

import math
import threading
import time
from datetime import date

import numpy as np
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

from costra.data import mock_data as mock
from costra.ml import dataset
from costra.ml.dataset import CATEGORICAL, NUMERIC

try:  # optional: pip install xgboost
    from xgboost import XGBRegressor
except Exception:  # pragma: no cover - depends on the environment
    XGBRegressor = None

VERSION = "3.0"
FEATURE_LABELS = {
    "function_points": "Function points / KLOC", "team_size": "Team size", "duration_months": "Planned duration",
    "complexity": "Complexity", "dev_experience": "Developer experience", "volatility": "Requirements volatility",
    "integrations": "Integrations", "blended_rate": "Cost per person-month", "domain": "Domain",
    "methodology": "Methodology", "stack": "Tech stack", "delivery": "Delivery level",
}
LOC_PER_FP = {s["key"]: s["loc_per_fp"] for s in mock.TECH_STACKS}

_lock = threading.Lock()
_state: dict | None = None
_instance_path: str | None = None


def init(instance_path: str) -> None:
    global _instance_path
    _instance_path = instance_path


def _matrix(rows: list[dict]) -> np.ndarray:
    return np.array([[r[k] for k in NUMERIC + CATEGORICAL] for r in rows], dtype=object)


def _planned_labour(a: np.ndarray) -> np.ndarray:
    a = a.astype(float)
    return np.log(a[:, 0] * a[:, 1] * a[:, 2]).reshape(-1, 1)


def _pre(scale: bool) -> ColumnTransformer:
    n, c = len(NUMERIC), len(CATEGORICAL)
    # Linear model: log of each numeric input, so it fits cost = a·size^b·... (log-log).
    num = Pipeline([("log", FunctionTransformer(lambda a: np.log1p(a.astype(float)), feature_names_out="one-to-one")),
                    ("scale", StandardScaler())]) if scale else "passthrough"
    team, months, rate = (NUMERIC.index(k) for k in ("team_size", "duration_months", "blended_rate"))
    return ColumnTransformer([
        ("num", num, list(range(n))),
        # Engineered: planned labour spend (team x months x rate), the budget the plan implies.
        ("planned", FunctionTransformer(_planned_labour, feature_names_out=lambda *_: ["planned_labour"]),
         [team, months, rate]),
        ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), list(range(n, n + c))),
    ])


def _wrap(estimator, scale: bool = False) -> TransformedTargetRegressor:
    pipe = Pipeline([("pre", _pre(scale)), ("model", estimator)])
    return TransformedTargetRegressor(regressor=pipe, func=np.log, inverse_func=np.exp)


def _candidates() -> list[dict]:
    if XGBRegressor is not None:
        boost = {"key": "xgboost", "name": "XGBoost",
                 "est": XGBRegressor(n_estimators=600, learning_rate=0.04, max_depth=4, subsample=0.9,
                                     colsample_bytree=0.9, min_child_weight=2, random_state=42, n_jobs=1),
                 "notes": "Gradient-boosted trees, 600 rounds, depth 4."}
    else:
        boost = {"key": "xgboost", "name": "Gradient boosting",
                 "est": GradientBoostingRegressor(n_estimators=500, learning_rate=0.05, max_depth=3,
                                                  subsample=0.9, random_state=42),
                 "notes": "scikit-learn gradient boosting (install xgboost to use XGBoost)."}
    return [
        {"key": "linear", "name": "Linear regression", "est": LinearRegression(), "scale": True,
         "notes": "Log-log linear fit. Interpretable, misses interactions."},
        {"key": "forest", "name": "Random forest",
         "est": RandomForestRegressor(n_estimators=300, min_samples_leaf=2, random_state=42, n_jobs=1),
         "notes": "300 trees. Handles interactions; less precise at the extremes."},
        boost,
    ]


def _metrics(actual: np.ndarray, pred: np.ndarray) -> dict:
    err = pred - actual
    ss_tot = float(((actual - actual.mean()) ** 2).sum())
    return {
        "mae": float(np.abs(err).mean()),
        "rmse": float(math.sqrt((err ** 2).mean())),
        "r2": 1 - float((err ** 2).sum()) / ss_tot,
        "mape": float((np.abs(err) / actual).mean() * 100),
        "within10": float((np.abs(err) / actual <= 0.10).mean() * 100),
        "points": [[round(float(a)), round(float(p))] for a, p in zip(actual, pred)],
    }


def _cocomo(rows: list[dict]) -> np.ndarray:
    """COCOMO II post-architecture, nominal drivers: PM = 2.94 x KSLOC^1.0997."""
    out = []
    for r in rows:
        ksloc = r["function_points"] * LOC_PER_FP.get(r["stack"], 50) / 1000
        out.append(2.94 * ksloc ** 1.0997 * r["blended_rate"])
    return np.array(out)


def _train() -> dict:
    rows, source = dataset.load(_instance_path)
    X, y = _matrix(rows), np.array([r["actual_cost"] for r in rows], dtype=float)
    strat = [r["domain"] for r in rows]
    idx_train, idx_test = train_test_split(np.arange(len(rows)), test_size=0.2, random_state=42, stratify=strat)
    Xtr, Xte, ytr, yte = X[idx_train], X[idx_test], y[idx_train], y[idx_test]

    models = []
    for c in _candidates():
        reg = _wrap(c["est"], c.get("scale", False))
        t0 = time.perf_counter()
        reg.fit(Xtr, ytr)
        secs = time.perf_counter() - t0
        m = {"key": c["key"], "name": c["name"], "notes": c["notes"], "train_seconds": round(secs, 1),
             "production": False, "_reg": reg}
        m.update(_metrics(yte, reg.predict(Xte)))
        models.append(m)

    best = max(models, key=lambda m: m["r2"])
    best["production"] = True
    best["notes"] += " In production."

    coc = {"key": "cocomo", "name": "COCOMO II (baseline)", "train_seconds": None, "production": False,
           "notes": "Published formula with nominal drivers. Reference only."}
    coc.update(_metrics(yte, _cocomo([rows[i] for i in idx_test])))
    models.append(coc)

    # Which inputs the production model relies on: drop in test R² when each is shuffled.
    pi = permutation_importance(best["_reg"], Xte, yte, n_repeats=5, random_state=42, scoring="r2")
    raw = np.clip(pi.importances_mean, 0, None)
    total = raw.sum() or 1.0
    importance = sorted(({"feature": FEATURE_LABELS[k], "share": float(v / total)}
                         for k, v in zip(NUMERIC + CATEGORICAL, raw)), key=lambda f: f["share"], reverse=True)

    log_resid = np.log(best["_reg"].predict(Xte)) - np.log(yte)
    num = np.array([[r[k] for k in NUMERIC] for r in rows], dtype=float)
    return {
        "models": models, "production": best, "importance": importance, "source": source,
        "n_total": len(rows), "n_train": len(idx_train), "n_test": len(idx_test),
        "resid_sigma": float(log_resid.std()), "trained_date": date.today().isoformat(),
        "ranges": {k: (float(num[:, j].min()), float(num[:, j].max())) for j, k in enumerate(NUMERIC)},
        "categories": {k: {r[k] for r in rows} for k in CATEGORICAL},
    }


def state() -> dict:
    global _state
    if _state is None:
        with _lock:
            if _state is None:
                _state = _train()
    return _state


def meta() -> dict:
    s = state()
    return {"version": VERSION, "trained_on": s["n_train"], "tested_on": s["n_test"],
            "trained_date": s["trained_date"], "name": s["production"]["name"], "source": s["source"],
            "r2": s["production"]["r2"]}


def out_of_range(i) -> str | None:
    """Why ``i`` is outside what the models saw in training, or None when it is inside."""
    s = state()
    for k in NUMERIC:
        lo, hi = s["ranges"][k]
        v = float(getattr(i, k))
        if v < lo * 0.95 or v > hi * 1.05:
            label = "size in function points" if k == "function_points" else FEATURE_LABELS[k].lower()
            return f"{label} of {v:,.0f} is outside the training range ({lo:,.0f}–{hi:,.0f})" if k != "volatility" \
                else f"{label} is outside the training range"
    for k in CATEGORICAL:
        if getattr(i, k) not in s["categories"][k]:
            return f"no training projects use {FEATURE_LABELS[k].lower()} “{getattr(i, k)}”"
    return None


def predict_cost(i) -> float:
    reg = state()["production"]["_reg"]
    x = np.array([[getattr(i, k) for k in NUMERIC + CATEGORICAL]], dtype=object)
    return float(reg.predict(x)[0])


def public_models() -> list[dict]:
    return [{k: v for k, v in m.items() if not k.startswith("_")} for m in state()["models"]]
