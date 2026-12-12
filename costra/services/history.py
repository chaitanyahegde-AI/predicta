"""Projects history: active, completed and estimated projects in one searchable list."""

from __future__ import annotations

import csv
import io
import math
from dataclasses import dataclass

from costra.data import mock_data as mock
from costra.services import store
from costra.services.estimator import STACKS
from costra.services.portfolio import budget_status

PAGE_SIZE = 15
SORTS = {
    "date": lambda r: r["date"],
    "name": lambda r: r["name"].lower(),
    "budget": lambda r: r["budget"] or 0,
    "cost": lambda r: r["cost"],
    "variance": lambda r: r["variance_pct"] if r["variance_pct"] is not None else -1e9,
}
STATUSES = ["Active", "Completed", "Estimate"]


@dataclass
class HistoryQuery:
    q: str = ""
    domain: str = ""
    methodology: str = ""
    status: str = ""
    outcome: str = ""       # under / on / over
    sort: str = "date"
    dir: str = "desc"
    page: int = 1

    @property
    def active(self) -> bool:
        return bool(self.q or self.domain or self.methodology or self.status or self.outcome)


def all_rows() -> list[dict]:
    rows = []
    for p in mock.PROJECTS:
        v = (p["predicted"] / p["budget"] - 1) * 100
        rows.append({"id": p["id"], "name": p["name"], "domain": p["domain"], "owner": p["owner"],
                     "methodology": p["methodology"], "status": "Active", "budget": p["budget"],
                     "cost": p["predicted"], "cost_label": "Predicted", "variance_pct": v,
                     "outcome": budget_status(v), "date": p["updated"], "date_label": "Updated",
                     "linkable": True})
    for (pid, name, domain, owner, meth, budget, final, _pred, done) in mock.COMPLETED_PROJECTS:
        v = (final / budget - 1) * 100
        rows.append({"id": pid, "name": name, "domain": domain, "owner": owner, "methodology": meth,
                     "status": "Completed", "budget": budget, "cost": final, "cost_label": "Final",
                     "variance_pct": v, "outcome": budget_status(v), "date": done, "date_label": "Completed",
                     "linkable": False})
    for e in store.list_estimates():
        i = e["inputs"]
        v = (e["p50"] / i["budget"] - 1) * 100 if i.get("budget") else None
        rows.append({"id": e["id"], "name": i["name"], "domain": i["domain"], "owner": "You",
                     "methodology": i["methodology"], "status": "Estimate", "budget": i.get("budget"),
                     "cost": e["p50"], "cost_label": "Predicted", "variance_pct": v,
                     "outcome": budget_status(v) if v is not None else None, "date": e["created"],
                     "date_label": "Created", "linkable": True,
                     "stack": STACKS.get(i["stack"], {}).get("name")})
    return rows


def _filtered(q: HistoryQuery) -> list[dict]:
    rows = all_rows()
    if q.q:
        n = q.q.lower()
        rows = [r for r in rows if n in r["name"].lower() or n in r["id"].lower() or n in r["owner"].lower()]
    if q.domain:
        rows = [r for r in rows if r["domain"] == q.domain]
    if q.methodology:
        rows = [r for r in rows if r["methodology"] == q.methodology]
    if q.status:
        rows = [r for r in rows if r["status"] == q.status]
    if q.outcome:
        rows = [r for r in rows if r["outcome"] == q.outcome]
    key = SORTS.get(q.sort, SORTS["date"])
    rows.sort(key=key, reverse=(q.dir != "asc"))
    return rows


def search(q: HistoryQuery) -> dict:
    rows = _filtered(q)
    total = len(rows)
    pages = max(1, math.ceil(total / PAGE_SIZE))
    page = min(max(1, q.page), pages)
    start = (page - 1) * PAGE_SIZE
    completed = [r for r in rows if r["status"] == "Completed"]
    summary = {
        "count": total,
        "budget": sum(r["budget"] or 0 for r in rows),
        "cost": sum(r["cost"] for r in rows),
        "completed_on_or_under": sum(1 for r in completed if r["outcome"] in ("under", "on")),
        "completed": len(completed),
    }
    return {"rows": rows[start:start + PAGE_SIZE], "total": total, "page": page, "pages": pages,
            "start": start + 1 if total else 0, "end": min(start + PAGE_SIZE, total), "summary": summary}


def export_csv(q: HistoryQuery) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["ID", "Project", "Domain", "Owner", "Methodology", "Status", "Budget (INR)",
                "Cost (INR)", "Cost type", "Variance (%)", "Budget status", "Date", "Date type"])
    labels = {"under": "Under budget", "on": "On budget", "over": "Over budget", None: ""}
    for r in _filtered(q):
        w.writerow([r["id"], r["name"], r["domain"], r["owner"], r["methodology"], r["status"],
                    r["budget"] or "", r["cost"], r["cost_label"],
                    "" if r["variance_pct"] is None else f"{r['variance_pct']:.1f}",
                    labels[r["outcome"]], r["date"], r["date_label"]])
    return buf.getvalue()
