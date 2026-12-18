# Operator changes with recorded validation draws

[Analysis](../REBUILD.md) · [All numerical results](../results/replay/accuracy.csv) · [Every batch](../results/replay/version_path.csv) · [All sample checks](../results/replay/traces.csv)

Each line covers one VV and HH sweep. A run name starting with R specifies whether the initial draw included row 2842 and the requested thread count. L tests a delayed change on that same inclusion draw. The integer following grid, reverse or rotate gives the thread count. The integer after w is the requested batch width. Zero-based positions refer to request order. A local index in a basis solve is a basis vector. It has no incident angle. Cleared and failed controller checks are distinct from the independent dense results.

Retry is the number of angular columns retried in full batches, excluding the operator's own recursive inverse solve. Direct agreement is reported only for the batch containing the change, when the direct control ended at the same tolerance. An accepted compressed solution is normally different from direct even when both pass. Counts are P / E / F misses out of 361 in the indicated polarization.

| Run | Trigger pol and start | Trigger width and local index | Previous basis | Rejected row | Max sample error | Retry | Direct agreement | VV misses | HH misses |
|---|---|---|---:|---:|---:|---:|---|---:|---:|
| Romit4-w-auto | — | — | — | — | — | 0 | — | 0 / 0 / 0 | 103 / 266 / 0 |
| Romit4-w-qr | — | — | — | — | — | 0 | — | 0 / 0 / 0 | 103 / 0 / 0 |
| Romit4-w-off | — | — | — | — | — | 0 | — | 0 / 0 / 0 | 103 / 0 / 0 |
| Romit4-w-idle | — | — | — | — | — | 0 | — | 0 / 0 / 0 | 103 / 266 / 0 |
| Romit4-t-qr | — | — | — | — | — | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Romit4-s-qr | — | — | — | — | — | 0 | — | 0 / 361 / 0 | 0 / 361 / 0 |
| Rinclude4-w-auto | HH 0 | 31 / 4 | 0 | 2842 | 1.06726e-12 | 0 | Different | 0 / 0 / 0 | 0 / 25 / 0 |
| Rinclude4-w-qr | HH 0 | 30 / 4 | 0 | 2842 | 1.06727e-12 | 0 | Different | 0 / 0 / 0 | 0 / 0 / 0 |
| Rinclude4-w-off | HH 0 | 256 / 206 | — | 2842 | 1.19239e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Rinclude4-w-idle | HH 0 | 31 / 4 | 0 | 2842 | 1.06726e-12 | 0 | Different | 0 / 0 / 0 | 0 / 25 / 0 |
| Rinclude4-t-qr | — | — | — | — | — | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Rinclude4-s-qr | — | — | — | — | — | 0 | — | 0 / 361 / 0 | 0 / 361 / 0 |
| Romit1-w-auto | — | — | — | — | — | 0 | — | 0 / 0 / 0 | 103 / 266 / 0 |
| Romit1-w-qr | — | — | — | — | — | 0 | — | 0 / 0 / 0 | 103 / 0 / 0 |
| Romit1-w-off | — | — | — | — | — | 0 | — | 0 / 0 / 0 | 103 / 0 / 0 |
| Romit1-w-idle | — | — | — | — | — | 0 | — | 0 / 0 / 0 | 103 / 266 / 0 |
| Romit1-t-qr | — | — | — | — | — | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Romit1-s-qr | — | — | — | — | — | 0 | — | 0 / 361 / 0 | 0 / 361 / 0 |
| Rinclude1-w-auto | HH 0 | 31 / 4 | 0 | 2842 | 1.06726e-12 | 0 | Different | 0 / 0 / 0 | 0 / 25 / 0 |
| Rinclude1-w-qr | HH 0 | 30 / 4 | 0 | 2842 | 1.06727e-12 | 0 | Different | 0 / 0 / 0 | 0 / 0 / 0 |
| Rinclude1-w-off | HH 0 | 256 / 206 | — | 2842 | 1.19239e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Rinclude1-w-idle | HH 0 | 31 / 4 | 0 | 2842 | 1.06726e-12 | 0 | Different | 0 / 0 / 0 | 0 / 25 / 0 |
| Rinclude1-t-qr | — | — | — | — | — | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Rinclude1-s-qr | — | — | — | — | — | 0 | — | 0 / 361 / 0 | 0 / 361 / 0 |
| Lgrid4w128-w-auto | HH 0 | 22 / 12 | 0 | 2842 | 1.11876e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Lgrid4w128-w-qr | HH 0 | 22 / 12 | 0 | 2842 | 1.11877e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Lgrid4w128-w-off | HH 128 | 128 / 78 | — | 2842 | 1.19239e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Lreverse4w128-w-auto | HH 0 | 22 / 1 | 0 | 2842 | 1.16739e-12 | 0 | — | 0 / 0 / 0 | 0 / 4 / 0 |
| Lreverse4w128-w-qr | HH 0 | 22 / 1 | 0 | 2842 | 1.16739e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Lreverse4w128-w-off | HH 128 | 128 / 26 | — | 2842 | 1.19239e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Lgrid1w128-w-auto | HH 0 | 22 / 12 | 0 | 2842 | 1.11876e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Lgrid1w128-w-qr | HH 0 | 22 / 12 | 0 | 2842 | 1.11877e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Lgrid1w128-w-off | HH 128 | 128 / 78 | — | 2842 | 1.19239e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Lgrid4w64-w-auto | HH 0 | 17 / 10 | 0 | 2842 | 1.18455e-12 | 0 | — | 0 / 0 / 0 | 0 / 8 / 0 |
| Lgrid4w64-w-qr | HH 0 | 17 / 10 | 0 | 2842 | 1.18457e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Lgrid4w64-w-off | HH 128 | 64 / 63 | — | 2842 | 1.18147e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Lgrid4w32-w-auto | HH 96 | 13 / 7 | 0 | 2842 | 1.09308e-12 | 0 | — | 0 / 0 / 0 | 0 / 59 / 0 |
| Lgrid4w32-w-qr | HH 0 | 13 / 12 | 0 | 2842 | 1.03272e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Lgrid4w32-w-off | HH 128 | 32 / 31 | — | 2842 | 1.10335e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Lrotate4w128-w-auto | HH 0 | 22 / 2 | 0 | 2842 | 1.19092e-12 | 0 | Different | 0 / 0 / 0 | 0 / 2 / 0 |
| Lrotate4w128-w-qr | HH 0 | 22 / 2 | 0 | 2842 | 1.19094e-12 | 0 | Different | 0 / 0 / 0 | 0 / 0 / 0 |
| Lrotate4w128-w-off | HH 0 | 128 / 101 | — | 2842 | 1.19239e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Lgrid4w34-w-auto | HH 102 | 34 / 33 | 26 | 2842 | 1.02186e-12 | 34 | Identical | 0 / 0 / 0 | 0 / 72 / 0 |
| Lgrid4w34-w-qr | HH 0 | 13 / 10 | 0 | 2842 | 1.04809e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Lgrid4w34-w-off | HH 102 | 34 / 33 | — | 2842 | 1.02186e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Lgrid4w36-w-auto | HH 108 | 36 / 35 | 27 | 2842 | 1.05006e-12 | 36 | Identical | 0 / 0 / 0 | 0 / 71 / 0 |
| Lgrid4w36-w-qr | HH 0 | 14 / 10 | 0 | 2842 | 1.06339e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Lgrid4w36-w-off | HH 108 | 36 / 35 | — | 2842 | 1.05006e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Lgrid4w38-w-auto | HH 114 | 38 / 37 | 29 | 2842 | 1.07733e-12 | 38 | Identical | 0 / 0 / 0 | 0 / 13 / 0 |
| Lgrid4w38-w-qr | HH 0 | 14 / 10 | 0 | 2842 | 1.07495e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Lgrid4w38-w-off | HH 114 | 38 / 37 | — | 2842 | 1.07733e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Lgrid4w40-w-auto | HH 0 | 14 / 5 | 0 | 2842 | 1.02106e-12 | 0 | — | 0 / 0 / 0 | 0 / 6 / 0 |
| Lgrid4w40-w-qr | HH 0 | 14 / 10 | 0 | 2842 | 1.08941e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Lgrid4w40-w-off | HH 120 | 40 / 39 | — | 2842 | 1.10335e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Lgrid4w44-w-auto | HH 0 | 15 / 5 | 0 | 2842 | 1.06438e-12 | 0 | — | 0 / 0 / 0 | 0 / 8 / 0 |
| Lgrid4w44-w-qr | HH 0 | 15 / 10 | 0 | 2842 | 1.11038e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Lgrid4w44-w-off | HH 88 | 44 / 43 | — | 2842 | 1.00739e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Lgrid4w48-w-auto | HH 0 | 15 / 5 | 0 | 2842 | 1.09791e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Lgrid4w48-w-qr | HH 0 | 15 / 10 | 0 | 2842 | 1.1339e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Lgrid4w48-w-off | HH 96 | 48 / 47 | — | 2842 | 1.05006e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Lgrid4w56-w-auto | HH 0 | 16 / 10 | 0 | 2842 | 1.16445e-12 | 0 | — | 0 / 0 / 0 | 0 / 11 / 0 |
| Lgrid4w56-w-qr | HH 0 | 16 / 10 | 0 | 2842 | 1.16445e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Lgrid4w56-w-off | HH 112 | 56 / 55 | — | 2842 | 1.1276e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Lgrid4w96-w-auto | HH 0 | 19 / 2 | 0 | 2842 | 1.04551e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Lgrid4w96-w-qr | HH 0 | 19 / 17 | 0 | 2842 | 1.10817e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Lgrid4w96-w-off | HH 96 | 96 / 95 | — | 2842 | 1.18147e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Loffset4w36-w-auto | HH 108 | 36 / 35 | 28 | 2842 | 1.05137e-12 | 36 | Identical | 0 / 0 / 0 | 0 / 62 / 0 |
| Loffset4w36-w-qr | HH 0 | 14 / 10 | 0 | 2842 | 1.06863e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Loffset4w36-w-off | HH 108 | 36 / 35 | — | 2842 | 1.05137e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Lreverse4w40-w-auto | HH 0 | 14 / 7 | 0 | 2842 | 1.1104e-12 | 0 | — | 0 / 0 / 0 | 0 / 2 / 0 |
| Lreverse4w40-w-qr | HH 0 | 14 / 7 | 0 | 2842 | 1.1104e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |
| Lreverse4w40-w-off | HH 120 | 40 / 34 | — | 2842 | 1.19239e-12 | 0 | — | 0 / 0 / 0 | 0 / 0 / 0 |

## Errors by operator at release

These are the HH results for the delayed-change tests with ordinary QR at the weighted fit and the inclusion draw. Only independent all-row E violations are counted. Prior counts directions released before a change. During refers to the complete batch containing that change. Later covers subsequent batches on the new operator. An earlier release is never retroactively attributed to a replacement factor. Unchanged covers channels without any version change. The last three columns count E failures with a retained term above 1e−12, an operator term above 1e−12 or both terms within the limit. A column exceeding the limit in both terms would count in each of the first two categories.

[All released batches for both channels and all methods](../results/replay/released.csv) · [All versions](../results/replay/version_path.csv)

| Case | Prior misses / columns | During | Later | Unchanged | Retained over | Operator over | Both terms within |
|---|---:|---:|---:|---:|---:|---:|---:|
| Lgrid1w128-w-auto | 0 / 0 | 0 / 128 | 0 / 233 | 0 / 0 | 0 | 0 | 0 |
| Lgrid4w128-w-auto | 0 / 0 | 0 / 128 | 0 / 233 | 0 / 0 | 0 | 0 | 0 |
| Lgrid4w32-w-auto | 42 / 96 | 15 / 32 | 2 / 233 | 0 / 0 | 23 | 0 | 36 |
| Lgrid4w34-w-auto | 63 / 102 | 0 / 34 | 9 / 225 | 0 / 0 | 6 | 0 | 66 |
| Lgrid4w36-w-auto | 71 / 108 | 0 / 36 | 0 / 217 | 0 / 0 | 7 | 0 | 64 |
| Lgrid4w38-w-auto | 6 / 114 | 0 / 38 | 7 / 209 | 0 / 0 | 6 | 0 | 7 |
| Lgrid4w40-w-auto | 0 / 0 | 0 / 40 | 6 / 321 | 0 / 0 | 4 | 0 | 2 |
| Lgrid4w44-w-auto | 0 / 0 | 6 / 44 | 2 / 317 | 0 / 0 | 2 | 0 | 6 |
| Lgrid4w48-w-auto | 0 / 0 | 0 / 48 | 0 / 313 | 0 / 0 | 0 | 0 | 0 |
| Lgrid4w56-w-auto | 0 / 0 | 0 / 56 | 11 / 305 | 0 / 0 | 11 | 0 | 0 |
| Lgrid4w64-w-auto | 0 / 0 | 7 / 64 | 1 / 297 | 0 / 0 | 6 | 0 | 2 |
| Lgrid4w96-w-auto | 0 / 0 | 0 / 96 | 0 / 265 | 0 / 0 | 0 | 0 | 0 |
| Loffset4w36-w-auto | 53 / 108 | 0 / 36 | 9 / 217 | 0 / 0 | 11 | 0 | 51 |
| Lreverse4w128-w-auto | 0 / 0 | 4 / 128 | 0 / 233 | 0 / 0 | 2 | 0 | 2 |
| Lreverse4w40-w-auto | 0 / 0 | 2 / 40 | 0 / 321 | 0 / 0 | 0 | 0 | 2 |
| Lrotate4w128-w-auto | 0 / 0 | 2 / 128 | 0 / 233 | 0 / 0 | 2 | 0 | 0 |
| **All** | 235 / 528 | 36 / 1076 | 47 / 4172 | 0 / 0 | 80 | 0 | 238 |

## Conditional timing

Every comparison has four independent alternating pairs. Ordinary, support and direct compare omission → inclusion with the angular setting fixed. HitQR and missQR compare ordinary → support for the inclusion and omission draws respectively. All fits are weighted. Cost is conditional on the two observed samples. These trials are separate from the fresh unconditioned benchmark. Times are seconds and memory is MiB. The angular stage includes any rebuild requested during solution.

[Full run metrics](../results/replay/runs.csv) · [Pairs](../results/replay/pairs.csv) · [Detailed estimates](../results/replay/contrasts.csv)

| Threads | Contrast | Solver | Change | Range | Process | CPU | Angular | Working set | Commit | Matching fields |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | direct | 11.61 → 20.97 | +80.18% | +79.30% to +81.59% | 13.09 → 22.45 | 12.73 → 22.02 | 2.42 → 11.69 | 481.10 → 480.71 | 518.32 → 517.91 | 8/8 |
| 1 | hitQR | 18.71 → 18.73 | -0.07% | -0.97% to +0.64% | 20.19 → 20.20 | 19.81 → 19.86 | 9.51 → 9.49 | 454.93 → 454.66 | 492.24 → 491.73 | 8/8 |
| 1 | missQR | 10.21 → 10.17 | -0.15% | -0.84% to +0.52% | 11.70 → 11.66 | 11.41 → 11.28 | 1.00 → 0.99 | 454.13 → 454.29 | 491.15 → 491.28 | 8/8 |
| 1 | ordinary | 10.20 → 18.66 | +83.09% | +82.68% to +84.45% | 11.68 → 20.15 | 11.34 → 19.82 | 1.00 → 9.44 | 454.26 → 454.18 | 491.33 → 491.45 | 8/8 |
| 1 | support | 10.20 → 18.67 | +83.09% | +82.02% to +85.69% | 11.67 → 20.17 | 11.35 → 19.83 | 1.00 → 9.47 | 454.21 → 455.11 | 491.26 → 492.09 | 8/8 |
| 4 | direct | 8.76 → 14.23 | +62.49% | +62.06% to +63.00% | 10.25 → 15.70 | 15.98 → 27.10 | 1.70 → 7.15 | 487.45 → 488.39 | 878.03 → 877.59 | 8/8 |
| 4 | hitQR | 12.75 → 12.79 | -0.10% | -0.65% to +0.77% | 14.24 → 14.28 | 24.83 → 24.83 | 5.69 → 5.70 | 461.76 → 460.13 | 864.10 → 862.56 | 8/8 |
| 4 | missQR | 7.82 → 7.76 | -0.07% | -1.42% to +1.03% | 9.29 → 9.25 | 14.65 → 14.55 | 0.71 → 0.72 | 460.92 → 460.27 | 863.60 → 846.41 | 8/8 |
| 4 | ordinary | 7.75 → 12.74 | +64.28% | +64.00% to +64.40% | 9.25 → 14.23 | 14.51 → 24.64 | 0.70 → 5.68 | 462.06 → 460.41 | 880.62 → 849.46 | 8/8 |
| 4 | support | 7.77 → 12.75 | +64.24% | +62.67% to +64.72% | 9.25 → 14.23 | 14.41 → 25.19 | 0.71 → 5.68 | 461.29 → 460.58 | 848.33 → 864.54 | 8/8 |
