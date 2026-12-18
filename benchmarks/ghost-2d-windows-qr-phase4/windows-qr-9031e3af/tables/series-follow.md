# Airfoil from 1 through 10 GHz in a single process · four-thread fit follow-up

[Report](../README.md) · [Fresh single-frequency trials](timing.md) · [Each frequency](../results/series/follow/steps.csv) · [Pair deltas](../results/series/follow/frequency_pairs.csv) · [All metrics](../results/series/follow/by_frequency.csv)

Each arm starts a fresh process and makes ten calls in increasing frequency order at four threads. Each contrast has its own four alternating pairs. Each call solves 361 angles for VV and HH. Solver time excludes process setup. Table entries are separate medians, with the percent change computed from matched ratios. A win means a lower candidate time. CPU and elapsed time are in seconds. Memory is in MiB. The first four pairs repeat the fixed-support fit comparison without other contrasts in between. The next four hold ordinary QR fixed. The original interleaved pairs remain separate.

## Complete process

| A → B | Wall | Change | Wins | Solver | Change | CPU | Peak working set | Peak commit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| s-auto → w-auto | 435.20 → 439.55 | +0.88% | 1 / 4 | 432.75 → 437.12 | +0.88% | 756.26 → 760.41 | 2,918.18 → 3,010.58 | 3,327.57 → 3,415.18 |
| s-qr → w-qr | 411.55 → 415.39 | +0.81% | 1 / 4 | 409.19 → 413.03 | +0.82% | 719.29 → 725.70 | 2,919.54 → 3,011.70 | 3,328.90 → 3,416.09 |

## Within each process

Assembly, factorization and the complete angular stage are inclusive. The last memory value is the running process peak through that frequency. Retry counts describe all columns in discarded batches. Cumulative peaks are distinct from the per-frequency peaks of independent fresh processes. A timing win here compares the solver calls. See the CSV for inverse sizes, ranks, projection, excitation and coefficient counts.

### s-auto → w-auto

| GHz | Unknowns | Solver | Change | Range | Wins | Solver CPU | Assembly | Factor | RHS | Retry columns | Peak so far |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2,940 | 4.88 → 4.79 | -2.08% | -2.67% to -0.80% | 4 / 4 | 8.31 → 7.94 | 3.14 → 3.04 | 0.40 → 0.40 | 0.47 → 0.47 | 0 → 0 | 325.29 → 327.36 |
| 2 | 5,730 | 9.35 → 9.78 | +4.57% | +4.23% to +4.92% | 0 / 4 | 16.68 → 17.26 | 6.00 → 6.39 | 1.02 → 1.02 | 1.18 → 1.19 | 0 → 0 | 583.15 → 591.78 |
| 3 | 8,608 | 16.23 → 17.10 | +5.37% | +4.77% to +5.91% | 0 / 4 | 28.68 → 29.68 | 10.46 → 11.28 | 1.81 → 1.82 | 1.97 → 1.98 | 0 → 0 | 841.04 → 862.48 |
| 4 | 11,392 | 22.50 → 23.43 | +4.23% | +3.47% to +5.03% | 0 / 4 | 40.45 → 42.77 | 14.25 → 15.07 | 2.42 → 2.43 | 2.91 → 2.92 | 0 → 0 | 1,166.30 → 1,194.42 |
| 5 | 14,282 | 33.38 → 32.40 | -2.95% | -3.15% to -2.60% | 4 / 4 | 60.27 → 57.41 | 21.96 → 21.04 | 3.31 → 3.31 | 4.07 → 4.05 | 0 → 0 | 1,424.39 → 1,417.98 |
| 6 | 17,060 | 43.44 → 43.70 | +0.43% | +0.21% to +0.82% | 0 / 4 | 75.52 → 75.60 | 29.17 → 28.44 | 4.07 → 4.24 | 5.10 → 5.37 | 0 → 0 | 1,669.79 → 1,984.62 |
| 7 | 19,946 | 51.10 → 51.93 | +1.64% | +1.30% to +1.97% | 0 / 4 | 90.02 → 91.64 | 33.18 → 33.65 | 4.90 → 4.94 | 6.43 → 6.50 | 0 → 0 | 2,032.04 → 2,085.65 |
| 8 | 22,730 | 65.25 → 65.22 | +0.10% | -0.36% to +0.31% | 2 / 4 | 115.20 → 114.97 | 37.15 → 36.88 | 5.60 → 5.60 | 13.84 → 13.93 | 256 → 256 | 2,340.89 → 2,386.53 |
| 9 | 25,612 | 87.24 → 87.86 | +0.91% | -1.81% to +1.43% | 1 / 4 | 149.38 → 150.02 | 50.84 → 51.69 | 7.32 → 7.25 | 17.26 → 17.17 | 256 → 256 | 2,682.46 → 2,748.58 |
| 10 | 28,402 | 99.28 → 100.40 | +1.05% | -1.48% to +3.48% | 1 / 4 | 169.87 → 171.77 | 58.47 → 58.42 | 7.82 → 7.75 | 19.87 → 20.06 | 256 → 256 | 2,918.18 → 3,010.58 |

### s-qr → w-qr

| GHz | Unknowns | Solver | Change | Range | Wins | Solver CPU | Assembly | Factor | RHS | Retry columns | Peak so far |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2,940 | 4.94 → 4.77 | -3.26% | -5.91% to -2.58% | 4 / 4 | 8.47 → 8.12 | 3.20 → 3.02 | 0.40 → 0.40 | 0.47 → 0.47 | 0 → 0 | 323.90 → 326.42 |
| 2 | 5,730 | 9.33 → 9.70 | +3.84% | +0.27% to +4.27% | 0 / 4 | 16.74 → 17.23 | 6.05 → 6.39 | 1.02 → 1.03 | 1.12 → 1.13 | 0 → 0 | 584.33 → 592.43 |
| 3 | 8,608 | 16.15 → 17.05 | +5.46% | +0.73% to +5.93% | 0 / 4 | 28.76 → 29.76 | 10.50 → 11.34 | 1.82 → 1.82 | 1.86 → 1.87 | 0 → 0 | 843.59 → 864.37 |
| 4 | 11,392 | 22.34 → 23.28 | +4.17% | +0.21% to +5.05% | 0 / 4 | 39.84 → 42.70 | 14.23 → 15.07 | 2.43 → 2.43 | 2.76 → 2.77 | 0 → 0 | 1,165.65 → 1,191.76 |
| 5 | 14,282 | 33.11 → 32.15 | -2.76% | -7.56% to -2.07% | 4 / 4 | 59.36 → 57.18 | 21.86 → 21.00 | 3.33 → 3.30 | 3.88 → 3.86 | 0 → 0 | 1,424.64 → 1,417.31 |
| 6 | 17,060 | 43.40 → 43.35 | +0.04% | -4.61% to +0.07% | 1 / 4 | 76.19 → 75.91 | 29.33 → 28.35 | 4.08 → 4.25 | 4.89 → 5.12 | 0 → 0 | 1,669.23 → 1,983.99 |
| 7 | 19,946 | 51.48 → 51.75 | +0.28% | -4.82% to +1.29% | 2 / 4 | 90.40 → 91.45 | 33.75 → 33.66 | 4.91 → 4.94 | 6.22 → 6.29 | 0 → 0 | 2,034.19 → 2,085.46 |
| 8 | 22,730 | 58.87 → 58.84 | -0.46% | -0.81% to +0.93% | 3 / 4 | 104.89 → 105.33 | 37.03 → 36.87 | 5.60 → 5.61 | 7.61 → 7.62 | 0 → 0 | 2,341.20 → 2,391.76 |
| 9 | 25,612 | 79.82 → 79.91 | +0.42% | -0.12% to +1.21% | 1 / 4 | 137.11 → 138.27 | 51.09 → 51.28 | 7.17 → 7.17 | 9.79 → 9.83 | 0 → 0 | 2,684.04 → 2,749.13 |
| 10 | 28,402 | 89.66 → 92.06 | +2.86% | +1.96% to +3.78% | 0 / 4 | 155.71 → 158.16 | 57.48 → 58.24 | 7.79 → 7.82 | 11.53 → 11.85 | 0 → 0 | 2,919.54 → 3,011.70 |
