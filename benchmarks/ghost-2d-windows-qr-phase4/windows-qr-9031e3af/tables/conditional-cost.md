# Cost of a sampled rebuild

[Interpretation](../REBUILD.md) · [Conditional results](../results/replay/conditional_cost.csv) · [All pairs](../results/replay/pairs.csv) · [Validation draws](../results/replay/draws.csv) · [Original natural draws](../results/replay/sources.csv)

Each row consists of four distinct alternating pairs. Both draws are recorded from real runs. Include means the initial sample includes row 2842. Each such timing arm rebuilt HH once. Omit means the row was absent and there was no rebuild. This comparison cannot estimate rebuild rates. All cases use the skew P3 coating at 1 GHz and weighted fitting. Four separate measurements for each arm underlie the two medians. Reported changes are medians of paired changes.

The failure count uses the corresponding instrumented solve and all three gates against identical-mesh LU. Each plain run must reproduce its exact field, variant, recovery path and support attempt count. Solver wall, process wall, process CPU and stage clocks are in seconds. Figures for peak working set and commitment are in MiB.

| Threads | Change | Failing columns | Solver | Change | Range | Wall | CPU | Working set | Commit |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | Ordinary QR, omit → include | 279 → 25 | 10.20 → 18.66 | +83.09% | +82.68% to +84.45% | 11.68 → 20.15 | 11.34 → 19.82 | 454.26 → 454.18 | 491.33 → 491.45 |
| 1 | Support QR, omit → include | 103 → 0 | 10.20 → 18.67 | +83.09% | +82.02% to +85.69% | 11.67 → 20.17 | 11.35 → 19.83 | 454.21 → 455.11 | 491.26 → 492.09 |
| 1 | Direct, omit → include | 103 → 0 | 11.61 → 20.97 | +80.18% | +79.30% to +81.59% | 13.09 → 22.45 | 12.73 → 22.02 | 481.10 → 480.71 | 518.32 → 517.91 |
| 1 | Include, ordinary → support | 25 → 0 | 18.71 → 18.73 | -0.07% | -0.97% to +0.64% | 20.19 → 20.20 | 19.81 → 19.86 | 454.93 → 454.66 | 492.24 → 491.73 |
| 1 | Omit, ordinary → support | 279 → 103 | 10.21 → 10.17 | -0.15% | -0.84% to +0.52% | 11.70 → 11.66 | 11.41 → 11.28 | 454.13 → 454.29 | 491.15 → 491.28 |
| 4 | Ordinary QR, omit → include | 279 → 25 | 7.75 → 12.74 | +64.28% | +64.00% to +64.40% | 9.25 → 14.23 | 14.51 → 24.64 | 462.06 → 460.41 | 880.62 → 849.46 |
| 4 | Support QR, omit → include | 103 → 0 | 7.77 → 12.75 | +64.24% | +62.67% to +64.72% | 9.25 → 14.23 | 14.41 → 25.19 | 461.29 → 460.58 | 848.33 → 864.54 |
| 4 | Direct, omit → include | 103 → 0 | 8.76 → 14.23 | +62.49% | +62.06% to +63.00% | 10.25 → 15.70 | 15.98 → 27.10 | 487.45 → 488.39 | 878.03 → 877.59 |
| 4 | Include, ordinary → support | 25 → 0 | 12.75 → 12.79 | -0.10% | -0.65% to +0.77% | 14.24 → 14.28 | 24.83 → 24.83 | 461.76 → 460.13 | 864.10 → 862.56 |
| 4 | Omit, ordinary → support | 279 → 103 | 7.82 → 7.76 | -0.07% | -1.42% to +1.03% | 9.29 → 9.25 | 14.65 → 14.55 | 460.92 → 460.27 | 863.60 → 846.41 |

## Stages and requested work

The solver stage clocks overlap. Reassembly and refactorization inside the solve can also appear within the angular or linear clock. The observed extra solver seconds compare the two complete arms. Original joint coefficient work is counted once. A new HH assembly adds a separate set of requests. The [assembly traces](../results/replay/assemblies.csv) come from the numerical captures. A dash marks an absent stage.

| Threads | Change | Δ solver | Assembly | Factor | Angular | Linear | Coefficients | Queries | Alerts A / B |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | Ordinary QR, omit → include | 8.48 | 7.11 → 7.11 | 0.77 → 1.18 | 1.00 → 9.44 | 0.30 → 8.69 | 7,755,781 → 21,256,674 | 371 → 837 | 0 / 0 |
| 1 | Support QR, omit → include | 8.47 | 7.10 → 7.11 | 0.77 → 1.18 | 1.00 → 9.47 | 0.31 → 8.73 | 7,755,781 → 21,256,674 | 371 → 837 | 0 / 0 |
| 1 | Direct, omit → include | 9.35 | 7.10 → 7.16 | 0.77 → 1.18 | 2.42 → 11.69 | 2.40 → 11.68 | 7,755,781 → 21,256,674 | 371 → 837 | 0 / 0 |
| 1 | Include, ordinary → support | -0.01 | 7.12 → 7.13 | 1.18 → 1.18 | 9.51 → 9.49 | 8.75 → 8.76 | 21,256,674 → 21,256,674 | 837 → 837 | 0 / 0 |
| 1 | Omit, ordinary → support | -0.02 | 7.12 → 7.08 | 0.77 → 0.77 | 1.00 → 0.99 | 0.30 → 0.32 | 7,755,781 → 7,755,781 | 371 → 371 | 0 / 0 |
| 4 | Ordinary QR, omit → include | 4.98 | 4.97 → 4.96 | 0.83 → 1.23 | 0.70 → 5.68 | 0.24 → 5.19 | 7,755,781 → 21,256,674 | 371 → 837 | 0 / 0 |
| 4 | Support QR, omit → include | 4.99 | 4.98 → 4.97 | 0.83 → 1.23 | 0.71 → 5.68 | 0.26 → 5.21 | 7,755,781 → 21,256,674 | 371 → 837 | 0 / 0 |
| 4 | Direct, omit → include | 5.47 | 4.97 → 4.97 | 0.83 → 1.23 | 1.70 → 7.15 | 1.67 → 7.12 | 7,755,781 → 21,256,674 | 371 → 837 | 0 / 0 |
| 4 | Include, ordinary → support | -0.01 | 4.97 → 4.99 | 1.23 → 1.24 | 5.69 → 5.70 | 5.20 → 5.23 | 21,256,674 → 21,256,674 | 837 → 837 | 0 / 0 |
| 4 | Omit, ordinary → support | -0.01 | 5.01 → 4.96 | 0.83 → 0.84 | 0.71 → 0.72 | 0.24 → 0.26 | 7,755,781 → 7,755,781 | 371 → 371 | 0 / 1 |
