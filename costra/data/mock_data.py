"""
All mock data for COSTRA lives in this one file.

Every screen reads it through ``costra.services``, never directly. To connect the
real prediction model, replace the functions in ``costra/services/`` with API
calls that return the same shapes; templates don't need to change.

Money is in Indian rupees (INR), as whole rupees.
"""

# The date the sample portfolio is reported "as of".
AS_OF = {"year": 2026, "month": 12, "day": 12}

# Domains, methodologies and phases used by the filters and forms.
DOMAINS = ["Banking & fintech", "Healthcare", "Retail", "Logistics", "Public sector", "Internal IT"]
METHODOLOGIES = ["Agile", "Hybrid", "Waterfall"]
PHASES = ["Discovery", "Design", "Build", "Testing", "Deployment"]

# Active and recently closed projects.
#   start            "YYYY-MM" of month one
#   duration_months  planned duration
#   budget           approved budget at completion (INR)
#   predicted        model's current predicted cost at completion (P50, INR)
#   p10 / p90        80% confidence range for the predicted cost
#   actual_to_date   spend recorded so far (INR)
#   progress         share of planned scope delivered, 0-1
#   overrun_prob     probability that final cost exceeds budget, 0-1
#   kloc             thousand lines of code (estimated at completion)
#   function_points  scope size in function points
#   dev_experience   average years of experience on the team
#   complexity       1 (routine) to 5 (novel)
PROJECTS = [
    {
        "id": "PRJ-2041", "name": "UPI reconciliation engine", "domain": "Banking & fintech",
        "owner": "Priya Nair", "methodology": "Agile", "tech_stack": "Java, Spring Boot, Kafka, PostgreSQL",
        "team_size": 14, "duration_months": 12, "start": "2026-02", "phase": "Build",
        "kloc": 86, "function_points": 1240, "dev_experience": 6.5, "complexity": 4,
        "budget": 41_500_000, "predicted": 47_900_000, "p10": 44_100_000, "p90": 52_800_000,
        "actual_to_date": 30_200_000, "progress": 0.68, "overrun_prob": 0.86, "updated": "2026-12-11",
    },
    {
        "id": "PRJ-2044", "name": "Claims adjudication portal", "domain": "Healthcare",
        "owner": "Arjun Mehta", "methodology": "Hybrid", "tech_stack": ".NET 8, Angular, SQL Server",
        "team_size": 11, "duration_months": 10, "start": "2026-04", "phase": "Build",
        "kloc": 64, "function_points": 910, "dev_experience": 4.2, "complexity": 3,
        "budget": 26_800_000, "predicted": 28_300_000, "p10": 25_900_000, "p90": 31_400_000,
        "actual_to_date": 16_900_000, "progress": 0.61, "overrun_prob": 0.58, "updated": "2026-12-10",
    },
    {
        "id": "PRJ-2047", "name": "GST e-invoicing gateway", "domain": "Banking & fintech",
        "owner": "Kavya Iyer", "methodology": "Agile", "tech_stack": "Go, gRPC, Redis, AWS",
        "team_size": 8, "duration_months": 8, "start": "2026-06", "phase": "Testing",
        "kloc": 38, "function_points": 560, "dev_experience": 7.1, "complexity": 3,
        "budget": 15_600_000, "predicted": 14_700_000, "p10": 13_800_000, "p90": 15_900_000,
        "actual_to_date": 11_300_000, "progress": 0.79, "overrun_prob": 0.14, "updated": "2026-12-12",
    },
    {
        "id": "PRJ-2052", "name": "Warehouse slotting optimiser", "domain": "Logistics",
        "owner": "Rohan Kulkarni", "methodology": "Agile", "tech_stack": "Python, FastAPI, OR-Tools, React",
        "team_size": 7, "duration_months": 9, "start": "2026-05", "phase": "Build",
        "kloc": 29, "function_points": 430, "dev_experience": 5.4, "complexity": 4,
        "budget": 13_200_000, "predicted": 13_900_000, "p10": 12_600_000, "p90": 15_700_000,
        "actual_to_date": 8_700_000, "progress": 0.63, "overrun_prob": 0.49, "updated": "2026-12-09",
    },
    {
        "id": "PRJ-2055", "name": "Patient records migration", "domain": "Healthcare",
        "owner": "Sneha Reddy", "methodology": "Waterfall", "tech_stack": "Informatica, Oracle, Java",
        "team_size": 16, "duration_months": 14, "start": "2026-01", "phase": "Testing",
        "kloc": 72, "function_points": 1080, "dev_experience": 3.6, "complexity": 5,
        "budget": 52_000_000, "predicted": 61_700_000, "p10": 56_200_000, "p90": 68_900_000,
        "actual_to_date": 44_800_000, "progress": 0.71, "overrun_prob": 0.93, "updated": "2026-12-12",
    },
    {
        "id": "PRJ-2058", "name": "Dealer onboarding app", "domain": "Retail",
        "owner": "Vikram Singh", "methodology": "Agile", "tech_stack": "Flutter, Node.js, MongoDB",
        "team_size": 6, "duration_months": 6, "start": "2026-08", "phase": "Build",
        "kloc": 21, "function_points": 300, "dev_experience": 4.8, "complexity": 2,
        "budget": 7_400_000, "predicted": 6_900_000, "p10": 6_400_000, "p90": 7_600_000,
        "actual_to_date": 4_100_000, "progress": 0.62, "overrun_prob": 0.19, "updated": "2026-12-08",
    },
    {
        "id": "PRJ-2061", "name": "Fleet telematics platform", "domain": "Logistics",
        "owner": "Ananya Das", "methodology": "Hybrid", "tech_stack": "Kotlin, Kafka, TimescaleDB, Azure",
        "team_size": 12, "duration_months": 13, "start": "2026-03", "phase": "Build",
        "kloc": 79, "function_points": 1150, "dev_experience": 5.0, "complexity": 4,
        "budget": 38_900_000, "predicted": 42_600_000, "p10": 39_200_000, "p90": 47_300_000,
        "actual_to_date": 22_400_000, "progress": 0.52, "overrun_prob": 0.77, "updated": "2026-12-11",
    },
    {
        "id": "PRJ-2063", "name": "Loan origination revamp", "domain": "Banking & fintech",
        "owner": "Farhan Qureshi", "methodology": "Agile", "tech_stack": "Java, Camunda, React, PostgreSQL",
        "team_size": 10, "duration_months": 11, "start": "2026-04", "phase": "Build",
        "kloc": 58, "function_points": 860, "dev_experience": 6.0, "complexity": 3,
        "budget": 29_500_000, "predicted": 29_900_000, "p10": 27_700_000, "p90": 32_600_000,
        "actual_to_date": 17_600_000, "progress": 0.60, "overrun_prob": 0.44, "updated": "2026-12-10",
    },
    {
        "id": "PRJ-2066", "name": "HRMS payroll upgrade", "domain": "Internal IT",
        "owner": "Meera Joshi", "methodology": "Waterfall", "tech_stack": "SAP SuccessFactors, ABAP",
        "team_size": 5, "duration_months": 7, "start": "2026-07", "phase": "Testing",
        "kloc": 12, "function_points": 210, "dev_experience": 8.2, "complexity": 2,
        "budget": 6_100_000, "predicted": 5_700_000, "p10": 5_300_000, "p90": 6_200_000,
        "actual_to_date": 4_200_000, "progress": 0.77, "overrun_prob": 0.11, "updated": "2026-12-07",
    },
    {
        "id": "PRJ-2069", "name": "Kirana ordering app", "domain": "Retail",
        "owner": "Siddharth Rao", "methodology": "Agile", "tech_stack": "React Native, Python, PostgreSQL",
        "team_size": 9, "duration_months": 9, "start": "2026-06", "phase": "Build",
        "kloc": 41, "function_points": 620, "dev_experience": 3.9, "complexity": 3,
        "budget": 18_200_000, "predicted": 19_800_000, "p10": 18_100_000, "p90": 22_300_000,
        "actual_to_date": 10_300_000, "progress": 0.54, "overrun_prob": 0.71, "updated": "2026-12-11",
    },
    {
        "id": "PRJ-2072", "name": "Citizen grievance portal", "domain": "Public sector",
        "owner": "Lakshmi Menon", "methodology": "Waterfall", "tech_stack": "Java, Liferay, MySQL",
        "team_size": 13, "duration_months": 15, "start": "2026-02", "phase": "Design",
        "kloc": 67, "function_points": 990, "dev_experience": 4.5, "complexity": 3,
        "budget": 34_700_000, "predicted": 36_100_000, "p10": 32_900_000, "p90": 40_500_000,
        "actual_to_date": 15_900_000, "progress": 0.41, "overrun_prob": 0.62, "updated": "2026-12-05",
    },
    {
        "id": "PRJ-2075", "name": "Data lake consolidation", "domain": "Internal IT",
        "owner": "Nikhil Bhat", "methodology": "Hybrid", "tech_stack": "Databricks, Spark, Azure Data Factory",
        "team_size": 8, "duration_months": 10, "start": "2026-05", "phase": "Build",
        "kloc": 33, "function_points": 480, "dev_experience": 5.8, "complexity": 3,
        "budget": 17_900_000, "predicted": 16_800_000, "p10": 15_600_000, "p90": 18_400_000,
        "actual_to_date": 10_100_000, "progress": 0.64, "overrun_prob": 0.21, "updated": "2026-12-09",
    },
]

# How far the model's month-ahead prediction of portfolio spend was from the
# actual spend in each closed month (predicted / actual - 1). The dashboard
# applies it to show predicted vs actual history. Replace with real backtests.
BACKTEST_ERROR_BY_MONTH = {
    "2026-01": -0.036, "2026-02": -0.046, "2026-03": 0.018, "2026-04": -0.032,
    "2026-05": -0.026, "2026-06": -0.040, "2026-07": -0.029, "2026-08": -0.032,
    "2026-09": -0.036, "2026-10": -0.037, "2026-11": -0.043, "2026-12": 0.021,
}

# Last month's KPI values, used for "vs last month" deltas.
PREVIOUS_KPIS = {
    "total_budget": 301_800_000,
    "predicted_cost": 318_900_000,
    "variance_pct": 5.7,
    "at_risk": 4,
}


# =============================================================================
# Estimation inputs: options offered by the New estimate form
# =============================================================================

# Tech stacks. loc_per_fp converts KLOC to function points; productivity is a
# multiplier on effort (lower = faster to build); licence_per_month is INR.
TECH_STACKS = [
    {"key": "java", "name": "Java / Spring Boot", "loc_per_fp": 53, "productivity": 1.00, "licence_per_month": 40_000},
    {"key": "dotnet", "name": ".NET / C#", "loc_per_fp": 54, "productivity": 0.98, "licence_per_month": 65_000},
    {"key": "python", "name": "Python (Django / FastAPI)", "loc_per_fp": 38, "productivity": 0.92, "licence_per_month": 25_000},
    {"key": "node", "name": "Node.js + React / Angular", "loc_per_fp": 47, "productivity": 0.94, "licence_per_month": 25_000},
    {"key": "go", "name": "Go / Kotlin microservices", "loc_per_fp": 45, "productivity": 1.03, "licence_per_month": 30_000},
    {"key": "mobile", "name": "Mobile (Flutter / React Native)", "loc_per_fp": 45, "productivity": 0.96, "licence_per_month": 20_000},
    {"key": "data", "name": "Data platform (Spark / Databricks)", "loc_per_fp": 30, "productivity": 1.06, "licence_per_month": 1_20_000},
    {"key": "sap", "name": "SAP / ERP customisation", "loc_per_fp": 60, "productivity": 1.18, "licence_per_month": 2_40_000},
    {"key": "lowcode", "name": "Low-code (Salesforce / Power Apps)", "loc_per_fp": 20, "productivity": 0.80, "licence_per_month": 1_60_000},
]

# Delivery level: how finished and how scalable the software has to be.
# ``effort`` scales the build effort (testing, security, performance, ops work);
# ``infra`` scales hosting. A working prototype skips most hardening.
DELIVERY_LEVELS = [
    {"key": "prototype", "label": "Working prototype", "effort": 0.55, "infra": 0.4,
     "help": "Core features work for demos or a pilot. Few users, little hardening."},
    {"key": "mvp", "label": "MVP", "effort": 0.75, "infra": 0.7,
     "help": "Real users at small scale. Basic security, testing and monitoring."},
    {"key": "production", "label": "Production", "effort": 1.0, "infra": 1.0,
     "help": "Fully tested, secure and monitored. Scales to the expected load."},
    {"key": "critical", "label": "High-scale / critical", "effort": 1.3, "infra": 1.6,
     "help": "Heavy load, high availability, audits. Downtime is costly."},
]
DEFAULT_DELIVERY = "production"

# AI-assisted development: how much faster *coding* gets. This is the user's
# assumption, not learned from data (the training datasets predate AI tools), and
# it only speeds up the coding share of effort (AI_CODING_SHARE); requirements,
# design reviews, testing sign-off and deployment take as long as before.
AI_ASSIST_LEVELS = [
    {"value": 1.0, "label": "None", "help": "Traditional development."},
    {"value": 1.5, "label": "Autocomplete", "help": "Inline suggestions, e.g. Copilot-style."},
    {"value": 2.0, "label": "Pair-programming", "help": "Chat assistant writes and explains code with you."},
    {"value": 3.0, "label": "AI writes most code", "help": "You describe, review and test; AI writes."},
    {"value": 5.0, "label": "AI agent builds", "help": "Agent builds features end to end; you direct and check."},
]
AI_CODING_SHARE = 0.55
AI_DEFAULT_TOOL_COST = 2_000  # rupees per person per month, a typical paid AI assistant plan
# Suggested subscription per level (the user can type their own figure).
AI_TOOL_COST_HINT = {1.0: 0, 1.5: 1_000, 2.0: 2_000, 3.0: 2_000, 5.0: 8_000}

# Requirements volatility: expected share of requirements that change after kickoff.
VOLATILITY_LEVELS = [
    {"key": "low", "label": "Low", "share": 0.10, "help": "Signed-off spec, regulatory or migration work"},
    {"key": "medium", "label": "Medium", "share": 0.20, "help": "Typical product work with a clear backlog"},
    {"key": "high", "label": "High", "share": 0.35, "help": "New product, stakeholders still deciding"},
    {"key": "very_high", "label": "Very high", "share": 0.50, "help": "Exploratory, scope expected to move a lot"},
]

COMPLEXITY_LEVELS = [
    {"value": 1, "label": "Routine", "help": "CRUD screens, well-known patterns"},
    {"value": 2, "label": "Simple", "help": "Some business rules, few edge cases"},
    {"value": 3, "label": "Moderate", "help": "Workflows, reporting, a few integrations"},
    {"value": 4, "label": "Complex", "help": "Real-time, high volume or strict compliance"},
    {"value": 5, "label": "Novel", "help": "New algorithms, unproven tech, safety critical"},
]

PORTFOLIO_BLENDED_RATE = 2_20_000  # rate the portfolio projects above were budgeted at
DEFAULT_BLENDED_RATE = 85_000   # INR per person-month, fully loaded

# =============================================================================
# Cost model parameters (the mock stand-in for the trained model)
# =============================================================================
MODEL = {
    "version": "2.3",
    "trained_on": 412,
    "trained_date": "2026-11-30",
    # effort (person-months) = a * function_points ** b * multipliers
    "a": 0.0776,
    "b_base": 1.05,
    "b_per_complexity": 0.012,
    "complexity": {1: 0.78, 2: 0.89, 3: 1.00, 4: 1.17, 5: 1.38},
    "methodology": {"Agile": 0.97, "Hybrid": 1.00, "Waterfall": 1.06},
    "domain": {"Banking & fintech": 1.08, "Healthcare": 1.10, "Retail": 0.97,
               "Logistics": 1.00, "Public sector": 1.05, "Internal IT": 0.93},
    # Reference project used to explain cost drivers.
    "reference": {"function_points": 600, "complexity": 3, "dev_experience": 5.0, "methodology": "Hybrid",
                  "volatility": 0.20, "integrations": 3, "team_size": 6, "blended_rate": 2_20_000},
    "infra_base_per_month": 35_000,
    "infra_per_person_month": 4_000,
    "pm_overhead": 0.10,
}

# Phase split of total cost, by methodology (shares sum to 1).
PHASE_SPLIT = {
    "Agile": {"Discovery": 0.06, "Design": 0.10, "Build": 0.52, "Testing": 0.22, "Deployment": 0.10},
    "Hybrid": {"Discovery": 0.07, "Design": 0.12, "Build": 0.47, "Testing": 0.24, "Deployment": 0.10},
    "Waterfall": {"Discovery": 0.08, "Design": 0.15, "Build": 0.42, "Testing": 0.25, "Deployment": 0.10},
}

# Split of labour cost by role at moderate complexity.
ROLE_SPLIT = {"Developers": 0.58, "Quality assurance": 0.17, "Business analysis": 0.10,
              "Design & UX": 0.08, "DevOps": 0.07}

# Model inputs for portfolio projects that the dashboard rows link to.
PROJECT_MODEL_INPUTS = {
    "PRJ-2041": {"stack": "java", "volatility": 0.20, "integrations": 9},
    "PRJ-2044": {"stack": "dotnet", "volatility": 0.20, "integrations": 5},
    "PRJ-2047": {"stack": "go", "volatility": 0.10, "integrations": 4},
    "PRJ-2052": {"stack": "python", "volatility": 0.35, "integrations": 3},
    "PRJ-2055": {"stack": "java", "volatility": 0.10, "integrations": 7},
    "PRJ-2058": {"stack": "mobile", "volatility": 0.20, "integrations": 2},
    "PRJ-2061": {"stack": "go", "volatility": 0.20, "integrations": 6},
    "PRJ-2063": {"stack": "java", "volatility": 0.20, "integrations": 5},
    "PRJ-2066": {"stack": "sap", "volatility": 0.10, "integrations": 2},
    "PRJ-2069": {"stack": "mobile", "volatility": 0.35, "integrations": 3},
    "PRJ-2072": {"stack": "java", "volatility": 0.35, "integrations": 4},
    "PRJ-2075": {"stack": "data", "volatility": 0.20, "integrations": 6},
}

# =============================================================================
# Model insights: candidate models evaluated on the same held-out test set
# =============================================================================
TEST_SET = {"size": 83, "seed": 20261130, "split": "80 / 20 train-test, stratified by domain"}

# noise = log-scale spread of predictions around actuals; bias = systematic tilt.
MODEL_CANDIDATES = [
    {"key": "linear", "name": "Linear regression", "noise": 0.215, "bias": 0.0, "shrink": 0.18,
     "train_seconds": 0.4, "notes": "Log-linear on size and multipliers. Interpretable, misses interactions."},
    {"key": "forest", "name": "Random forest", "noise": 0.135, "bias": 0.0, "shrink": 0.08,
     "train_seconds": 6.8, "notes": "500 trees. Handles interactions; less precise at the extremes."},
    {"key": "xgboost", "name": "XGBoost", "noise": 0.105, "bias": 0.0, "shrink": 0.03,
     "train_seconds": 11.2, "notes": "Gradient-boosted trees, tuned with 5-fold CV. In production.", "production": True},
    {"key": "cocomo", "name": "COCOMO II (baseline)", "noise": 0.27, "bias": -0.08, "shrink": 0.0,
     "train_seconds": 0.0, "notes": "Industry formula with default calibration. Reference only."},
]

# Share of total gain per feature in the production model.
FEATURE_IMPORTANCE = [
    ("Function points / KLOC", 0.31), ("Team size", 0.14), ("Planned duration", 0.12),
    ("Complexity", 0.11), ("Requirements volatility", 0.09), ("Developer experience", 0.08),
    ("Integrations", 0.06), ("Tech stack", 0.04), ("Domain", 0.03), ("Methodology", 0.02),
]

# =============================================================================
# Completed projects (history). Fixed list, so the history table is stable.
#   (id, name, domain, owner, methodology, budget, final_cost, predicted_at_start, completed)
# =============================================================================
COMPLETED_PROJECTS = [
    ("PRJ-1902", "Branch banking CRM", "Banking & fintech", "Priya Nair", "Agile", 31_200_000, 33_900_000, 32_800_000, "2024-03-28"),
    ("PRJ-1907", "Pharmacy inventory sync", "Healthcare", "Arjun Mehta", "Hybrid", 12_400_000, 11_800_000, 12_100_000, "2024-05-14"),
    ("PRJ-1911", "Credit card rewards engine", "Banking & fintech", "Farhan Qureshi", "Agile", 22_600_000, 26_300_000, 25_200_000, "2024-06-30"),
    ("PRJ-1915", "Courier route planner", "Logistics", "Rohan Kulkarni", "Agile", 9_800_000, 9_300_000, 9_500_000, "2024-07-19"),
    ("PRJ-1918", "Hospital OPD scheduling", "Healthcare", "Sneha Reddy", "Waterfall", 18_900_000, 22_700_000, 21_400_000, "2024-08-31"),
    ("PRJ-1922", "Seller payouts dashboard", "Retail", "Vikram Singh", "Agile", 6_200_000, 6_000_000, 6_300_000, "2024-09-12"),
    ("PRJ-1925", "Property tax e-filing", "Public sector", "Lakshmi Menon", "Waterfall", 27_500_000, 31_800_000, 30_100_000, "2024-10-30"),
    ("PRJ-1929", "Employee self-service app", "Internal IT", "Meera Joshi", "Hybrid", 8_400_000, 8_100_000, 8_000_000, "2024-11-22"),
    ("PRJ-1933", "Mutual fund KYC revamp", "Banking & fintech", "Kavya Iyer", "Agile", 14_700_000, 14_400_000, 15_000_000, "2024-12-18"),
    ("PRJ-1936", "Cold chain monitoring", "Logistics", "Ananya Das", "Hybrid", 16_300_000, 18_100_000, 17_600_000, "2025-01-31"),
    ("PRJ-1940", "Lab results portal", "Healthcare", "Arjun Mehta", "Agile", 10_900_000, 10_400_000, 10_700_000, "2025-02-27"),
    ("PRJ-1943", "Omnichannel returns", "Retail", "Siddharth Rao", "Agile", 13_600_000, 15_900_000, 15_100_000, "2025-03-31"),
    ("PRJ-1947", "Treasury risk reporting", "Banking & fintech", "Priya Nair", "Waterfall", 24_800_000, 24_200_000, 24_900_000, "2025-04-25"),
    ("PRJ-1950", "Ration card digitisation", "Public sector", "Lakshmi Menon", "Waterfall", 35_400_000, 41_200_000, 38_900_000, "2025-05-30"),
    ("PRJ-1954", "IT asset tracker", "Internal IT", "Nikhil Bhat", "Agile", 4_600_000, 4_300_000, 4_500_000, "2025-06-13"),
    ("PRJ-1957", "Insurance claims OCR", "Healthcare", "Sneha Reddy", "Hybrid", 19_700_000, 21_000_000, 20_600_000, "2025-07-31"),
    ("PRJ-1961", "Fleet fuel analytics", "Logistics", "Rohan Kulkarni", "Agile", 7_900_000, 7_600_000, 7_700_000, "2025-08-22"),
    ("PRJ-1964", "Merchant QR onboarding", "Banking & fintech", "Farhan Qureshi", "Agile", 11_300_000, 11_900_000, 11_700_000, "2025-09-26"),
    ("PRJ-1968", "Store planogram tool", "Retail", "Vikram Singh", "Hybrid", 9_200_000, 8_700_000, 9_000_000, "2025-10-31"),
    ("PRJ-1971", "Scholarship disbursal portal", "Public sector", "Lakshmi Menon", "Hybrid", 21_800_000, 23_400_000, 22_900_000, "2025-11-28"),
    ("PRJ-1975", "Telemedicine video consult", "Healthcare", "Arjun Mehta", "Agile", 15_100_000, 14_600_000, 15_300_000, "2025-12-19"),
    ("PRJ-1978", "Finance close automation", "Internal IT", "Meera Joshi", "Waterfall", 12_800_000, 13_900_000, 13_600_000, "2026-01-30"),
    ("PRJ-1982", "Last-mile proof of delivery", "Logistics", "Ananya Das", "Agile", 8_800_000, 8_500_000, 8_600_000, "2026-03-27"),
    ("PRJ-1985", "Gold loan origination", "Banking & fintech", "Kavya Iyer", "Hybrid", 17_500_000, 19_800_000, 19_100_000, "2026-05-29"),
    ("PRJ-1989", "Loyalty points ledger", "Retail", "Siddharth Rao", "Agile", 7_300_000, 7_100_000, 7_200_000, "2026-07-31"),
    ("PRJ-1993", "Vendor invoice portal", "Internal IT", "Nikhil Bhat", "Agile", 6_700_000, 6_900_000, 6_800_000, "2026-09-25"),
]
