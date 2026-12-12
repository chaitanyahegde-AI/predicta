"""Server-side validation for the New estimate form (the client checks are a convenience)."""

from __future__ import annotations

import re
from datetime import date

from costra.data import mock_data as mock
from costra.services.estimator import STACKS, EstimateInputs

VOLATILITY = {v["key"]: v["share"] for v in mock.VOLATILITY_LEVELS}

# Which step each field lives on, so the form can reopen at the first error.
FIELD_STEP = {
    "delivery": 2, "ai_speedup": 3, "ai_tool_cost": 3, "name": 1, "domain": 1, "methodology": 1, "stack": 1, "start": 1, "budget": 1,
    "sizing_method": 2, "function_points": 2, "kloc": 2, "integrations": 2, "volatility": 2,
    "team_size": 3, "duration_months": 3, "dev_experience": 3, "complexity": 3, "blended_rate": 3,
}


def default_values() -> dict:
    today = date.today()
    y, m = (today.year + 1, 1) if today.month == 12 else (today.year, today.month + 1)
    return {
        "source": "", "name": "", "domain": "", "methodology": "Agile", "stack": "", "start": f"{y}-{m:02d}", "budget": "",
        "sizing_method": "fp", "delivery": mock.DEFAULT_DELIVERY, "ai_speedup": "1", "ai_tool_cost": "0", "function_points": "", "kloc": "", "integrations": "3", "volatility": "medium",
        "team_size": "", "duration_months": "", "dev_experience": "5", "complexity": "3",
        "blended_rate": f"{mock.DEFAULT_BLENDED_RATE:,}".replace(",", ""),
    }


def values_from_inputs(i: EstimateInputs) -> dict:
    vol_key = min(VOLATILITY, key=lambda k: abs(VOLATILITY[k] - i.volatility))
    return {
        "delivery": i.delivery, "ai_speedup": f"{i.ai_speedup:g}", "ai_tool_cost": str(i.ai_tool_cost), "name": i.name, "domain": i.domain, "methodology": i.methodology, "stack": i.stack, "start": i.start,
        "budget": str(i.budget or ""), "sizing_method": i.sizing_method,
        "function_points": str(i.function_points), "kloc": "" if i.kloc is None else f"{i.kloc:g}",
        "integrations": str(i.integrations), "volatility": vol_key, "team_size": str(i.team_size),
        "duration_months": str(i.duration_months), "dev_experience": f"{i.dev_experience:g}",
        "complexity": str(i.complexity), "blended_rate": str(i.blended_rate),
    }


def _num(raw: str) -> float | None:
    raw = (raw or "").replace(",", "").replace("₹", "").strip()
    if not raw:
        return None
    try:
        return float(raw)
    except ValueError:
        return None


def parse(form) -> tuple[EstimateInputs | None, dict, dict]:
    values = {k: (form.get(k) or "").strip() for k in default_values()}
    errors: dict[str, str] = {}

    name = values["name"]
    if len(name) < 3:
        errors["name"] = "Enter a project name of at least 3 characters."
    elif len(name) > 80:
        errors["name"] = "Keep the project name under 80 characters."

    if values["domain"] not in mock.DOMAINS:
        errors["domain"] = "Choose the business domain."
    if values["methodology"] not in mock.METHODOLOGIES:
        errors["methodology"] = "Choose a delivery methodology."
    if values["stack"] not in STACKS:
        errors["stack"] = "Choose the main tech stack."
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", values["start"]):
        errors["start"] = "Enter the start month."

    budget = None
    if values["budget"]:
        b = _num(values["budget"])
        if b is None:
            errors["budget"] = "Enter the budget as a number of rupees, e.g. 25000000."
        elif b < 5_00_000:
            errors["budget"] = "Budget must be at least ₹5,00,000."
        elif b > 5_000 * 10_000_000:
            errors["budget"] = "Budget looks too large. Check the number of zeros."
        else:
            budget = int(b)

    method = values["sizing_method"] if values["sizing_method"] in ("fp", "kloc") else "fp"
    fp = None
    kloc = None
    if method == "fp":
        v = _num(values["function_points"])
        if v is None:
            errors["function_points"] = "Enter the size in function points."
        elif not 50 <= v <= 20_000:
            errors["function_points"] = "Function points must be between 50 and 20,000."
        else:
            fp = int(round(v))
    else:
        v = _num(values["kloc"])
        if v is None:
            errors["kloc"] = "Enter the size in KLOC (thousands of lines of code)."
        elif not 1 <= v <= 2_000:
            errors["kloc"] = "KLOC must be between 1 and 2,000."
        else:
            kloc = v
            if values["stack"] in STACKS:
                fp = max(50, int(round(v * 1000 / STACKS[values["stack"]]["loc_per_fp"])))

    def int_field(key, lo, hi, msg_missing, msg_range):
        v = _num(values[key])
        if v is None or v != int(v):
            errors[key] = msg_missing
            return None
        if not lo <= v <= hi:
            errors[key] = msg_range
            return None
        return int(v)

    integrations = int_field("integrations", 0, 50, "Enter a whole number of integrations.", "Integrations must be between 0 and 50.")
    if values["volatility"] not in VOLATILITY:
        errors["volatility"] = "Choose how much the requirements are likely to change."
    team = int_field("team_size", 1, 200, "Enter the team size as a whole number.", "Team size must be between 1 and 200 people.")
    duration = int_field("duration_months", 1, 60, "Enter the duration in whole months.", "Duration must be between 1 and 60 months.")

    exp = _num(values["dev_experience"])
    if exp is None:
        errors["dev_experience"] = "Enter the team's average years of experience."
    elif not 0 <= exp <= 30:
        errors["dev_experience"] = "Experience must be between 0 and 30 years."

    if values["delivery"] not in {d["key"] for d in mock.DELIVERY_LEVELS}:
        errors["delivery"] = "Choose how finished the software needs to be."

    ai = _num(values["ai_speedup"])
    if ai not in {a["value"] for a in mock.AI_ASSIST_LEVELS}:
        errors["ai_speedup"] = "Choose how much AI assistance you’ll use."

    tool = _num(values["ai_tool_cost"] or "0")
    if tool is None or tool != tool or tool < 0 or tool > 2_00_000 or round(tool) != tool:
        errors["ai_tool_cost"] = "Enter the monthly AI tool cost per person in rupees, 0 to 2,00,000."

    cx = _num(values["complexity"])
    if cx not in (1, 2, 3, 4, 5):
        errors["complexity"] = "Choose a complexity level."

    rate = int_field("blended_rate", 30_000, 20_00_000, "Enter the rate in rupees per person-month.",
                     "Rate must be between ₹30,000 and ₹20,00,000 per person-month.")

    if errors:
        return None, errors, values

    inputs = EstimateInputs(
        name=name, domain=values["domain"], methodology=values["methodology"], stack=values["stack"],
        start=values["start"], function_points=fp, integrations=integrations,
        volatility=VOLATILITY[values["volatility"]], team_size=team, duration_months=duration,
        dev_experience=round(exp, 1), complexity=int(cx), blended_rate=rate, budget=budget,
        sizing_method=method, kloc=kloc, delivery=values["delivery"], ai_speedup=float(ai or 1), ai_tool_cost=int(tool or 0),
    )
    return inputs, {}, values
