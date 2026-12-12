# Costra

**Cost Optimization through Smart Trend & Risk Analytics**: an intelligent predictive
analytics framework for software project budget optimization.

Costra predicts what a software project will cost from its inputs (team size, duration,
complexity, tech stack, KLOC / function points, developer experience), flags the risk of
going over budget, and suggests ways to bring the cost down.

![Dashboard](docs/screenshots/desktop-light.png)

## Screens

| Screen | Route | What it shows |
|---|---|---|
| Dashboard | `/` | KPI cards, predicted vs actual spend, recent projects with risk badges |
| New estimate | `/estimate/new` | 4-step form with validation, helper text and a live preliminary range |
| Prediction result | `/prediction/<id>` | Cost with P10–P90 range, overrun probability, phase/resource breakdown, cost drivers, savings ideas |
| Optimizer | `/optimizer?id=<id>` | Team, timeline and scope sliders with live cost, cost-by-timeline curve, applicable savings ideas |
| Model insights | `/models` | Linear regression, random forest, XGBoost (and COCOMO II baseline) on MAE, RMSE, R², MAPE; actual vs predicted scatter; feature importance |
| Projects history | `/history` | Search, filters, sorting, pagination and CSV export (`/history/export.csv`) |

| | |
|---|---|
| ![New estimate](docs/screenshots/estimate.png) | ![Prediction result](docs/screenshots/prediction.png) |
| ![Optimizer](docs/screenshots/optimizer.png) | ![Model insights](docs/screenshots/models.png) |
| ![Projects history](docs/screenshots/history.png) | ![Dark mode](docs/screenshots/desktop-dark.png) |

Every chart has a table view, every page works with the keyboard, and on phones the
sidebar becomes a bottom nav.

## Run it

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
FLASK_DEBUG=1 .venv/bin/flask --app app run
```

Open http://127.0.0.1:5000. The compiled CSS, fonts, icons and Chart.js are committed, so
Node is only needed if you change styles.

On Windows (PowerShell):

```powershell
py -m venv .venv
.venv\Scripts\pip install -r requirements.txt
$env:FLASK_DEBUG=1; .venv\Scripts\flask --app app run
```

When the app starts, the terminal shows a COSTRA start-up screen: a loading bar while the
models train, then the logo and a summary. Set `COSTRA_NO_BANNER=1` to turn it off, or
`NO_COLOR=1` for plain text.

![Terminal start-up screen](docs/screenshots/terminal-banner.png)

Saved estimates go to `instance/costra.db` (SQLite, not committed). The cost models train
when the app starts, in about two seconds.

Preview loading and error states on any data screen by adding `?state=loading` or
`?state=error` (for example `/?state=loading`, `/models?state=error`). Empty states:
`/?domain=Internal%20IT&risk=high`, `/history?q=zzzz`.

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
  services/portfolio.py        Dashboard figures
  services/estimator.py        Cost model: prediction, range, overrun risk, drivers, savings ideas
  services/insights.py         Model comparison (real test-set metrics)
  services/history.py          Search, filter, sort and CSV export
  services/store.py            Saved estimates (SQLite in instance/)
  services/scoring.py          Picks the model that prices an estimate
  ml/dataset.py                Training data: your CSV, or the synthetic generator
  ml/models.py                 Training, test metrics, feature importance, predictions
  services/validation.py       Server-side form rules (mirrors the client)
  formatting.py                ₹ formatting with lakh/crore grouping
  views.py                     Routes
  templates/                   Jinja templates (base shell, dashboard, macros)
  static/css/input.css         Design tokens + Tailwind source  → app.css (built)
  static/js/                   app.js (theme, count-up, toggles), charts.js, one file per screen
docs/design-system.md          The approved design system
```

## The cost models

New estimates are priced by models trained with scikit-learn and XGBoost (`costra/ml/`).

1. **Data.** **788 real completed projects** from four public datasets in the PROMISE
   repository, bundled in `costra/data/datasets/` with sources and columns:

   | Dataset | Origin | Projects |
   |---|---|---|
   | China | China | 499 |
   | Desharnais | Canada | 81 |
   | Kitchenham | One outsourcing company (country not recorded) | 145 |
   | Maxwell | Finland (a bank) | 63 |

   No free public dataset of Indian projects exists. ISBSG, which is paid, has Indian, US
   and UK projects. The US datasets NASA93 and COCOMO81 measure size in lines of code and
   don't record duration, so they can't be pooled with these.
2. **Training.** Linear regression (log-log), random forest and XGBoost each predict
   log(effort) from function points and duration (plus project type and resource level where
   recorded). There is an 80/20 split stratified by dataset; random forest and XGBoost
   settings are chosen by 5-fold cross-validation on the training set, and the test set is
   used once. COCOMO II (nominal formula) is scored as a reference.
3. **Pricing.** The best model by test R² predicts development effort. Costra adjusts it for
   complexity, volatility, experience, delivery level, stack, domain, team coordination and
   AI assistance (none of which the datasets record), then prices it with the estimate's rate.
4. **Fallback.** Inputs outside the training range use the parametric model. The result page
   says which model was used and why.

Held-out results (158 test projects): R² 0.499, median error 46%, Pred(25) 32%. The best
model is linear regression, with XGBoost close behind. Uncalibrated COCOMO II overestimates
these projects about 4–6 times.

**AI assistance.** Step 3 asks how much faster coding gets with AI tools (none, 1.5×, 2×,
3× or 5×). The datasets predate AI tools, so this is the user's assumption and is not
learned. Only the coding share of effort (55%) speeds up, following Amdahl's law. The
result page shows the estimate with and without it.

**Your own data.** Put your organisation's cost history in `instance/training_data.csv` and
restart, and the models learn cost in rupees from all the form's inputs instead. It needs at
least 50 rows with these columns. `volatility` is a share (0.10–0.50), `actual_cost` is in
rupees, and the text columns use the values from `costra/data/mock_data.py`:

```
function_points,team_size,duration_months,complexity,dev_experience,volatility,integrations,blended_rate,domain,methodology,stack,delivery,actual_cost
```

## Connecting the real model

Views never read `mock_data.py` directly. Replace the function bodies in
`costra/services/` (start with `scoring.score` and `insights.get_insights`) with calls
to your model's API and return the same shapes. Raise `ServiceError` on failure and the
error state is shown automatically.

JSON endpoints used by the pages:

- `POST /api/quick-estimate`: form fields → preliminary P10/P50/P90 and overrun probability
- `POST /api/scenario`: `{"id": "PRJ-2041", "changes": {"team_size": 12, "duration_months": 15, "function_points": 1100}}` → baseline vs scenario, curve and savings ideas

## Design

Swiss-style app shell, one accent colour (`#0369A1`) and three budget colours
(under / on / over). Fira Sans, Lucide icons and Chart.js, with light and dark themes.
WCAG AA contrast, visible keyboard focus, a table view behind every chart, and motion
that respects reduced-motion settings. See [docs/design-system.md](docs/design-system.md).
