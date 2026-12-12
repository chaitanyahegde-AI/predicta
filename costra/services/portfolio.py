"""
Portfolio service: the only place views get project and portfolio numbers from.

Today it reads ``costra.data.mock_data``. To use the real model, keep these
function signatures and return shapes, and replace the bodies with API calls.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from costra.data import mock_data as mock

# Thresholds shared by every screen so badges and KPIs always agree.
AT_RISK_PROBABILITY = 0.60      # overrun probability at or above this = "at risk"
MEDIUM_RISK_PROBABILITY = 0.30
UNDER_BUDGET_PCT = -2.0         # variance at or below this = under budget
OVER_BUDGET_PCT = 5.0           # variance above this = over budget

MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


class ServiceError(RuntimeError):
    """Raised when portfolio data cannot be loaded (e.g. the model API is down)."""


@dataclass
class Filters:
    domain: str = ""
    methodology: str = ""
    risk: str = ""          # "", "low", "medium", "high"
    q: str = ""

    @property
    def active(self) -> bool:
        return bool(self.domain or self.methodology or self.risk or self.q)


@dataclass
class Dashboard:
    projects: list[dict]
    recent: list[dict]
    kpis: dict
    trend: dict
    variance: list[dict]
    options: dict = field(default_factory=dict)


# --------------------------------------------------------------------------- helpers

def _month_index(ym: str) -> int:
    y, m = ym.split("-")
    return int(y) * 12 + int(m) - 1


def _ym(index: int) -> str:
    return f"{index // 12}-{index % 12 + 1:02d}"


def _label(index: int) -> str:
    return f"{MONTH_NAMES[index % 12]} {index // 12}"


def _scurve(x: float) -> float:
    """Cumulative share of spend at fraction x of the schedule (cosine S-curve)."""
    x = min(max(x, 0.0), 1.0)
    return (1 - math.cos(math.pi * x)) / 2


AS_OF_INDEX = mock.AS_OF["year"] * 12 + mock.AS_OF["month"] - 1


def risk_level(prob: float) -> str:
    if prob >= AT_RISK_PROBABILITY:
        return "high"
    if prob >= MEDIUM_RISK_PROBABILITY:
        return "medium"
    return "low"


def budget_status(variance_pct: float) -> str:
    if variance_pct <= UNDER_BUDGET_PCT:
        return "under"
    if variance_pct > OVER_BUDGET_PCT:
        return "over"
    return "on"


def _enrich(p: dict) -> dict:
    variance_pct = (p["predicted"] / p["budget"] - 1) * 100
    start = _month_index(p["start"])
    elapsed = AS_OF_INDEX - start + 1
    return {
        **p,
        "variance_pct": variance_pct,
        "variance_abs": p["predicted"] - p["budget"],
        "risk": risk_level(p["overrun_prob"]),
        "status": budget_status(variance_pct),
        "start_index": start,
        "elapsed_months": elapsed,
        "spent_pct": p["actual_to_date"] / p["budget"] * 100,
    }


def _matches(p: dict, f: Filters) -> bool:
    if f.domain and p["domain"] != f.domain:
        return False
    if f.methodology and p["methodology"] != f.methodology:
        return False
    if f.risk and p["risk"] != f.risk:
        return False
    if f.q:
        needle = f.q.lower()
        if needle not in p["name"].lower() and needle not in p["id"].lower() and needle not in p["owner"].lower():
            return False
    return True


def _project_series(p: dict, months: list[int]) -> dict[str, list[float | None]]:
    """Cumulative plan, actual, predicted and P10/P90 forecast for one project."""
    d = p["duration_months"]
    start = p["start_index"]
    e = min(p["elapsed_months"], d + 24)
    a = p["actual_to_date"]
    # Forecast finish: remaining scope at the pace planned, never earlier than plan.
    d_forecast = max(d, e + round((1 - p["progress"]) * d))
    s_e = _scurve(e / d_forecast)

    def forward(final: float, t: int) -> float:
        if t <= e:
            return a
        share = (_scurve(t / d_forecast) - s_e) / max(1e-9, 1 - s_e)
        return a + (final - a) * share

    out: dict[str, list[float | None]] = {"plan": [], "actual": [], "predicted": [], "p10": [], "p90": []}
    for idx in months:
        t = idx - start + 1  # month number within the project
        out["plan"].append(p["budget"] * _scurve(t / d) if t > 0 else 0.0)
        if idx <= AS_OF_INDEX:
            actual_t = a * _scurve(t / d_forecast) / max(1e-9, s_e) if t > 0 else 0.0
            actual_t = min(actual_t, a)
            out["actual"].append(actual_t)
            err = mock.BACKTEST_ERROR_BY_MONTH.get(_ym(idx), 0.0)
            out["predicted"].append(actual_t * (1 + err))
        else:
            out["actual"].append(None)
            out["predicted"].append(forward(p["predicted"], t))
        if idx < AS_OF_INDEX:
            out["p10"].append(None)
            out["p90"].append(None)
        else:
            out["p10"].append(forward(p["p10"], t))
            out["p90"].append(forward(p["p90"], t))
    return out


def _trend(projects: list[dict]) -> dict:
    first = min((p["start_index"] for p in projects), default=AS_OF_INDEX - 11)
    first = min(first, AS_OF_INDEX - 11)
    last = AS_OF_INDEX + 6
    months = list(range(first, last + 1))
    keys = ["plan", "actual", "predicted", "p10", "p90"]
    totals: dict[str, list[float | None]] = {k: [None] * len(months) for k in keys}
    for p in projects:
        s = _project_series(p, months)
        for k in keys:
            for i, v in enumerate(s[k]):
                if v is None:
                    continue
                totals[k][i] = (totals[k][i] or 0.0) + v
    return {
        "labels": [_label(m) for m in months],
        "as_of_label": _label(AS_OF_INDEX),
        "as_of_position": months.index(AS_OF_INDEX),
        **{k: [None if v is None else round(v) for v in totals[k]] for k in keys},
    }


def _kpis(projects: list[dict], filtered: bool) -> dict:
    total_budget = sum(p["budget"] for p in projects)
    predicted = sum(p["predicted"] for p in projects)
    p10 = sum(p["p10"] for p in projects)
    p90 = sum(p["p90"] for p in projects)
    spent = sum(p["actual_to_date"] for p in projects)
    variance_pct = (predicted / total_budget - 1) * 100 if total_budget else 0.0
    at_risk = [p for p in projects if p["risk"] == "high"]
    prev = mock.PREVIOUS_KPIS
    by_status = {s: sum(1 for p in projects if p["status"] == s) for s in ("under", "on", "over")}
    return {
        "total_budget": total_budget,
        "predicted_cost": predicted,
        "predicted_p10": p10,
        "predicted_p90": p90,
        "spent": spent,
        "variance_pct": variance_pct,
        "variance_abs": predicted - total_budget,
        "variance_status": budget_status(variance_pct),
        "at_risk": len(at_risk),
        "at_risk_exposure": sum(max(0, p["predicted"] - p["budget"]) for p in at_risk),
        "project_count": len(projects),
        "by_status": by_status,
        # Month-on-month deltas only make sense for the unfiltered portfolio.
        "delta": None if filtered else {
            "total_budget": total_budget - prev["total_budget"],
            "predicted_cost": predicted - prev["predicted_cost"],
            "variance_pct": variance_pct - prev["variance_pct"],
            "at_risk": len(at_risk) - prev["at_risk"],
        },
    }


# --------------------------------------------------------------------------- public API

def filter_options() -> dict:
    return {
        "domains": mock.DOMAINS,
        "methodologies": mock.METHODOLOGIES,
        "risks": [("low", "Low risk"), ("medium", "Medium risk"), ("high", "High risk")],
    }


def get_dashboard(filters: Filters) -> Dashboard:
    try:
        all_projects = [_enrich(p) for p in mock.PROJECTS]
    except Exception as exc:  # pragma: no cover - mirrors a failing API call
        raise ServiceError("Could not load portfolio data.") from exc

    projects = [p for p in all_projects if _matches(p, filters)]
    recent = sorted(projects, key=lambda p: p["updated"], reverse=True)[:8]
    variance = sorted(
        ({"id": p["id"], "name": p["name"], "variance_pct": round(p["variance_pct"], 1),
          "variance_abs": p["variance_abs"], "status": p["status"]} for p in projects),
        key=lambda r: r["variance_pct"], reverse=True,
    )
    return Dashboard(
        projects=projects,
        recent=recent,
        kpis=_kpis(projects, filters.active),
        trend=_trend(projects),
        variance=variance,
        options=filter_options(),
    )
