from __future__ import annotations

from dataclasses import replace
from datetime import date

from flask import Blueprint, Response, abort, jsonify, redirect, render_template, request, url_for

from costra.data import mock_data
from costra.ml import models as ml
from costra.services import estimator, insights, portfolio, scoring, store, validation
from costra.services import history as history_svc

bp = Blueprint("main", __name__)

# Navigation shared by the sidebar and the mobile bottom bar.
NAV = [
    {"endpoint": "main.dashboard", "label": "Dashboard", "icon": "layout-dashboard"},
    {"endpoint": "main.new_estimate", "label": "New estimate", "short": "Estimate", "icon": "calculator"},
    {"endpoint": "main.prediction", "label": "Prediction result", "short": "Result", "icon": "file-chart-column",
     "also": ["main.prediction_detail"]},
    {"endpoint": "main.optimizer", "label": "Optimizer", "icon": "sliders-horizontal"},
    {"endpoint": "main.model_insights", "label": "Model insights", "short": "Models", "icon": "chart-scatter"},
    {"endpoint": "main.history", "label": "Projects history", "short": "History", "icon": "history"},
]

THRESHOLDS = {
    "at_risk": int(portfolio.AT_RISK_PROBABILITY * 100),
    "under": int(abs(portfolio.UNDER_BUDGET_PCT)),
    "over": int(portfolio.OVER_BUDGET_PCT),
}


@bp.app_context_processor
def inject_globals():
    as_of = date(mock_data.AS_OF["year"], mock_data.AS_OF["month"], mock_data.AS_OF["day"])
    return {"nav_items": NAV, "as_of": as_of, "model_meta": ml.meta(), "thresholds": THRESHOLDS}


def _preview_state() -> str:
    """?state=loading|error previews those states on any screen."""
    return request.args.get("state", "")


# --------------------------------------------------------------------------- dashboard

@bp.route("/")
def dashboard():
    filters = portfolio.Filters(
        domain=request.args.get("domain", ""),
        methodology=request.args.get("methodology", ""),
        risk=request.args.get("risk", ""),
    )
    try:
        if _preview_state() == "error":
            raise portfolio.ServiceError("The prediction service did not respond.")
        data = portfolio.get_dashboard(filters)
    except portfolio.ServiceError as exc:
        return render_template("dashboard.html", error=str(exc), filters=filters,
                               options=portfolio.filter_options()), 503
    return render_template("dashboard.html", data=data, filters=filters, options=data.options,
                           loading_preview=_preview_state() == "loading")


# --------------------------------------------------------------------------- new estimate

def _form_context(values: dict, errors: dict | None = None, step: int = 1):
    return {
        "values": values, "errors": errors or {}, "step": step,
        "domains": mock_data.DOMAINS, "methodologies": mock_data.METHODOLOGIES,
        "stacks": mock_data.TECH_STACKS, "volatility_levels": mock_data.VOLATILITY_LEVELS,
        "complexity_levels": mock_data.COMPLEXITY_LEVELS, "delivery_levels": mock_data.DELIVERY_LEVELS, "ai_levels": mock_data.AI_ASSIST_LEVELS, "ai_share": mock_data.AI_CODING_SHARE,
        "ai_default_tool_cost": mock_data.AI_DEFAULT_TOOL_COST, "default_rate": mock_data.DEFAULT_BLENDED_RATE,
        "meta": {
            "stackNames": {s["key"]: s["name"] for s in mock_data.TECH_STACKS},
            "locPerFp": {s["key"]: s["loc_per_fp"] for s in mock_data.TECH_STACKS},
            "volatility": {v["key"]: f'{v["label"]} (~{round(v["share"] * 100)}%)' for v in mock_data.VOLATILITY_LEVELS},
            "complexity": {str(c["value"]): f'{c["value"]} · {c["label"]}' for c in mock_data.COMPLEXITY_LEVELS},
            "delivery": {d["key"]: d["label"] for d in mock_data.DELIVERY_LEVELS},
            "aiToolHint": {f"{k:g}": v for k, v in mock_data.AI_TOOL_COST_HINT.items()},
            "ai": {f'{a["value"]:g}': (a["label"] + (f' ({a["value"]:g}x coding)' if a["value"] > 1 else "")) for a in mock_data.AI_ASSIST_LEVELS},
            "steps": ["Project basics", "Size & scope", "Team & schedule", "Review"],
        },
    }


@bp.route("/estimate/new", methods=["GET", "POST"])
def new_estimate():
    if request.method == "POST":
        inputs, errors, values = validation.parse(request.form)
        if errors:
            first = min(validation.FIELD_STEP.get(k, 1) for k in errors)
            return render_template("estimate_new.html", **_form_context(values, errors, first)), 422
        source = request.form.get("source") or None
        scale, model = scoring.score(inputs, source)
        pred = estimator.predict(inputs, scale=scale)
        est_id = store.save_estimate(inputs, pred["p50"], scale, source, model)
        return redirect(url_for("main.prediction_detail", subject_id=est_id, created=1))

    values = validation.default_values()
    source = request.args.get("from")
    if source:
        subject = store.get_subject(source)
        if subject:
            values = validation.values_from_inputs(subject["inputs"])
            values["source"] = source
            if subject["kind"] == "project":
                values["name"] = f"{subject['name']} (re-estimate)"
    return render_template("estimate_new.html", **_form_context(values))


@bp.post("/api/quick-estimate")
def api_quick_estimate():
    """Live preview for the form: a range once enough inputs are valid."""
    inputs, errors, _ = validation.parse(request.form)
    needed = {"stack", "function_points", "kloc", "team_size", "duration_months", "domain"}
    if errors:
        return jsonify({"ready": False, "missing": sorted(k for k in errors if k in needed)})
    scale, model = scoring.score(inputs, request.form.get("source") or None)
    p = estimator.predict(inputs, scale=scale)
    return jsonify({"ready": True, "p10": p["p10"], "p50": p["p50"], "p90": p["p90"],
                    "overrun_prob": p["overrun_prob"], "function_points": inputs.function_points,
                    "feasibility": p["feasibility"], "model": model})


# --------------------------------------------------------------------------- prediction result

@bp.route("/prediction")
def prediction():
    if request.args.get("project"):
        return redirect(url_for("main.prediction_detail", subject_id=request.args["project"]))
    return render_template("prediction_pick.html", choices=store.subject_choices(), page_title="Prediction result")


@bp.route("/prediction/<subject_id>")
def prediction_detail(subject_id: str):
    subject = store.get_subject(subject_id)
    if subject is None:
        return render_template("prediction_pick.html", choices=store.subject_choices(), missing=subject_id,
                               page_title="Prediction result"), 404
    if _preview_state() == "error":
        return render_template("prediction.html", subject=subject, error="The prediction service did not respond."), 503
    i = subject["inputs"]
    pred = estimator.predict(i, scale=subject.get("scale", 1.0), calibration=subject["calibration"])
    tips = estimator.suggestions(i, pred["scale"], pred["p50"], pred["overrun_prob"], pred["sigma"])[:3]
    return render_template(
        "prediction.html", subject=subject, inputs=i, pred=pred, tips=tips,
        stack=estimator.STACKS[i.stack], dist=estimator.distribution(pred),
        created=request.args.get("created") == "1", loading_preview=_preview_state() == "loading",
        volatility_label=next(v["label"] for v in mock_data.VOLATILITY_LEVELS
                              if abs(v["share"] - i.volatility) < 0.051),
        complexity_label=next(c["label"] for c in mock_data.COMPLEXITY_LEVELS if c["value"] == i.complexity),
        delivery_label=next(d["label"] for d in mock_data.DELIVERY_LEVELS if d["key"] == i.delivery),
        ai_label=next((a["label"] for a in mock_data.AI_ASSIST_LEVELS if a["value"] == i.ai_speedup), "None"),
        traditional=(estimator.predict(replace(i, ai_speedup=1.0, ai_tool_cost=0), scale=pred["scale"])
                     if i.ai_speedup > 1 or i.ai_tool_cost else None),
        ai_tools_total=i.ai_tool_cost * i.team_size * i.duration_months,
    )


# --------------------------------------------------------------------------- optimizer

def _scenario_payload(subject: dict, changes: dict) -> dict:
    base_inputs = subject["inputs"]
    base = estimator.predict(base_inputs, scale=subject.get("scale", 1.0), calibration=subject["calibration"])
    scale = base["scale"]
    allowed = {"team_size": int, "duration_months": int, "function_points": int, "volatility": float,
               "dev_experience": float, "blended_rate": int, "integrations": int, "ai_tool_cost": int}
    clean = {}
    for k, cast in allowed.items():
        if k in changes and changes[k] is not None:
            try:
                clean[k] = cast(changes[k])
            except (TypeError, ValueError):
                continue
    try:
        if float(changes.get("ai_speedup")) in {a["value"] for a in mock_data.AI_ASSIST_LEVELS}:
            clean["ai_speedup"] = float(changes["ai_speedup"])
    except (TypeError, ValueError):
        pass
    if changes.get("delivery") in {d["key"] for d in mock_data.DELIVERY_LEVELS}:
        clean["delivery"] = changes["delivery"]
    clean["team_size"] = min(200, max(1, clean.get("team_size", base_inputs.team_size)))
    clean["duration_months"] = min(60, max(1, clean.get("duration_months", base_inputs.duration_months)))
    clean["function_points"] = max(20, clean.get("function_points", base_inputs.function_points))
    scenario_inputs = replace(base_inputs, **clean)
    unchanged = scenario_inputs == base_inputs
    scen = base if unchanged else estimator.predict(scenario_inputs, scale=scale)
    if not unchanged and base["overrun_prob"] is not None:
        scen["overrun_prob"] = estimator.relative_overrun(base["overrun_prob"], base["p50"], scen["p50"], base["sigma"])

    def summary(p, i):
        return {"p50": p["p50"], "p10": p["p10"], "p90": p["p90"], "overrun_prob": p["overrun_prob"],
                "needed_months": round(p["needed_months"], 1), "effort_pm": round(p["effort_pm"]),
                "team_size": i.team_size, "duration_months": i.duration_months,
                "function_points": i.function_points, "monthly_burn": round(p["monthly_burn"]),
                "resources": [{"name": r["name"], "cost": round(r["cost"])} for r in p["resources"]]}

    return {
        "base": summary(base, base_inputs),
        "scenario": summary(scen, scenario_inputs),
        "budget": base_inputs.budget,
        "curve": estimator.cost_curve(scenario_inputs, scale),
        "suggestions": estimator.suggestions(scenario_inputs, scale, scen["p50"], scen["overrun_prob"], base["sigma"]),
        "applied": {k: v for k, v in clean.items() if getattr(base_inputs, k) != v},
    }


@bp.route("/optimizer")
def optimizer():
    choices = store.subject_choices()
    subject_id = request.args.get("id") or (choices[0]["id"] if choices else None)
    subject = store.get_subject(subject_id) if subject_id else None
    if subject is None:
        abort(404)
    payload = _scenario_payload(subject, {})
    return render_template("optimizer.html", subject=subject, inputs=subject["inputs"], choices=choices,
                           payload=payload, page_title="Optimizer")


@bp.post("/api/scenario")
def api_scenario():
    body = request.get_json(silent=True) or {}
    subject = store.get_subject(body.get("id", ""))
    if subject is None:
        return jsonify({"error": "Unknown project or estimate."}), 404
    return jsonify(_scenario_payload(subject, body.get("changes") or {}))


# --------------------------------------------------------------------------- model insights

@bp.route("/models")
def model_insights():
    if _preview_state() == "error":
        return render_template("models.html", error="Model evaluation results are unavailable right now.",
                               page_title="Model insights"), 503
    return render_template("models.html", data=insights.get_insights(), page_title="Model insights",
                           loading_preview=_preview_state() == "loading")


# --------------------------------------------------------------------------- history

def _history_query() -> history_svc.HistoryQuery:
    a = request.args
    try:
        page = int(a.get("page", 1))
    except ValueError:
        page = 1
    return history_svc.HistoryQuery(q=a.get("q", "").strip(), domain=a.get("domain", ""),
                                methodology=a.get("methodology", ""), status=a.get("status", ""),
                                outcome=a.get("outcome", ""), sort=a.get("sort", "date"),
                                dir=a.get("dir", "desc"), page=page)


@bp.route("/history")
def history():
    q = _history_query()
    if _preview_state() == "error":
        return render_template("history.html", q=q, error="Project history could not be loaded.",
                               options=portfolio.filter_options(), statuses=history_svc.STATUSES,
                               page_title="Projects history"), 503
    return render_template("history.html", q=q, result=history_svc.search(q), options=portfolio.filter_options(),
                           statuses=history_svc.STATUSES, page_title="Projects history",
                           loading_preview=_preview_state() == "loading")


@bp.route("/history/export.csv")
def history_export():
    q = _history_query()
    body = "﻿" + history_svc.export_csv(q)   # BOM so Excel reads ₹ and names correctly
    return Response(body, mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename=costra-projects-{date.today().isoformat()}.csv"})

