# Graded-input controller run totals

| Actual controller route | All attempts | Published | Inside / uncertain / outside | Order comparison refused | Condition refused | Ineligible | Other or timeout |
|---|---:|---:|---|---:|---:|---:|---:|
| all | 180 | 156 | 154 / 0 / 2 | 5 | 7 | 12 | 0 |
| submitted_p2_p3 | 140 | 131 | 131 / 0 / 0 | 5 | 4 | 0 | 0 |
| hp | 28 | 25 | 23 / 0 / 2 | 0 | 3 | 0 | 0 |
| ineligible | 12 | 0 | 0 / 0 / 0 | 0 | 0 | 12 | 0 |
| unavailable | 0 | 0 | 0 / 0 / 0 | 0 | 0 | 0 | 0 |

Each number below counts a graded input and target once if *both* the graded and ungraded field published at that exact policy and the physical corner keys match. An uncertainty-robust change uses per-channel independent reference drift in opposing directions.

| Route | Guard | Comparisons | Harmful passed / harmful | Beneficial discarded / beneficial | Uncertainty-robust harmful passed / harmful | Uncertainty-robust beneficial discarded / beneficial | Outside-target passed |
|---|---|---:|---:|---:|---:|---:|---:|
| all | all_sides | 146 | 1 / 7 | 19 / 67 | 1 / 6 | 12 / 60 | 0 |
| all | majority | 146 | 2 / 7 | 6 / 67 | 1 / 6 | 3 / 60 | 0 |
| submitted_p2_p3 | all_sides | 124 | 1 / 1 | 10 / 55 | 1 / 1 | 6 / 51 | 0 |
| submitted_p2_p3 | majority | 124 | 1 / 1 | 0 / 55 | 1 / 1 | 0 / 51 | 0 |
| hp | all_sides | 22 | 0 / 6 | 9 / 12 | 0 / 5 | 6 / 9 | 0 |
| hp | majority | 22 | 1 / 6 | 6 / 12 | 0 / 5 | 3 / 9 | 0 |

## Passing the majority filter, then failing conditioning

| Input | Route | Guard preflight s | Actual solve attempt s | Fresh-process total s | Peak MiB | Native refusal |
|---|---|---:|---:|---:|---:|---|
| junction_L8_q0.3_t0.0001 | submitted_p2_p3 | 0.174 | 5.91 | 8.17 | 225.3 | condition_est_max=1.90831e+07 exceeds limit 1e+06 |
| mixed15_L16_q0.5_t0.001 | hp | 0.211 | 27.94 | 28.96 | 774.5 | condition_est_max=7.67325e+06 exceeds limit 1e+06 |
| mixed15_L12_q0.3_t0.001 | hp | 0.193 | 22.90 | 23.76 | 657.8 | condition_est_max=2.22351e+08 exceeds limit 1e+06 |
| junction_L6_q0.3_t0.001 | submitted_p2_p3 | 0.100 | 4.32 | 5.07 | 191.5 | condition_est_max=1.35438e+06 exceeds limit 1e+06 |
| junction_L6_q0.3_t0.0001 | submitted_p2_p3 | 0.107 | 4.37 | 5.32 | 191.5 | condition_est_max=1.35438e+06 exceeds limit 1e+06 |
| junction_L8_q0.3_t0.001 | submitted_p2_p3 | 0.169 | 5.65 | 6.48 | 224.0 | condition_est_max=1.90831e+07 exceeds limit 1e+06 |
| mixed15_L8_q0.3_t0.001 | hp | 0.126 | 15.10 | 15.87 | 514.4 | condition_est_max=1.2569e+06 exceeds limit 1e+06 |

## Published harmful cases that pass the majority filter

- `mixed15_L8_q0.5_t0.0001` used hp. Worst-channel error relative to that target’s ungraded result was 1.997×. The 1.25× increase did not survive the reference-uncertainty check. The publication was inside the field budget.
- `facing_L2_q0.5_t0.001` used submitted_p2_p3. Worst-channel error relative to that target’s ungraded result was 1.466×. The 1.25× increase survived the reference-uncertainty check. The publication was inside the field budget.
