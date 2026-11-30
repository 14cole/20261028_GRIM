# Four-case adjudication of Claude's exact files

Each case uses Claude's (16,20) Nyström result as reference here. All samples are complex. Timings and RSS are Claude's original Linux job measurements. An unavailable field is a recorded refusal.

| Case | Job | Unknowns | Wall (s) | Peak (MiB) | TE error | TM error |
|---|---|---:|---:|---:|---:|---:|
| notch_3 | ghost_B_notch_3_1e-3 | 375 | 1.31 | 153.8 | 7.1727e-05 | 4.7695e-05 |
| notch_3 | ghost_B_notch_3_1e-4 | 375 | 1.23 | 163.4 | 7.1727e-05 | 4.7695e-05 |
| notch_3 | ghost_S_notch_3_1e-3 | 174 | 0.91 | 147.9 | 0.00039856 | 0.00016804 |
| notch_3 | ghost_S_notch_3_1e-4 | — | 0.94 | 149.1 | refused | refused |
| notch_3 | nystrom_notch_3_12_16 | 2076 | 16.87 | 440.0 | 6.556e-09 | 7.6277e-09 |
| notch_3 | nystrom_notch_3_16_20 | 3408 | 65.51 | 1030.6 | 0 | 0 |
| notch_3 | nystrom_notch_3_6_6 | 438 | 0.92 | 87.2 | 5.3025e-05 | 6.3537e-05 |
| notch_3 | nystrom_notch_3_8_12 | 1064 | 3.98 | 176.0 | 3.1843e-07 | 3.7493e-07 |
| notch_3 | nystrom_notch_3_8_8 | 744 | 2.16 | 122.1 | 6.4939e-06 | 7.7361e-06 |
| notch_15 | ghost_B_notch_15_1e-3 | 1554 | 4.32 | 309.8 | 1.3682e-05 | 1.1658e-05 |
| notch_15 | ghost_B_notch_15_1e-4 | 1554 | 4.07 | 310.8 | 1.3682e-05 | 1.1658e-05 |
| notch_15 | ghost_S_notch_15_1e-3 | 764 | 2.25 | 169.7 | 9.1511e-05 | 4.1407e-05 |
| notch_15 | ghost_S_notch_15_1e-4 | — | 2.17 | 169.4 | refused | refused |
| notch_15 | nystrom_notch_15_12_16 | 2544 | 26.25 | 612.6 | 2.0078e-09 | 2.2891e-09 |
| notch_15 | nystrom_notch_15_16_20 | 4032 | 110.02 | 1396.5 | 0 | 0 |
| notch_15 | nystrom_notch_15_6_6 | 672 | 1.51 | 113.2 | 1.5361e-05 | 1.9387e-05 |
| notch_15 | nystrom_notch_15_8_12 | 1376 | 6.35 | 244.2 | 9.625e-08 | 1.1457e-07 |
| notch_15 | nystrom_notch_15_8_8 | 1056 | 3.49 | 173.3 | 2.0138e-06 | 2.3614e-06 |
| twin_4.4 | ghost_B_twin_4.4_1e-3 | 438 | 1.70 | 158.6 | 0.0012735 | 2.0751e-05 |
| twin_4.4 | ghost_B_twin_4.4_1e-4 | — | 1.65 | 160.2 | refused | refused |
| twin_4.4 | ghost_S_twin_4.4_1e-3 | — | 0.94 | 147.5 | refused | refused |
| twin_4.4 | ghost_S_twin_4.4_1e-4 | — | 1.01 | 151.2 | refused | refused |
| twin_4.4 | nystrom_twin_4.4_12_16 | 3264 | 59.58 | 954.5 | 2.038e-07 | 8.1879e-11 |
| twin_4.4 | nystrom_twin_4.4_16_20 | 5376 | 294.21 | 2395.3 | 0 | 0 |
| twin_4.4 | nystrom_twin_4.4_6_6 | 672 | 1.62 | 114.6 | 5.7506e-05 | 5.0561e-06 |
| twin_4.4 | nystrom_twin_4.4_8_12 | 1664 | 10.15 | 318.2 | 3.3511e-06 | 9.5877e-09 |
| twin_4.4 | nystrom_twin_4.4_8_8 | 1152 | 4.57 | 194.5 | 4.9219e-06 | 3.846e-07 |
| twin_15 | ghost_B_twin_15_1e-3 | 1236 | 2.99 | 239.4 | 3.0809e-05 | 1.3002e-05 |
| twin_15 | ghost_B_twin_15_1e-4 | 1236 | 3.01 | 240.8 | 3.0809e-05 | 1.3002e-05 |
| twin_15 | ghost_S_twin_15_1e-3 | 602 | 1.80 | 160.3 | 0.00035921 | 5.8436e-05 |
| twin_15 | ghost_S_twin_15_1e-4 | — | 1.82 | 159.0 | refused | refused |
| twin_15 | nystrom_twin_15_12_16 | 3576 | 76.91 | 1123.9 | 2.2929e-06 | 5.5932e-09 |
| twin_15 | nystrom_twin_15_16_20 | 5792 | 363.85 | 2759.3 | 0 | 0 |
| twin_15 | nystrom_twin_15_6_6 | 828 | 2.22 | 135.0 | 9.4025e-05 | 4.3443e-06 |
| twin_15 | nystrom_twin_15_8_12 | 1872 | 12.20 | 383.5 | 7.2049e-05 | 5.1154e-08 |
| twin_15 | nystrom_twin_15_8_8 | 1360 | 5.88 | 242.2 | 7.2242e-05 | 3.5096e-07 |
