from __future__ import annotations

from datetime import date

from flask import Blueprint, render_template, request

from costra.data import mock_data
from costra.services import portfolio

bp = Blueprint("main", __name__)

# Navigation shared by the sidebar and the mobile bottom bar.
NAV = [
    {"endpoint": "main.dashboard", "label": "Dashboard", "icon": "layout-dashboard"},
    {"endpoint": "main.new_estimate", "label": "New estimate", "short": "Estimate", "icon": "calculator"},
    {"endpoint": "main.prediction", "label": "Prediction result", "short": "Result", "icon": "file-chart-column"},
    {"endpoint": "main.optimizer", "label": "Optimizer", "icon": "sliders-horizontal"},
    {"endpoint": "main.model_insights", "label": "Model insights", "short": "Models", "icon": "chart-scatter"},
    {"endpoint": "main.history", "label": "Projects history", "short": "History", "icon": "history"},
]


@bp.app_context_processor
def inject_globals():
    as_of = date(mock_data.AS_OF["year"], mock_data.AS_OF["month"], mock_data.AS_OF["day"])
    return {"nav_items": NAV, "as_of": as_of}


@bp.route("/")
def dashboard():
    filters = portfolio.Filters(
        domain=request.args.get("domain", ""),
        methodology=request.args.get("methodology", ""),
        risk=request.args.get("risk", ""),
    )
    # ?state=error|loading lets you preview those states while designing.
    preview_state = request.args.get("state", "")
    try:
        if preview_state == "error":
            raise portfolio.ServiceError("The prediction service did not respond.")
        data = portfolio.get_dashboard(filters)
    except portfolio.ServiceError as exc:
        return render_template("dashboard.html", error=str(exc), filters=filters,
                               options=portfolio.filter_options()), 503
    return render_template("dashboard.html", data=data, filters=filters, options=data.options,
                           loading_preview=preview_state == "loading",
                           thresholds={"at_risk": int(portfolio.AT_RISK_PROBABILITY * 100),
                                       "under": int(abs(portfolio.UNDER_BUDGET_PCT)),
                                       "over": int(portfolio.OVER_BUDGET_PCT)})


def _not_built(title: str):
    return render_template("coming_soon.html", page_title=title)


@bp.route("/estimate/new")
def new_estimate():
    return _not_built("New estimate")


@bp.route("/prediction")
def prediction():
    return _not_built("Prediction result")


@bp.route("/optimizer")
def optimizer():
    return _not_built("Optimizer")


@bp.route("/models")
def model_insights():
    return _not_built("Model insights")


@bp.route("/history")
def history():
    return _not_built("Projects history")
