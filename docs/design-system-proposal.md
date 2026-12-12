# COSTRA — Design System Proposal (draft, awaiting approval)

*Cost Optimization through Smart Trend & Risk Analytics* — an intelligent predictive
analytics framework for software project budget optimization.

Generated with the UI UX Pro Max skill (`--design-system`, density 8, variance 3, motion 3),
then adjusted for this product. Status: **proposal — not yet approved.**

## 1. Style
Minimalism / Swiss-style app shell: sidebar → filter bar → KPI strip → primary table → detail panel.
Hairline 1px borders instead of shadows, no gradients, no glassmorphism, dense layout.

## 2. Colour (one accent + three semantic)
| Role | Light | Dark | Contrast |
|---|---|---|---|
| Ink | `#0F172A` | `#F1F5F9` | 17:1 |
| Secondary text | `#475569` | `#94A3B8` | 7.6:1 / 6.9:1 |
| Page background | `#F8FAFC` | `#0B1220` | – |
| Card | `#FFFFFF` | `#111827` | – |
| Border | `#E2E8F0` | `#1F2937` | – |
| **Accent** | `#0369A1` | `#38BDF8` | 5.9:1 / 8.7:1 |
| Under budget | `#15803D` on `#F0FDF4` | `#4ADE80` | 4.8:1 / 10.7:1 |
| On budget / watch | `#B45309` on `#FFFBEB` | `#FBBF24` | 4.8:1 / 11.2:1 |
| Over budget | `#B91C1C` on `#FEF2F2` | `#F87171` | 5.9:1 / 6.8:1 |

Risk badges always pair an icon with a word; never colour alone.

## 3. Typography
Fira Sans for all UI text with tabular lining figures in tables; Fira Code only for IDs and
model parameters. Page title 20/600 · KPI value 28/600 · body 14/400 · table 13 · labels 12/500.

## 4. Charts (Chart.js)
- Dashboard: predicted vs actual cost line with confidence band; variance bars by project.
- Prediction result: P10/P50/P90 range bar; phase/resource breakdown (horizontal bars); cost drivers (diverging bars).
- What-if: live before/after bars; savings waterfall.
- Model insights: grouped MAE/RMSE/R² bars; actual vs predicted scatter with y = x line.
- Every chart: legend, hover + keyboard tooltips, "View as table" toggle.

## 5. Spacing and shape
4px grid (4/8/12/16/24/32). Cards 16px padding, 16px gaps. Radius: cards 8, inputs/buttons 6,
badges pill. Targets ≥40px desktop / ≥44px mobile. Sidebar 240px → icon rail <1280px →
5-item bottom nav <768px.

## 6. Motion, icons, currency
KPI count-up 600ms, chart transitions 300ms, all disabled under `prefers-reduced-motion`.
Lucide icons only. INR with Indian grouping: ₹2.45 Cr, ₹38.6 L, ₹38,60,000.

## Deviations from the skill's output
- Light mode default (skill suggested dark) — target users work in light-mode office tools.
- Accent changed from green `#22C55E` to blue `#0369A1` so green stays reserved for "under budget".
- Fira Code limited to IDs; KPI numbers in Fira Sans.

## Stack
Flask + Jinja templates + Tailwind + Chart.js. Mock data in INR in a single `data/mock_data.py`,
behind a `services/` layer so the real model API can be swapped in later.
