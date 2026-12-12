# Training datasets

Four public effort-estimation datasets from the PROMISE Software Engineering Repository,
788 completed projects in all. Each copy comes from https://github.com/danrodgar/DASE
(`datasets/effortEstimation/`, published under CC0 1.0), converted from ARFF to CSV with no
other changes. Cite the PROMISE repository and each dataset in any report that uses them.

| File | Dataset | Origin | Projects | Size | Duration | Effort |
|---|---|---|---|---|---|---|
| china.csv | China | China | 499 | `AFP` | `Duration` (months) | `Effort` (hours) |
| desharnais.csv | Desharnais | Canada | 81 | `PointsAjust` | `Length` (months) | `Effort` (hours) |
| kitchenham.csv | Kitchenham | One outsourcing company | 145 | `Adjusted.function.points` | `Actual.duration` (days) | `Actual.effort` (hours) |
| maxwell.csv | Maxwell | Finland (a bank) | 63 | `size_D` (function points) | `duration_D` (months) | `effort_D` (hours) |

Effort is converted to person-months at 152 hours, and Kitchenham's duration to months at
30.4 days.

## china.csv

499 completed software projects with their actual effort. This is the "China" effort
estimation dataset from the PROMISE Software Engineering Repository, a standard benchmark
in software effort estimation research.

- Source of this copy: https://github.com/danrodgar/DASE
  (`datasets/effortEstimation/china.arff`), which is published under CC0 1.0.
  It was converted from ARFF to CSV with no other changes.
- Cite the PROMISE repository and the dataset in any report that uses these results.

| Column | Meaning |
|---|---|
| AFP | Adjusted function points (size) |
| Input, Output, Enquiry, File, Interface | Function point components |
| Added, Changed, Deleted | Function points added, changed and deleted |
| Resource | Resource level: whose effort is recorded (1 = development team only … 4 = team plus users and operations) |
| Duration | Project duration in months |
| DevType | `NewDev` (new development) or `Maint` (enhancement) |
| AdjFactor | Function point adjustment factor |
| Effort | Actual effort in person-hours (the target) |

Costra trains its effort models on AFP, Duration, DevType and Resource, because those
correspond to inputs the estimate form collects. Effort is converted to person-months at
152 hours, the COCOMO convention.
