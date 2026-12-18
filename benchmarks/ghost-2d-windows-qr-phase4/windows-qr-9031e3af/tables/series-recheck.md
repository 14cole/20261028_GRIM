# Airfoil from 1 through 10 GHz in a single process · four-thread QR repeats

[Report](../README.md) · [Fresh single-frequency trials](timing.md) · [Each frequency](../results/series/recheck/steps.csv) · [Pair deltas](../results/series/recheck/frequency_pairs.csv) · [All metrics](../results/series/recheck/by_frequency.csv)

Each arm starts a fresh process and makes ten calls in increasing frequency order at four threads. Each contrast has its own four alternating pairs. Each call solves 361 angles for VV and HH. Solver time excludes process setup. Table entries are separate medians, with the percent change computed from matched ratios. A win means a lower candidate time. CPU and elapsed time are in seconds. Memory is in MiB. These pairs repeat both fixed-fit QR comparisons after the original stage and CPU alerts. They are reported independently of the first measurements.

## Complete process

| A → B | Wall | Change | Wins | Solver | Change | CPU | Peak working set | Peak commit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| s-auto → s-qr | 433.38 → 412.08 | -4.82% | 4 / 4 | 430.98 → 409.69 | -4.84% | 753.22 → 719.41 | 2,921.46 → 2,917.87 | 3,331.10 → 3,326.88 |
| w-auto → w-qr | 440.50 → 417.24 | -5.34% | 4 / 4 | 438.06 → 414.84 | -5.35% | 762.44 → 727.60 | 3,011.04 → 3,014.13 | 3,415.47 → 3,418.98 |

## Within each process

Assembly, factorization and the complete angular stage are inclusive. The last memory value is the running process peak through that frequency. Retry counts describe all columns in discarded batches. Cumulative peaks are distinct from the per-frequency peaks of independent fresh processes. A timing win here compares the solver calls. See the CSV for inverse sizes, ranks, projection, excitation and coefficient counts.

### s-auto → s-qr

| GHz | Unknowns | Solver | Change | Range | Wins | Solver CPU | Assembly | Factor | RHS | Retry columns | Peak so far |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2,940 | 4.87 → 4.85 | -0.54% | -1.13% to +0.83% | 3 / 4 | 8.46 → 8.15 | 3.13 → 3.12 | 0.40 → 0.40 | 0.48 → 0.47 | 0 → 0 | 323.38 → 323.71 |
| 2 | 5,730 | 9.38 → 9.34 | -0.47% | -1.01% to -0.26% | 4 / 4 | 16.51 → 16.59 | 6.03 → 6.05 | 1.02 → 1.02 | 1.19 → 1.12 | 0 → 0 | 584.62 → 584.72 |
| 3 | 8,608 | 16.25 → 16.15 | -0.61% | -0.97% to +0.46% | 3 / 4 | 28.91 → 28.42 | 10.48 → 10.49 | 1.81 → 1.81 | 1.96 → 1.86 | 0 → 0 | 844.74 → 844.08 |
| 4 | 11,392 | 22.60 → 22.37 | -1.06% | -1.29% to -0.75% | 4 / 4 | 39.98 → 39.77 | 14.32 → 14.25 | 2.42 → 2.42 | 2.92 → 2.76 | 0 → 0 | 1,165.95 → 1,166.52 |
| 5 | 14,282 | 33.20 → 33.21 | -0.25% | -0.45% to +0.18% | 3 / 4 | 59.89 → 60.31 | 21.78 → 21.96 | 3.32 → 3.32 | 4.08 → 3.89 | 0 → 0 | 1,425.41 → 1,425.80 |
| 6 | 17,060 | 43.48 → 43.52 | -0.15% | -0.31% to +0.31% | 3 / 4 | 75.84 → 75.70 | 29.14 → 29.45 | 4.07 → 4.08 | 5.12 → 4.89 | 0 → 0 | 1,669.35 → 1,667.50 |
| 7 | 19,946 | 51.31 → 51.35 | +0.16% | -1.25% to +0.55% | 2 / 4 | 90.78 → 90.68 | 33.38 → 33.62 | 4.91 → 4.91 | 6.43 → 6.22 | 0 → 0 | 2,034.01 → 2,032.19 |
| 8 | 22,730 | 65.08 → 58.85 | -9.55% | -10.50% to -8.81% | 4 / 4 | 114.95 → 104.80 | 36.92 → 37.00 | 5.61 → 5.57 | 13.91 → 7.64 | 256 → 0 | 2,341.64 → 2,339.92 |
| 9 | 25,612 | 86.68 → 80.17 | -7.44% | -8.10% to -6.47% | 4 / 4 | 147.74 → 137.38 | 50.53 → 51.26 | 7.18 → 7.19 | 17.18 → 9.98 | 256 → 0 | 2,684.59 → 2,682.78 |
| 10 | 28,402 | 98.12 → 90.07 | -8.33% | -8.89% to -6.71% | 4 / 4 | 168.66 → 155.93 | 57.67 → 57.71 | 7.78 → 7.79 | 19.72 → 11.63 | 256 → 0 | 2,921.46 → 2,917.87 |

### w-auto → w-qr

| GHz | Unknowns | Solver | Change | Range | Wins | Solver CPU | Assembly | Factor | RHS | Retry columns | Peak so far |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2,940 | 4.81 → 4.79 | -0.66% | -3.37% to +0.49% | 2 / 4 | 8.09 → 8.09 | 3.05 → 3.04 | 0.40 → 0.40 | 0.48 → 0.47 | 0 → 0 | 325.84 → 326.04 |
| 2 | 5,730 | 9.76 → 9.73 | -0.29% | -4.64% to -0.06% | 4 / 4 | 17.11 → 17.16 | 6.37 → 6.42 | 1.03 → 1.03 | 1.20 → 1.12 | 0 → 0 | 592.38 → 591.86 |
| 3 | 8,608 | 17.17 → 16.98 | -0.95% | -5.51% to -0.39% | 4 / 4 | 30.12 → 29.50 | 11.36 → 11.26 | 1.82 → 1.83 | 1.98 → 1.88 | 0 → 0 | 863.39 → 863.04 |
| 4 | 11,392 | 23.48 → 23.29 | -1.03% | -4.91% to -0.10% | 4 / 4 | 42.85 → 42.00 | 15.13 → 15.09 | 2.44 → 2.43 | 2.92 → 2.76 | 0 → 0 | 1,193.77 → 1,193.32 |
| 5 | 14,282 | 32.50 → 32.37 | -0.82% | -5.77% to +0.25% | 3 / 4 | 57.83 → 57.62 | 21.13 → 21.15 | 3.31 → 3.31 | 4.05 → 3.88 | 0 → 0 | 1,415.18 → 1,415.94 |
| 6 | 17,060 | 43.78 → 43.63 | -0.35% | -1.59% to +0.49% | 2 / 4 | 76.85 → 75.90 | 28.46 → 28.58 | 4.26 → 4.24 | 5.39 → 5.15 | 0 → 0 | 1,983.24 → 1,984.21 |
| 7 | 19,946 | 51.76 → 52.11 | +0.77% | -0.42% to +1.18% | 1 / 4 | 91.20 → 92.23 | 33.43 → 34.01 | 4.93 → 4.95 | 6.52 → 6.29 | 0 → 0 | 2,083.87 → 2,086.39 |
| 8 | 22,730 | 65.59 → 59.15 | -9.51% | -10.01% to -9.38% | 4 / 4 | 115.37 → 105.91 | 36.97 → 37.03 | 5.63 → 5.63 | 14.09 → 7.68 | 256 → 0 | 2,387.08 → 2,387.58 |
| 9 | 25,612 | 87.35 → 80.53 | -7.81% | -7.91% to -7.71% | 4 / 4 | 149.75 → 138.89 | 51.16 → 51.76 | 7.21 → 7.14 | 17.41 → 9.96 | 256 → 0 | 2,748.13 → 2,751.00 |
| 10 | 28,402 | 99.91 → 92.11 | -7.66% | -11.57% to -7.40% | 4 / 4 | 170.87 → 158.23 | 57.86 → 58.41 | 7.79 → 7.83 | 20.07 → 11.85 | 256 → 0 | 3,011.04 → 3,014.13 |
