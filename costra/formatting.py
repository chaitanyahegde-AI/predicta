"""Number and currency formatting in Indian conventions (lakh / crore grouping)."""

from __future__ import annotations

from datetime import date

CRORE = 10_000_000
LAKH = 100_000


def group_indian(n: int) -> str:
    """12345678 -> '1,23,45,678'."""
    sign = "-" if n < 0 else ""
    s = str(abs(int(round(n))))
    if len(s) <= 3:
        return sign + s
    head, tail = s[:-3], s[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return sign + ",".join(parts) + "," + tail


def inr(n: float) -> str:
    """Full rupee amount: ₹1,23,45,678."""
    return f"₹{group_indian(int(round(n)))}" if n >= 0 else f"−₹{group_indian(int(round(-n)))}"


def inr_compact(n: float, digits: int = 2) -> str:
    """Compact rupee amount: ₹4.79 Cr, ₹38.6 L, ₹85,000."""
    neg = n < 0
    a = abs(n)
    if a >= CRORE:
        out = f"₹{a / CRORE:.{digits}f} Cr"
    elif a >= LAKH:
        out = f"₹{a / LAKH:.1f} L"
    else:
        out = f"₹{group_indian(int(round(a)))}"
    return ("−" if neg else "") + out


def pct(x: float, digits: int = 1, signed: bool = False) -> str:
    """Percentage from a ratio-in-percent value (5.4 -> '5.4%'). Uses a true minus sign."""
    s = f"{abs(x):.{digits}f}%"
    if x < 0:
        return "−" + s
    if signed and x > 0:
        return "+" + s
    return s


def variance(x: float, digits: int = 1) -> str:
    """Signed variance vs budget; past +200% it reads as a multiple ('27.6× budget')."""
    if x >= 200:
        return f"{x / 100 + 1:,.1f}× budget"
    return pct(x, digits, True)


def people(n: int) -> str:
    return f"{n} person" if n == 1 else f"{n} people"


def months(n: int) -> str:
    return f"{n} month" if n == 1 else f"{n} months"


def short_date(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%b')}"


def register(app) -> None:
    app.jinja_env.filters["inr"] = inr
    app.jinja_env.filters["inr_compact"] = inr_compact
    app.jinja_env.filters["pct"] = pct
    app.jinja_env.filters["short_date"] = short_date
    app.jinja_env.filters["group_indian"] = group_indian
    app.jinja_env.filters["variance"] = variance
    app.jinja_env.filters["people"] = people
    app.jinja_env.filters["months"] = months
