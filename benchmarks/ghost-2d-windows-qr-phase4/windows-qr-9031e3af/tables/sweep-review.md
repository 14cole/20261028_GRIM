# Continuous sweep timing review

[Cost report](../PERFORMANCE.md) · [All timing alerts](deviations.md) · [Aligned observations](../results/series/context/windows.csv) · [Source comparisons](../results/series/context/alerts.csv) · [Repeat measurements](series-recheck.md)

Each flagged observation is compared with the median of its four original same-side observations and the corresponding four in the independent block. The order is flagged value / original median / repeat median. A dash means there is no second block. A row marked all uses process CPU, solver total and the controller’s average host estimate. Frequency rows use solver CPU, solver time and the sampled host estimate within the call. The final column counts other-block alarms at the same scope, comparison and arm. All timings, including the flags, stay in their original summaries.

The background estimate is total busy processor time less the solver process CPU, divided by logical processor count and elapsed time, in percent. For a frequency this compares the first and last observations contained inside the call. It can suggest host activity but cannot identify a process, resource wait or scheduler cause.

| Process | GHz | Alarm | Solver seconds | CPU seconds | Background % | Assembly seconds | Other block | Flags there |
|---|---:|---|---:|---:|---:|---:|---|---:|
| whole-sQR-2B | all | cpu_s | 452.16 / 425.42 / 409.69 | 853.81 / 744.92 / 719.41 | 2.00 / 3.07 / 2.43 | 296.74 / 276.26 / 264.81 | recheck | 0 |
| whole-fitQR-3A | all | flat_s max_sample_gap_s | 428.10 / 429.77 / 409.19 | 749.64 / 767.23 / 719.29 | 7.40 / 4.98 / 2.28 | 274.97 / 278.46 / 264.56 | follow | 0 |
| whole-wQR-1A | 2 | elapsed_s solver_s angular_s assembly_s factor_s | 14.65 / 10.37 / 9.76 | 24.38 / 19.20 / 17.11 | 55.78 / 2.42 / 2.50 | 9.85 / 6.87 / 6.37 | recheck | 0 |
| whole-wQR-1A | 3 | elapsed_s solver_s assembly_s factor_s | 25.93 / 18.11 / 17.17 | 43.38 / 32.80 / 30.12 | 49.67 / 2.45 / 2.36 | 18.61 / 12.09 / 11.36 | recheck | 0 |
| whole-wQR-2A | 4 | solver_cpu_s | 26.31 / 24.11 / 23.48 | 52.44 / 43.22 / 42.85 | 2.10 / 2.52 / 2.58 | 17.38 / 15.60 / 15.13 | recheck | 0 |
| whole-wQR-2A | 5 | solver_cpu_s | 36.07 / 33.40 / 32.50 | 68.11 / 58.91 / 57.83 | 1.93 / 2.37 / 2.70 | 23.91 / 21.74 / 21.13 | recheck | 0 |
| whole-wQR-2A | 6 | solver_cpu_s | 48.46 / 45.34 / 43.78 | 90.45 / 78.33 / 76.85 | 1.76 / 2.23 / 2.33 | 32.04 / 29.60 / 28.46 | recheck | 0 |
| whole-wQR-2A | 8 | solver_cpu_s | 72.18 / 67.35 / 65.59 | 138.05 / 117.80 / 115.37 | 1.89 / 2.26 / 2.54 | 41.62 / 38.28 / 36.97 | recheck | 0 |
| whole-wQR-2A | 9 | solver_cpu_s | 95.83 / 90.68 / 87.35 | 176.02 / 154.30 / 149.75 | 2.08 / 2.31 / 2.33 | 56.94 / 53.53 / 51.16 | recheck | 0 |
| whole-wQR-2A | 10 | solver_cpu_s | 109.41 / 103.93 / 99.91 | 200.89 / 176.90 / 170.87 | 1.73 / 2.32 / 2.42 | 64.61 / 60.79 / 57.86 | recheck | 0 |
| whole-wQR-2B | 1 | solver_cpu_s | 5.29 / 5.02 / 4.79 | 9.48 / 8.11 / 8.09 | 2.04 / 3.25 / 2.89 | 3.48 / 3.16 / 3.04 | recheck | 0 |
| whole-wQR-2B | 2 | solver_cpu_s | 10.87 / 9.91 / 9.73 | 20.70 / 17.43 / 17.16 | 2.10 / 2.03 / 2.46 | 7.34 / 6.53 / 6.42 | recheck | 0 |
| whole-wQR-2B | 3 | solver_cpu_s | 18.87 / 17.51 / 16.98 | 35.98 / 30.77 / 29.50 | 1.93 / 2.07 / 2.45 | 12.78 / 11.69 / 11.26 | recheck | 0 |
| whole-wQR-2B | 8 | solver_cpu_s | 65.43 / 62.40 / 59.15 | 126.59 / 110.00 / 105.91 | 1.96 / 2.90 / 2.23 | 41.74 / 39.72 / 37.03 | recheck | 0 |
| whole-wQR-2B | 9 | solver_cpu_s | 87.63 / 82.72 / 80.53 | 161.92 / 140.68 / 138.89 | 1.70 / 2.26 / 2.39 | 57.01 / 53.54 / 51.76 | recheck | 0 |
| whole-wQR-2B | 10 | solver_cpu_s | 100.35 / 94.60 / 92.11 | 186.30 / 161.44 / 158.23 | 1.68 / 2.42 / 2.29 | 64.39 / 60.34 / 58.41 | recheck | 0 |
| whole-sQR-2A | 1 | solver_cpu_s | 5.39 / 5.05 / 4.87 | 9.88 / 8.46 / 8.46 | 1.31 / 2.94 / 2.17 | 3.60 / 3.27 / 3.13 | recheck | 0 |
| whole-sQR-2A | 2 | solver_cpu_s | 10.56 / 9.91 / 9.38 | 20.08 / 17.22 / 16.51 | 3.16 / 2.78 / 2.06 | 6.99 / 6.42 / 6.03 | recheck | 0 |
| whole-sQR-2A | 3 | solver_cpu_s | 18.10 / 16.60 / 16.25 | 34.56 / 29.20 / 28.91 | 1.56 / 1.80 / 2.44 | 12.02 / 10.74 / 10.48 | recheck | 0 |
| whole-sQR-2A | 4 | solver_cpu_s | 25.08 / 23.22 / 22.60 | 47.72 / 40.98 / 39.98 | 1.57 / 2.60 / 2.73 | 16.28 / 14.63 / 14.32 | recheck | 0 |
| whole-sQR-1A | 6 | angular_s factor_s | 53.87 / 46.16 / 43.48 | 90.58 / 83.07 / 75.84 | 31.35 / 2.10 / 2.25 | 32.52 / 31.25 / 29.14 | recheck | 0 |
| whole-sQR-2A | 9 | solver_cpu_s | 95.45 / 87.80 / 86.68 | 175.44 / 149.09 / 147.74 | 1.76 / 2.27 / 2.15 | 56.62 / 51.58 / 50.53 | recheck | 0 |
| whole-sQR-2B | 1 | solver_cpu_s | 5.49 / 5.02 / 4.85 | 9.64 / 8.32 / 8.15 | 1.96 / 3.49 / 3.46 | 3.69 / 3.24 / 3.12 | recheck | 0 |
| whole-sQR-2B | 2 | solver_cpu_s | 10.48 / 9.58 / 9.34 | 20.41 / 17.16 / 16.59 | 1.27 / 3.94 / 2.71 | 6.98 / 6.23 / 6.05 | recheck | 0 |
| whole-sQR-2B | 3 | solver_cpu_s | 17.99 / 16.58 / 16.15 | 34.44 / 28.98 / 28.42 | 1.55 / 4.06 / 2.16 | 12.01 / 10.80 / 10.49 | recheck | 0 |
| whole-sQR-2B | 4 | solver_cpu_s | 25.08 / 22.95 / 22.37 | 48.33 / 41.16 / 39.77 | 1.65 / 3.98 / 2.41 | 16.37 / 14.70 / 14.25 | recheck | 0 |
| whole-sQR-2B | 5 | solver_cpu_s | 37.22 / 34.71 / 33.21 | 71.50 / 62.69 / 60.31 | 2.93 / 4.82 / 2.25 | 25.09 / 23.10 / 21.96 | recheck | 0 |
| whole-sQR-2B | 6 | solver_cpu_s | 48.20 / 45.08 / 43.52 | 89.83 / 78.56 / 75.70 | 2.14 / 2.40 / 1.96 | 33.14 / 30.17 / 29.45 | recheck | 0 |
| whole-sQR-2B | 8 | solver_cpu_s | 65.10 / 61.23 / 58.85 | 125.06 / 109.16 / 104.80 | 1.85 / 2.35 / 2.48 | 41.61 / 38.96 / 37.00 | recheck | 0 |
| whole-sQR-2B | 9 | solver_cpu_s | 87.77 / 82.50 / 80.17 | 161.48 / 140.34 / 137.38 | 1.76 / 2.39 / 2.35 | 56.90 / 52.79 / 51.26 | recheck | 0 |
| whole-sQR-2B | 10 | solver_cpu_s | 97.92 / 92.76 / 90.07 | 183.05 / 159.52 / 155.93 | 2.03 / 2.30 / 2.33 | 63.06 / 59.72 / 57.71 | recheck | 0 |
| whole-fitQR-2A | 1 | solver_cpu_s | 5.42 / 5.02 / 4.94 | 10.08 / 8.58 / 8.47 | 1.43 / 1.61 / 3.40 | 3.64 / 3.26 / 3.20 | follow | 0 |
| whole-fitQR-2A | 2 | solver_cpu_s | 10.55 / 9.59 / 9.33 | 20.58 / 16.91 / 16.74 | 2.67 / 2.49 / 2.48 | 7.07 / 6.22 / 6.05 | follow | 0 |
| whole-fitQR-2A | 3 | solver_cpu_s | 17.99 / 16.81 / 16.15 | 34.41 / 29.29 / 28.76 | 1.81 / 4.18 / 2.27 | 12.00 / 10.97 / 10.50 | follow | 0 |
| whole-fitQR-2A | 4 | solver_cpu_s | 25.07 / 23.23 / 22.34 | 48.30 / 41.47 / 39.84 | 2.57 / 4.59 / 2.27 | 16.43 / 14.90 / 14.23 | follow | 0 |
| whole-fitQR-1A | 8 | elapsed_s solver_s solver_cpu_s | 70.86 / 60.54 / 58.87 | 130.55 / 108.05 / 104.89 | 12.06 / 5.26 / 2.41 | 44.42 / 37.83 / 37.03 | follow | 0 |
| whole-fitQR-1A | 9 | elapsed_s solver_s solver_cpu_s assembly_s | 101.27 / 81.29 / 79.82 | 175.84 / 139.05 / 137.11 | 16.32 / 4.31 / 2.22 | 69.91 / 51.74 / 51.09 | follow | 0 |
| whole-fitQR-1A | 10 | elapsed_s solver_s solver_cpu_s | 100.84 / 90.10 / 89.66 | 185.67 / 157.01 / 155.71 | 5.04 / 2.69 / 2.20 | 65.54 / 57.20 / 57.48 | follow | 0 |
