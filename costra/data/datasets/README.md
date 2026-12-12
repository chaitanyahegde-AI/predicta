# Training datasets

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
