"""
Train, evaluate and serve the models.

By default they learn effort (person-months) from the bundled China dataset of 499
real projects; with ``instance/training_data.csv`` they learn cost in rupees instead
(see ``costra.ml.dataset``). Candidates: linear regression (log-log), random forest
and XGBoost (scikit-learn gradient boosting if xgboost is missing). All predict the
log of the target. An 80/20 split gives the held-out figures on the Model insights
screen, and the test set is used once. COCOMO II (published nominal formula) is scored
on the same test set as a reference. The candidate with the best R² serves predictions.

Training runs once per process, at start-up, and takes a few seconds.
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
from sklearn.model_selection import GridSearchCV, KFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

from costra.data import mock_data as mock
from costra.ml import dataset
from costra.ml.dataset import Spec

try:  # optional: pip install xgboost
    from xgboost import XGBRegressor
except Exception:  # pragma: no cover - depends on the environment
    XGBRegressor = None

VERSION = "3.1"
LOC_PER_FP = {s["key"]: s["loc_per_fp"] for s in mock.TECH_STACKS}

_lock = threading.Lock()
_state: dict | None = None
_instance_path: str | None = None


def init(instance_path: str) -> None:
    global _instance_path
    _instance_path = instance_path


def _matrix(rows: list[dict], spec: Spec) -> np.ndarray:
    return np.array([[r[k] for k in spec.numeric + spec.categorical] for r in rows], dtype=object)


def _log1p(a: np.ndarray) -> np.ndarray:
    return np.log1p(a.astype(float))


def _planned_labour(a: np.ndarray) -> np.ndarray:
    a = a.astype(float)
    return np.log(a[:, 0] * a[:, 1] * a[:, 2]).reshape(-1, 1)


def _pre(spec: Spec, scale: bool) -> ColumnTransformer:
    n, c = len(spec.numeric), len(spec.categorical)
    # Linear model: log of each numeric input, so it fits target = a·size^b·... (log-log).
    num = Pipeline([("log", FunctionTransformer(_log1p, feature_names_out="one-to-one")),
                    ("scale", StandardScaler())]) if scale else "passthrough"
    parts = [("num", num, list(range(n)))]
    if spec.engineered:
        # Planned labour spend (team x months x rate): the budget the plan implies.
        idx = [spec.numeric.index(k) for k in ("team_size", "duration_months", "blended_rate")]
        parts.append(("planned", FunctionTransformer(_planned_labour, feature_names_out=lambda *_: ["planned_labour"]), idx))
    parts.append(("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), list(range(n, n + c))))
    return ColumnTransformer(parts)


def _wrap(spec: Spec, estimator, scale: bool = False) -> TransformedTargetRegressor:
    pipe = Pipeline([("pre", _pre(spec, scale)), ("model", estimator)])
    return TransformedTargetRegressor(regressor=pipe, func=np.log, inverse_func=np.exp)


def _candidates() -> list[dict]:
    """Models and the small hyper-parameter grids searched with 5-fold CV on the training set."""
    if XGBRegressor is not None:
        boost = {"key": "xgboost", "name": "XGBoost",
                 "est": XGBRegressor(learning_rate=0.03, subsample=0.8, colsample_bytree=1.0, reg_lambda=5.0,
                                     random_state=42, n_jobs=1),
                 "grid": {"max_depth": [2, 3, 4], "min_child_weight": [3, 10], "n_estimators": [150, 400]},
                 "notes": "Gradient-boosted trees, tuned by 5-fold CV."}
    else:
        boost = {"key": "xgboost", "name": "Gradient boosting",
                 "est": GradientBoostingRegressor(learning_rate=0.03, subsample=0.8, random_state=42),
                 "grid": {"max_depth": [2, 3], "min_samples_leaf": [5, 15], "n_estimators": [150, 400]},
                 "notes": "scikit-learn gradient boosting, tuned by 5-fold CV (install xgboost to use XGBoost)."}
    return [
        {"key": "linear", "name": "Linear regression", "est": LinearRegression(), "scale": True, "grid": {},
         "notes": "Log-log linear fit. Interpretable, misses interactions."},
        {"key": "forest", "name": "Random forest",
         "est": RandomForestRegressor(n_estimators=200, random_state=42, n_jobs=1),
         "grid": {"min_samples_leaf": [3, 8, 15], "max_features": [1.0, 0.5]},
         "notes": "200 trees, tuned by 5-fold CV."},
        boost,
    ]


def _fit(spec: Spec, c: dict, Xtr: np.ndarray, ytr: np.ndarray) -> TransformedTargetRegressor:
    reg = _wrap(spec, c["est"], c.get("scale", False))
    if not c["grid"]:
        return reg.fit(Xtr, ytr)
    grid = {f"regressor__model__{k}": v for k, v in c["grid"].items()}
    search = GridSearchCV(reg, grid, cv=KFold(5, shuffle=True, random_state=42),
                          scoring="neg_median_absolute_error", n_jobs=1)
    return search.fit(Xtr, ytr).best_estimator_


def _metrics(actual: np.ndarray, pred: np.ndarray, digits: int) -> dict:
    err = pred - actual
    ss_tot = float(((actual - actual.mean()) ** 2).sum())
    rel = np.abs(err) / actual
    return {
        "mae": float(np.abs(err).mean()),
        "rmse": float(math.sqrt((err ** 2).mean())),
        "r2": 1 - float((err ** 2).sum()) / ss_tot,
        "mape": float(rel.mean() * 100),               # MMRE in effort-estimation papers
        "mdmre": float(np.median(rel) * 100),
        "within25": float((rel <= 0.25).mean() * 100),  # Pred(25)
        "points": [[round(float(a), digits), round(float(p), digits)] for a, p in zip(actual, pred)],
    }


def _cocomo(rows: list[dict], spec: Spec) -> np.ndarray:
    """COCOMO II post-architecture, nominal drivers: PM = 2.94 x KSLOC^1.0997."""
    out = []
    for r in rows:
        if spec.kind == "effort":   # languages are not recorded; 53 LOC per FP (a typical 3GL)
            out.append(2.94 * (r["afp"] * 53 / 1000) ** 1.0997)
        else:
            ksloc = r["function_points"] * LOC_PER_FP.get(r["stack"], 50) / 1000
            out.append(2.94 * ksloc ** 1.0997 * r["blended_rate"])
    return np.array(out)


def _train() -> dict:
    rows, source, spec = dataset.load(_instance_path)
    X, y = _matrix(rows, spec), np.array([r["target"] for r in rows], dtype=float)
    strat = [r[spec.stratify] for r in rows]
    idx_train, idx_test = train_test_split(np.arange(len(rows)), test_size=0.2, random_state=42, stratify=strat)
    Xtr, Xte, ytr, yte = X[idx_train], X[idx_test], y[idx_train], y[idx_test]
    digits = 1 if spec.unit == "pm" else 0

    models = []
    for c in _candidates():
        t0 = time.perf_counter()
        reg = _fit(spec, c, Xtr, ytr)
        secs = time.perf_counter() - t0
        m = {"key": c["key"], "name": c["name"], "notes": c["notes"], "train_seconds": round(secs, 1),
             "production": False, "_reg": reg}
        m.update(_metrics(yte, reg.predict(Xte), digits))
        models.append(m)

    best = max(models, key=lambda m: m["r2"])
    best["production"] = True
    best["notes"] += " In production."

    coc = {"key": "cocomo", "name": "COCOMO II (baseline)", "train_seconds": None, "production": False,
           "notes": "Published formula with nominal drivers. Reference only."}
    coc.update(_metrics(yte, _cocomo([rows[i] for i in idx_test], spec), digits))
    models.append(coc)

    # Which inputs the production model relies on: drop in test R² when each is shuffled.
    pi = permutation_importance(best["_reg"], Xte, yte, n_repeats=10, random_state=42, scoring="r2")
    raw = np.clip(pi.importances_mean, 0, None)
    total = raw.sum() or 1.0
    importance = sorted(({"feature": spec.labels[k], "share": float(v / total)}
                         for k, v in zip(spec.numeric + spec.categorical, raw)), key=lambda f: f["share"], reverse=True)

    # How the production model does on each dataset's share of the test set.
    by_source = []
    if spec.kind == "effort":
        pred = best["_reg"].predict(Xte)
        test_src = np.array([rows[i]["source"] for i in idx_test])
        for key, info in dataset.SOURCES.items():
            n_all = sum(1 for r in rows if r["source"] == key)
            mask = test_src == key
            rel = np.abs(pred[mask] - yte[mask]) / yte[mask] if mask.any() else np.array([])
            by_source.append({**info, "key": key, "projects": n_all, "test": int(mask.sum()),
                              "mdmre": float(np.median(rel) * 100) if rel.size else None,
                              "within25": float((rel <= 0.25).mean() * 100) if rel.size else None})

    num = np.array([[r[k] for k in spec.numeric] for r in rows], dtype=float)
    return {
        "by_source": by_source,
        "models": models, "production": best, "importance": importance, "source": source, "spec": spec,
        "n_total": len(rows), "n_train": len(idx_train), "n_test": len(idx_test),
        "trained_date": date.today().isoformat(),
        "ranges": {k: (float(num[:, j].min()), float(num[:, j].max())) for j, k in enumerate(spec.numeric)},
        "categories": {k: {r[k] for r in rows} for k in spec.categorical},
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
    return {"version": VERSION, "trained_on": s["n_train"], "tested_on": s["n_test"], "total": s["n_total"],
            "trained_date": s["trained_date"], "name": s["production"]["name"], "source": s["source"],
            "r2": s["production"]["r2"], "kind": s["spec"].kind, "unit": s["spec"].unit}


def out_of_range(i) -> str | None:
    """Why ``i`` is outside what the models saw in training, or None when it is inside."""
    s = state()
    spec, feats = s["spec"], s["spec"].from_inputs(i)
    for k in spec.numeric:
        lo, hi = s["ranges"][k]
        v = float(feats[k])
        if v < lo * 0.95 or v > hi * 1.05:
            label = spec.labels[k].lower()
            if k == "volatility":
                return f"{label} is outside the training range"
            return f"{label} of {v:,.0f} is outside the training range ({lo:,.0f}–{hi:,.0f})"
    for k in spec.categorical:
        if feats[k] not in s["categories"][k]:
            return f"no training projects use {spec.labels[k].lower()} “{feats[k]}”"
    return None


def predict(i) -> float:
    """The production model's prediction for ``i``: person-months (effort data) or rupees (cost data)."""
    s = state()
    spec, feats = s["spec"], s["spec"].from_inputs(i)
    x = np.array([[feats[k] for k in spec.numeric + spec.categorical]], dtype=object)
    return float(s["production"]["_reg"].predict(x)[0])


def public_models() -> list[dict]:
    return [{k: v for k, v in m.items() if not k.startswith("_")} for m in state()["models"]]
