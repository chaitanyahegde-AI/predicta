"""
Cost estimator: the stand-in for the trained model.

``predict()`` turns project inputs into a predicted cost with a confidence range,
breakdowns by phase and resource, overrun probability and the drivers behind it.
``suggestions()`` tries cost-saving levers and reports the ones that help.

The model is a calibrated parametric formula (COCOMO-style effort, schedule
pressure, team coordination, non-labour costs) whose parameters live in
``mock_data.MODEL``. To use the real model, keep these function signatures and
the returned dict shapes, and call the model's API instead.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, replace

from costra.data import mock_data as mock

Z80 = 0.8416   # z-score for P80
Z90 = 1.2816   # z-score for P10 / P90

STACKS = {s["key"]: s for s in mock.TECH_STACKS}
DELIVERY = {d["key"]: d for d in mock.DELIVERY_LEVELS}


@dataclass(frozen=True)
class EstimateInputs:
    name: str
    domain: str
    methodology: str
    stack: str
    start: str                      # "YYYY-MM"
    function_points: int
    integrations: int
    volatility: float               # share of requirements expected to change, 0-1
    team_size: int
    duration_months: int
    dev_experience: float           # average years
    complexity: int                 # 1-5
    blended_rate: int               # INR per person-month
    budget: int | None = None
    sizing_method: str = "fp"       # "fp" or "kloc" (how the user entered size)
    kloc: float | None = None
    delivery: str = "production"    # key in mock.DELIVERY_LEVELS
    ai_speedup: float = 1.0         # coding speed-up from AI assistance (user's assumption)
    ai_tool_cost: int = 0           # AI tool subscriptions, rupees per person per month

    def to_dict(self) -> dict:
        return asdict(self)


def _phi(x: float) -> float:
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def _clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def _multipliers(i: EstimateInputs) -> dict[str, float]:
    m = mock.MODEL
    return {
        "complexity": m["complexity"][i.complexity],
        "experience": _clamp(1.25 - 0.05 * i.dev_experience, 0.80, 1.25),
        "methodology": m["methodology"][i.methodology],
        "volatility": 1 + 0.8 * (i.volatility - 0.20),
        "integrations": max(0.88, 1 + 0.03 * (i.integrations - 3)),
        "stack": STACKS[i.stack]["productivity"],
        "domain": m["domain"][i.domain],
        "delivery": DELIVERY[i.delivery]["effort"],
        # Amdahl: only the coding share of effort speeds up.
        "ai": (1 - mock.AI_CODING_SHARE) + mock.AI_CODING_SHARE / max(1.0, i.ai_speedup),
    }


MAX_COMPRESSION = 1.5   # work needing more than 1.5x the planned time cannot be crashed into it


def _core(i: EstimateInputs) -> dict:
    """Raw model output in rupees (before any calibration)."""
    m = mock.MODEL
    b = m["b_base"] + m["b_per_complexity"] * (i.complexity - 3)
    mult = _multipliers(i)
    e0 = m["a"] * i.function_points ** b * math.prod(mult.values())
    coordination = 1 + 0.02 * max(0, i.team_size - 5)
    effort = e0 * coordination                      # person-months of real work
    needed_months = effort / i.team_size
    compression = needed_months / i.duration_months
    if compression > 1:
        # Overtime, contractors, rework. Beyond MAX_COMPRESSION the plan is not
        # feasible at all: the premium stops growing and the result is flagged
        # instead (see ``feasibility``), rather than billing an impossible plan.
        premium = 1 + 0.35 * (min(compression, MAX_COMPRESSION) - 1)
        billed = effort * premium
    else:
        premium = 1.0
        billed = max(effort, 0.85 * i.team_size * i.duration_months)  # paid but idle capacity
    labour = billed * i.blended_rate
    infra = ((m["infra_base_per_month"] + m["infra_per_person_month"] * i.team_size) * i.duration_months
             * DELIVERY[i.delivery]["infra"])
    licences = STACKS[i.stack]["licence_per_month"] * i.duration_months
    pm = m["pm_overhead"] * labour
    ai_tools = i.ai_tool_cost * i.team_size * i.duration_months
    total = labour + infra + licences + pm + ai_tools
    sigma = _clamp(0.09 + 0.025 * (i.complexity - 1) + 0.35 * i.volatility
                   + 0.15 * max(0.0, min(compression, MAX_COMPRESSION) - 1) - 0.006 * min(i.dev_experience, 10), 0.07, 0.38)
    return {
        "b": b, "mult": mult, "effort": effort, "billed": billed, "coordination": coordination,
        "needed_months": needed_months, "compression": compression, "premium": premium,
        "labour": labour, "infra": infra, "licences": licences, "pm": pm, "ai_tools": ai_tools,
        "fixed": infra + licences + ai_tools, "total": total, "sigma": sigma,
    }


def _drivers(i: EstimateInputs, c: dict, scale: float = 1.0) -> list[dict]:
    """Each factor's effect on labour cost versus the reference project (log-additive)."""
    m = mock.MODEL
    ref = m["reference"]
    stack = STACKS[i.stack]
    contrib = [
        ("size", "Scope size", m["b_base"] * math.log(i.function_points / ref["function_points"]),
         f"{i.function_points:,} function points vs {ref['function_points']} typical"),
        ("complexity", "Complexity", math.log(c["mult"]["complexity"]) + (c["b"] - m["b_base"]) * math.log(i.function_points),
         f"Level {i.complexity} of 5 vs 3 typical"),
        ("experience", "Developer experience", math.log(c["mult"]["experience"]),
         f"{i.dev_experience:g} years average vs {ref['dev_experience']:g} typical"),
        ("volatility", "Requirements volatility", math.log(c["mult"]["volatility"]),
         f"{round(i.volatility * 100)}% expected change vs 20% typical"),
        ("integrations", "Integrations", math.log(c["mult"]["integrations"]),
         f"{i.integrations} external systems vs {ref['integrations']} typical"),
        ("stack", "Tech stack", math.log(c["mult"]["stack"]), stack["name"]),
        ("domain", "Domain & compliance", math.log(c["mult"]["domain"]), i.domain),
        ("methodology", "Methodology", math.log(c["mult"]["methodology"]), i.methodology),
        ("ai", "AI assistance", math.log(c["mult"]["ai"]),
         f"Coding {i.ai_speedup:g}x faster (your assumption)" if i.ai_speedup > 1 else "None"),
        ("delivery", "Delivery level", math.log(c["mult"]["delivery"]),
         f'{DELIVERY[i.delivery]["label"]} vs production'),
        ("team", "Team coordination", math.log(c["coordination"] / (1 + 0.02 * max(0, ref["team_size"] - 5))),
         f"{i.team_size} people vs {ref['team_size']} typical"),
        ("schedule", "Schedule fit", math.log(c["billed"] / c["effort"]),
         (f"Needs {c['needed_months'] * scale:.1f} months, planned {i.duration_months}"
          if c["compression"] > 1 else f"Team has spare capacity ({c['needed_months'] * scale:.1f} of {i.duration_months} months needed)")),
        ("rate", "Labour rate", math.log(i.blended_rate / ref["blended_rate"]),
         f"₹{i.blended_rate:,} vs ₹{ref['blended_rate']:,} per person-month"),
    ]
    out = [
        {"key": k, "label": label, "impact_pct": round((math.exp(v) - 1) * 100, 1), "detail": detail}
        for k, label, v, detail in contrib
    ]
    out = [d for d in out if abs(d["impact_pct"]) >= 0.5]
    out.sort(key=lambda d: abs(d["impact_pct"]), reverse=True)
    return out


def _scaled_total(c: dict, scale: float) -> float:
    """Total cost with ``scale`` applied to effort-driven costs only (labour and PM).
    Fixed costs (hosting, licences, AI subscriptions) are real prices and are not scaled."""
    return (c["labour"] + c["pm"]) * scale + c["fixed"]


def scale_for_total(c: dict, target_total: float) -> float:
    """The scale that makes ``_scaled_total`` equal ``target_total``."""
    return max(0.05, (target_total - c["fixed"]) / (c["labour"] + c["pm"]))


def predict(i: EstimateInputs, scale: float = 1.0, calibration: dict | None = None) -> dict:
    """
    Predict cost for ``i``. ``scale`` multiplies effort and the effort-driven costs
    (labour, PM); fixed costs are real prices and are added as they are. It keeps
    variants of a calibrated or ML-priced estimate consistent. ``calibration`` pins the
    headline P50/P10/P90 and overrun probability to known values.
    """
    c = _core(i)
    if calibration:
        scale = scale_for_total(c, calibration["p50"])
    p50 = _scaled_total(c, scale)
    sigma = c["sigma"]
    p10 = p50 * math.exp(-Z90 * sigma)
    p90 = p50 * math.exp(Z90 * sigma)
    if calibration:
        p10, p90 = calibration["p10"], calibration["p90"]
        # Implied spread from the pinned range, so P80 and the curve agree with it.
        sigma = (math.log(p90) - math.log(p10)) / (2 * Z90)
    p80 = p50 * math.exp(Z80 * sigma)

    overrun_prob = None
    if i.budget:
        overrun_prob = 1 - _phi(math.log(i.budget / p50) / sigma)
        if calibration and calibration.get("overrun_prob") is not None:
            overrun_prob = calibration["overrun_prob"]

    labour = c["labour"] * scale
    qa_boost = 1 + 0.08 * (i.complexity - 3)
    roles = dict(mock.ROLE_SPLIT)
    roles["Quality assurance"] *= qa_boost
    total_share = sum(roles.values())
    resources = [{"name": k, "cost": labour * v / total_share} for k, v in roles.items()]
    resources += [
        {"name": "Project management", "cost": c["pm"] * scale},
        {"name": "Cloud & infrastructure", "cost": c["infra"]},
        {"name": "Licences", "cost": c["licences"]},
    ]
    if c["ai_tools"]:
        resources.append({"name": "AI tools", "cost": c["ai_tools"]})
    for r in resources:
        r["share"] = r["cost"] / p50
    resources.sort(key=lambda r: r["cost"], reverse=True)

    phases = [{"name": k, "cost": p50 * v, "share": v} for k, v in mock.PHASE_SPLIT[i.methodology].items()]

    variance_pct = (p50 / i.budget - 1) * 100 if i.budget else None
    compression = c["needed_months"] * scale / i.duration_months
    return {
        "p50": round(p50), "p10": round(p10), "p80": round(p80), "p90": round(p90), "sigma": sigma,
        "overrun_prob": overrun_prob,
        "variance_pct": variance_pct,
        # Effort and schedule follow the same calibration as cost.
        "effort_pm": c["effort"] * scale,
        "needed_months": c["needed_months"] * scale,
        "compression": compression,
        "feasibility": feasibility(i, scale) if compression > MAX_COMPRESSION else None,
        "monthly_burn": p50 / i.duration_months,
        "phases": phases,
        "resources": resources,
        "drivers": _drivers(i, c, scale),
        "scale": scale,
    }


def feasibility(i: EstimateInputs, scale: float = 1.0) -> dict:
    """
    For a plan that cannot be delivered as set: the team that would fit the
    planned timeline, and the timeline that would fit the planned team.
    ``team_needed`` is None when adding people can no longer shorten the work.
    """
    m = mock.MODEL
    b = m["b_base"] + m["b_per_complexity"] * (i.complexity - 3)
    e0 = m["a"] * i.function_points ** b * math.prod(_multipliers(i).values()) * scale
    team_needed = None
    for t in range(1, 501):
        if e0 * (1 + 0.02 * max(0, t - 5)) / t <= i.duration_months:
            team_needed = t
            break
    effort = e0 * (1 + 0.02 * max(0, i.team_size - 5))
    # Shortest realistic timeline with a team of up to 50 people.
    best_t, best_months = i.team_size, effort / i.team_size
    for t in range(i.team_size, 51):
        months = e0 * (1 + 0.02 * max(0, t - 5)) / t
        if months < best_months:
            best_t, best_months = t, months
    return {
        "effort_pm": effort,
        "capacity_pm": i.team_size * i.duration_months,
        "months_needed": math.ceil(effort / i.team_size),
        "team_needed": team_needed,
        "fastest_team": best_t,
        "fastest_months": math.ceil(best_months),
    }


def _phi_inv(p: float) -> float:
    lo, hi = -8.0, 8.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if _phi(mid) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def relative_overrun(base_prob: float, base_p50: float, new_p50: float, sigma: float) -> float:
    """
    Overrun probability for a variant, anchored on the baseline's probability so
    an unchanged plan gives exactly the same number (matters for calibrated projects).
    """
    p = min(max(base_prob, 1e-4), 1 - 1e-4)
    z0 = _phi_inv(1 - p)                     # budget's z-score under the baseline
    z = z0 + math.log(base_p50 / new_p50) / sigma
    return 1 - _phi(z)


def distribution(pred: dict, points: int = 60) -> dict:
    """Lognormal density of final cost, for the overrun chart."""
    mu = math.log(pred["p50"])
    s = pred["sigma"]
    lo = math.exp(mu - 2.6 * s)
    hi = math.exp(mu + 2.6 * s)
    xs = [lo + (hi - lo) * k / (points - 1) for k in range(points)]
    ys = [math.exp(-((math.log(x) - mu) ** 2) / (2 * s * s)) / (x * s * math.sqrt(2 * math.pi)) for x in xs]
    peak = max(ys)
    return {"x": [round(x) for x in xs], "y": [round(y / peak, 4) for y in ys]}


def cost_curve(i: EstimateInputs, scale: float) -> dict:
    """Predicted P50 across a range of timelines, holding team and scope fixed."""
    lo = max(2, round(i.duration_months * 0.5))
    hi = min(60, max(lo + 4, round(i.duration_months * 1.7)))
    months = list(range(lo, hi + 1))
    costs = [round(_scaled_total(_core(replace(i, duration_months=d)), scale)) for d in months]
    return {"months": months, "p50": costs}


def _p50(i: EstimateInputs, scale: float) -> float:
    return _scaled_total(_core(i), scale)


def suggestions(i: EstimateInputs, scale: float, base_p50: float | None = None,
                base_prob: float | None = None, sigma: float | None = None) -> list[dict]:
    """Cost-saving levers, best first. Only levers that save at least 1% are returned."""
    base = base_p50 if base_p50 is not None else _p50(i, scale)
    c = _core(i)
    cands: list[tuple[str, str, str, EstimateInputs, float, dict]] = []

    if c["compression"] > 1.05 and i.duration_months < 60:
        d = min(60, math.ceil(c["needed_months"]))
        cands.append(("timeline", f"Extend the timeline to {d} months",
                      f"Go-live moves out by {d - i.duration_months} month{'s' if d - i.duration_months != 1 else ''}; removes overtime and contractor premiums.",
                      replace(i, duration_months=d), 0.0, {"duration_months": d}))

    best_team, best_cost = i.team_size, base
    for t in range(max(2, i.team_size // 3), min(200, i.team_size * 2) + 1):
        alt = replace(i, team_size=t)
        # Never suggest a team that leaves the schedule tighter than it already is.
        if _core(alt)["compression"] > max(1.0, c["compression"]) + 1e-9:
            continue
        cost = _p50(alt, scale)
        if cost < best_cost - 1:
            best_team, best_cost = t, cost
    if best_team != i.team_size:
        fewer = best_team < i.team_size
        cands.append(("team", f"{'Reduce' if fewer else 'Grow'} the team to {best_team} people",
                      ("Less coordination overhead and idle time; watch for key-person risk."
                       if fewer else "Removes schedule pressure; needs faster onboarding."),
                      replace(i, team_size=best_team), 0.0, {"team_size": best_team}))

    if i.ai_speedup < 2:
        tool = i.ai_tool_cost or mock.AI_DEFAULT_TOOL_COST
        cands.append(("ai", "Use AI pair-programming",
                      f"Assumes coding gets 2x faster (your assumption) and adds ₹{tool:,} per person per month for the tool.",
                      replace(i, ai_speedup=2.0, ai_tool_cost=tool), 0.0, {"ai_speedup": 2.0, "ai_tool_cost": tool}))

    if i.delivery in ("production", "critical"):
        cands.append(("mvp", "Ship an MVP first",
                      "Launch a smaller-scale first version; harden and scale it once usage is proven.",
                      replace(i, delivery="mvp"), 0.0, {"delivery": "mvp"}))

    fp = round(i.function_points * 0.85)
    cands.append(("scope", "Defer 15% of scope to a later release",
                  f"About {i.function_points - fp:,} function points of lower-priority features ship in phase 2.",
                  replace(i, function_points=fp), 0.0, {"function_points": fp}))

    if i.volatility > 0.12:
        v = round(max(0.10, i.volatility - 0.10), 2)
        sprint = 3 * 0.5 * i.blended_rate * scale
        cands.append(("volatility", "Run a 2-week discovery sprint before build",
                      f"Adds about ₹{sprint / 1e5:.1f} L and two weeks upfront; cuts expected requirement churn to {round(v * 100)}%.",
                      replace(i, volatility=v), sprint, {"volatility": v}))

    if i.dev_experience < 7:
        e = round(i.dev_experience + 1.5, 1)
        r = round(i.blended_rate * 1.03)
        cands.append(("experience", "Add a senior tech lead",
                      "Blended rate rises about 3%, but fewer defects and less rework.",
                      replace(i, dev_experience=e, blended_rate=r), 0.0, {"dev_experience": e, "blended_rate": r}))

    if i.integrations >= 5:
        n = i.integrations - 2
        cands.append(("integrations", "Reuse the API gateway for two integrations",
                      "Fewer custom connectors to build and test; depends on gateway capacity.",
                      replace(i, integrations=n), 0.0, {"integrations": n}))

    r = round(i.blended_rate * 0.90)
    cands.append(("rate", "Move 30% of build work to a lower-cost delivery centre",
                  "Blended rate drops about 10%; needs clear handoffs across locations.",
                  replace(i, blended_rate=r), 0.0, {"blended_rate": r}))

    out = []
    for key, title, tradeoff, variant, extra, changes in cands:
        new = _p50(variant, scale) + extra
        saving = base - new
        if saving / base * 100 < 1.0:
            continue
        prob = None
        if i.budget and base_prob is not None and sigma:
            prob = relative_overrun(base_prob, base, new, sigma)
        elif i.budget:
            prob = 1 - _phi(math.log(i.budget / new) / _core(variant)["sigma"])
        out.append({"key": key, "title": title, "tradeoff": tradeoff, "saving": round(saving),
                    "saving_pct": round(saving / base * 100, 1), "new_p50": round(new),
                    "new_overrun_prob": prob, "changes": changes})
    out.sort(key=lambda s: s["saving"], reverse=True)
    return out


def inputs_from_project(p: dict) -> EstimateInputs:
    extra = mock.PROJECT_MODEL_INPUTS[p["id"]]
    return EstimateInputs(
        name=p["name"], domain=p["domain"], methodology=p["methodology"], stack=extra["stack"],
        start=p["start"], function_points=p["function_points"], integrations=extra["integrations"],
        volatility=extra["volatility"], team_size=p["team_size"], duration_months=p["duration_months"],
        dev_experience=p["dev_experience"], complexity=p["complexity"],
        blended_rate=mock.PORTFOLIO_BLENDED_RATE, budget=p["budget"], kloc=p.get("kloc"),
    )
