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
