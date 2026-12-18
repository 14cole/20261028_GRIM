# Timing observations requiring review

[Report](../README.md) · [Every timing deviation](../results/review/timing.csv.gz) · [Sample events](../results/events/intervals.csv) · [Selection method](../DATA.md)

Each reference median is for the same contrast, arm, thread budget and, where applicable, frequency. A step belongs to a whole-process run, so the counts are not independent. All measurements stay in the paired estimates. Changes are relative to each arm's own median. A negative change means lower time or memory.

The largest stage is the largest absolute change in seconds among the recorded assembly, factorization, angular, condition, excitation and projection times. Overlap between stage clocks and operating-system effects prevent assigning a causal delay to a single component. The duration is full process time, or the step clock for frequency rows. The CPU time of a step covers only its solver call.

| Scope | Records | Flagged | Distinct processes flagged |
|---|---:|---:|---:|
| isolated | 2288 | 26 | 26 |
| series | 104 | 2 | 2 |
| step | 1040 | 36 | 8 |

## Individual events

| Process | Scope | GHz | Reasons | Duration | Solver | CPU | Largest stage | Shift (s) |
|---|---|---:|---|---:|---:|---:|---|---:|
| T20-main1-cost-r07B | isolated | — | wall_s | +27.84% | +9.42% | +1.18% | assembly_s | +0.079 |
| T26-air8t4-sQR-r02B | isolated | — | wall_s solver_s cpu_s | +12.03% | +11.70% | +13.49% | assembly_s | +7.586 |
| T26-air10t4-default-r04B | isolated | — | wall_s solver_s cpu_s | +15.50% | +15.69% | +17.26% | assembly_s | +12.240 |
| T27-air1t4-sQR-r02B | isolated | — | other_pct | +16.11% | +13.31% | +20.76% | assembly_s | +0.610 |
| T27-air3t4-default-r01A | isolated | — | factor_s other_pct | +5.19% | +6.46% | +0.04% | factor_s | +0.493 |
| T27-air3t4-default-r02A | isolated | — | cpu_s | -14.14% | -14.11% | -13.10% | assembly_s | -2.431 |
| T27-air4t4-default-r02A | isolated | — | cpu_s | -9.27% | -9.34% | -11.39% | assembly_s | -1.568 |
| T27-air7t4-default-r04A | isolated | — | wall_s solver_s cpu_s | +17.42% | +17.45% | +17.10% | assembly_s | +6.174 |
| T27-air7t4-default-r04B | isolated | — | wall_s solver_s cpu_s | +18.05% | +18.20% | +20.32% | assembly_s | +6.507 |
| T27-air1t4-default-r02A | isolated | — | angular_s other_pct | +20.43% | +22.56% | +22.08% | assembly_s | +0.770 |
| T27-air1t4-default-r04B | isolated | — | wall_s solver_s cpu_s | +16.88% | +17.64% | +19.54% | assembly_s | +0.653 |
| T28-main4-offDisable-r04B | isolated | — | wall_s solver_s cpu_s | +14.35% | +16.25% | +14.32% | assembly_s | +1.309 |
| T28-main4-tEnable-r04A | isolated | — | wall_s solver_s cpu_s | +13.54% | +13.98% | +15.57% | assembly_s | +2.200 |
| T28-main4-tEnable-r04B | isolated | — | wall_s solver_s cpu_s | +12.91% | +14.12% | +10.78% | assembly_s | +1.677 |
| T28-main4-sNoRHS-r04A | isolated | — | wall_s solver_s cpu_s assembly_s | +19.58% | +20.75% | +23.30% | assembly_s | +1.916 |
| T28-main4-sNoRHS-r03B | isolated | — | wall_s solver_s cpu_s | +11.33% | +13.00% | +12.06% | assembly_s | +1.346 |
| T28-main4-wNoRHS-r02B | isolated | — | wall_s solver_s cpu_s assembly_s | +21.11% | +21.83% | +22.51% | assembly_s | +1.979 |
| T29-air9t4-sDisable-r04B | isolated | — | wall_s solver_s cpu_s | -14.21% | -14.15% | -16.02% | assembly_s | -9.181 |
| T32-coatHighP2-wQR-r03A | isolated | — | wall_s solver_s cpu_s angular_s | +18.32% | +24.13% | +17.13% | assembly_s | +0.605 |
| T32-coatHighP2-wRhs-r01B | isolated | — | wall_s solver_s cpu_s other_pct | +19.68% | +19.63% | +17.30% | assembly_s | +0.446 |
| T32-coatHighP2-fitQR-r02B | isolated | — | wall_s solver_s cpu_s assembly_s | +19.97% | +24.88% | +20.41% | assembly_s | +0.802 |
| T32-coatSkewP3-fitQR-r02A | isolated | — | wall_s solver_s cpu_s assembly_s | +26.00% | +27.21% | +28.83% | assembly_s | +1.666 |
| T32-coatSkewP3-fitQR-r02B | isolated | — | wall_s solver_s cpu_s | +18.36% | +20.55% | +17.30% | assembly_s | +1.263 |
| T32-coatSkewP3-wQR-r03A | isolated | — | wall_s solver_s cpu_s angular_s factor_s field_hash | +50.02% | +58.93% | +61.63% | angular_s | +4.940 |
| T32-coatSkewP3-wQR-r01B | isolated | — | wall_s solver_s cpu_s | +15.17% | +15.42% | +14.03% | assembly_s | +1.113 |
| T32-coatSkewP3-default-r02A | isolated | — | wall_s solver_s cpu_s assembly_s other_pct | +21.21% | +24.02% | +17.74% | assembly_s | +1.444 |
| whole-sQR-2B | series | — | cpu_s | +6.23% | +6.29% | +14.62% | assembly_s | +20.482 |
| whole-fitQR-3A | series | — | flat_s max_sample_gap_s | -0.39% | -0.39% | -2.29% | assembly_s | -3.487 |
| whole-wQR-1A | step | 2 | elapsed_s solver_s angular_s assembly_s factor_s | +41.13% | +41.37% | +26.93% | assembly_s | +2.989 |
| whole-wQR-1A | step | 3 | elapsed_s solver_s assembly_s factor_s | +43.23% | +43.17% | +32.25% | assembly_s | +6.520 |
| whole-wQR-2A | step | 4 | solver_cpu_s | +9.07% | +9.12% | +21.33% | assembly_s | +1.777 |
| whole-wQR-2A | step | 5 | solver_cpu_s | +8.00% | +8.01% | +15.62% | assembly_s | +2.166 |
| whole-wQR-2A | step | 6 | solver_cpu_s | +6.87% | +6.90% | +15.48% | assembly_s | +2.445 |
| whole-wQR-2A | step | 8 | solver_cpu_s | +7.15% | +7.17% | +17.18% | assembly_s | +3.341 |
| whole-wQR-2A | step | 9 | solver_cpu_s | +5.67% | +5.68% | +14.07% | assembly_s | +3.406 |
| whole-wQR-2A | step | 10 | solver_cpu_s | +5.27% | +5.28% | +13.56% | assembly_s | +3.817 |
| whole-wQR-2B | step | 1 | solver_cpu_s | +4.88% | +5.50% | +16.96% | assembly_s | +0.316 |
| whole-wQR-2B | step | 2 | solver_cpu_s | +9.64% | +9.78% | +18.78% | assembly_s | +0.801 |
| whole-wQR-2B | step | 3 | solver_cpu_s | +7.73% | +7.80% | +16.93% | assembly_s | +1.094 |
| whole-wQR-2B | step | 8 | solver_cpu_s | +4.85% | +4.86% | +15.09% | assembly_s | +2.021 |
| whole-wQR-2B | step | 9 | solver_cpu_s | +5.93% | +5.94% | +15.10% | assembly_s | +3.470 |
| whole-wQR-2B | step | 10 | solver_cpu_s | +6.07% | +6.08% | +15.40% | assembly_s | +4.056 |
| whole-sQR-2A | step | 1 | solver_cpu_s | +6.52% | +6.81% | +16.71% | assembly_s | +0.331 |
| whole-sQR-2A | step | 2 | solver_cpu_s | +6.44% | +6.55% | +16.61% | assembly_s | +0.571 |
| whole-sQR-2A | step | 3 | solver_cpu_s | +8.99% | +9.05% | +18.38% | assembly_s | +1.277 |
| whole-sQR-2A | step | 4 | solver_cpu_s | +7.98% | +8.02% | +16.43% | assembly_s | +1.645 |
| whole-sQR-1A | step | 6 | angular_s factor_s | +16.67% | +16.70% | +9.04% | angular_s | +2.766 |
| whole-sQR-2A | step | 9 | solver_cpu_s | +8.69% | +8.70% | +17.68% | assembly_s | +5.034 |
| whole-sQR-2B | step | 1 | solver_cpu_s | +8.84% | +9.27% | +15.87% | assembly_s | +0.448 |
| whole-sQR-2B | step | 2 | solver_cpu_s | +9.30% | +9.42% | +18.94% | assembly_s | +0.751 |
| whole-sQR-2B | step | 3 | solver_cpu_s | +8.45% | +8.50% | +18.85% | assembly_s | +1.214 |
| whole-sQR-2B | step | 4 | solver_cpu_s | +9.23% | +9.28% | +17.43% | assembly_s | +1.673 |
| whole-sQR-2B | step | 5 | solver_cpu_s | +7.19% | +7.22% | +14.06% | assembly_s | +1.993 |
| whole-sQR-2B | step | 6 | solver_cpu_s | +6.89% | +6.91% | +14.34% | assembly_s | +2.964 |
| whole-sQR-2B | step | 8 | solver_cpu_s | +6.29% | +6.31% | +14.56% | assembly_s | +2.643 |
| whole-sQR-2B | step | 9 | solver_cpu_s | +6.39% | +6.39% | +15.07% | assembly_s | +4.110 |
| whole-sQR-2B | step | 10 | solver_cpu_s | +5.55% | +5.56% | +14.75% | assembly_s | +3.341 |
| whole-fitQR-2A | step | 1 | solver_cpu_s | +7.65% | +7.99% | +17.49% | assembly_s | +0.381 |
| whole-fitQR-2A | step | 2 | solver_cpu_s | +9.92% | +10.05% | +21.66% | assembly_s | +0.850 |
| whole-fitQR-2A | step | 3 | solver_cpu_s | +7.00% | +7.04% | +17.47% | assembly_s | +1.022 |
| whole-fitQR-2A | step | 4 | solver_cpu_s | +7.89% | +7.93% | +16.47% | assembly_s | +1.533 |
| whole-fitQR-1A | step | 8 | elapsed_s solver_s solver_cpu_s | +17.03% | +17.05% | +20.82% | assembly_s | +6.590 |
| whole-fitQR-1A | step | 9 | elapsed_s solver_s solver_cpu_s assembly_s | +24.60% | +24.58% | +26.46% | assembly_s | +18.173 |
| whole-fitQR-1A | step | 10 | elapsed_s solver_s solver_cpu_s | +11.91% | +11.92% | +18.26% | assembly_s | +8.345 |
