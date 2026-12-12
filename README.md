# Costra

**Cost Optimization through Smart Trend & Risk Analytics**: an intelligent predictive
analytics framework for software project budget optimization.

Costra predicts what a software project will cost from its inputs (team size, duration,
complexity, tech stack, KLOC / function points, developer experience), flags the risk of
going over budget, and suggests ways to bring the cost down.

![Dashboard](docs/screenshots/desktop-light.png)

## Status

| Screen | State |
|---|---|
| Dashboard | Built |
| New estimate | Next |
| Prediction result | Planned |
| Optimizer / what-if | Planned |
| Model insights | Planned |
| Projects history | Planned |

## Run it

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
FLASK_DEBUG=1 .venv/bin/flask --app app run
```

Open http://127.0.0.1:5000. The compiled CSS, fonts, icons and Chart.js are committed, so
Node is only needed if you change styles.

Preview the other states of the dashboard:

- `/?state=loading`: skeleton loading state
- `/?state=error`: the service-unavailable state
- `/?domain=Internal%20IT&risk=high`: the empty "no matches" state

## Change styles or icons

```bash
npm install
npm run build:css      # or: npm run watch:css
npm run vendor         # re-copies Chart.js, fonts and the Lucide icon sprite
```

## Project layout

```
app.py                         Flask entry point
costra/
  data/mock_data.py            ALL mock data (INR) — the only file to replace
  services/portfolio.py        What views call; swap the bodies for real model API calls
  formatting.py                ₹ formatting with lakh/crore grouping
  views.py                     Routes
  templates/                   Jinja templates (base shell, dashboard, macros)
  static/css/input.css         Design tokens + Tailwind source  → app.css (built)
  static/js/                   app.js (theme, count-up, toggles), charts.js, dashboard.js
docs/design-system.md          The approved design system
```

## Connecting the real model

Views never read `mock_data.py` directly. Replace the function bodies in
`costra/services/portfolio.py` with calls to your model's API and return the same
shapes. Raise `ServiceError` on failure and the error state is shown automatically.

## Design

Swiss-style app shell, one accent colour (`#0369A1`) and three budget colours
(under / on / over). Fira Sans, Lucide icons and Chart.js, with light and dark themes.
WCAG AA contrast, visible keyboard focus, a table view behind every chart, and motion
that respects reduced-motion settings. See [docs/design-system.md](docs/design-system.md).
