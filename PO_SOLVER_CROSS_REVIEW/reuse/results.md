# Measured material and tiling results

All rows compare a fixed case on the pinned commit. Trials were fresh single-worker processes on a shared four-CPU quota with changing load. The speed ratios describe these trials only. CPU time excludes descheduled time but still reflects cache and memory contention. Do not add independent speedups or interpret higher timings on an overloaded host as intrinsic algorithmic regressions. See README.md for the boundaries and fixtures.

## Four material combinations

| Mode | Setup CPU s | Total CPU s | CPU ratio | Wall s | Peak RSS MiB | Unequal complex entries | Maximum field change (m) |
|---|---:|---:|---:|---:|---:|---:|---:|
| base | 6.94 | 27.42 | 1.00× | 27.71 | 219.3 | 0 | 0 |
| guard | 1.25 | 11.94 | 2.30× | 12.84 | 190.5 | 0 | 0 |
| setup | 3.88 | 35.06 | 0.78× | 53.40 | 191.5 | 0 | 0 |
| tables | 4.13 | 32.51 | 0.84× | 63.11 | 191.3 | 0 | 0 |
| fast | 1.91 | 18.04 | 1.52× | 34.98 | 191.5 | 0 | 0 |

The 2,016 complex amplitudes, maximum bounce counts and untraced fractions matched exactly. In guarded replay 5,190 calls reused geometric results, with a peak retained numerical payload of 5.25 MiB. Setup-only sharing did not yield a reliable measured acceleration in this trial. The lower setup cost is a small fraction of the run.

## Frequency tiles

| Fixture | Mode | Width | CPU s | CPU ratio | Wall s | Peak RSS MiB | Peak tables MiB | Unequal entries | Maximum field change (m) | Max change (dB) | Above 3 dB |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| hull | base | 128 | 19.09 | 1.00× | 38.34 | 153.2 | 22.969 | 0 | 0 | 0 | 0 |
| hull | tile | 32 | 21.82 | 0.88× | 31.34 | 111.5 | 5.742 | 0 | 0 | 0 | 0 |
| band | base | 16 | 0.81 | 1.00× | 1.06 | 191.4 | 0.861 | 0 | 0 | 0 | 0 |
| band | tile | 8 | 0.88 | 0.92× | 1.12 | 191.1 | 0.431 | 0 | 0 | 0 | 0 |
| band | naive | 8 | 1.27 | 0.64× | 3.18 | 191.1 | 0.431 | 43 | 0.00134 | 24.2 | 8 |
| rocket | base | 4 | 0.42 | 1.00× | 0.54 | 190.2 | 0.215 | 0 | 0 | 0 | 0 |
| rocket | tile | 1 | 1.13 | 0.37× | 1.41 | 190.2 | 0.054 | 16 | 6.94e-18 | 5.68e-14 | 0 |
| rocket | naive | 1 | 1.66 | 0.25× | 2.11 | 190.0 | 0.054 | 22 | 0.00292 | 13.3 | 1 |

See the CSVs for every look. The naive subband mode is a negative control. A table footprint reduction is useful even when it is slower.

### Every tile change above 3 dB

| Case | Mode | Az ° | El ° | GHz | Pol | Base dBsm | Tile dBsm | Δ dB | Base depth dB |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|
| band | naive | 60 | 0 | 1.0 | VH | -84.295 | -72.119 | +12.176 | 60.651 |
| band | naive | 60 | 0 | 1.6 | VH | -79.094 | -60.906 | +18.189 | 55.450 |
| band | naive | 60 | 0 | 2.2 | VH | -69.977 | -58.001 | +11.976 | 46.333 |
| band | naive | 60 | 0 | 2.8 | VH | -69.061 | -60.966 | +8.095 | 45.417 |
| band | naive | 60 | 0 | 3.4 | VH | -67.327 | -60.675 | +6.651 | 43.682 |
| band | naive | 60 | 0 | 4.0 | VH | -82.934 | -58.753 | +24.181 | 59.290 |
| band | naive | 60 | 0 | 4.6 | VH | -63.615 | -56.645 | +6.970 | 39.971 |
| band | naive | 60 | 0 | 5.2 | VH | -74.473 | -65.457 | +9.016 | 50.829 |
| rocket | naive | 222 | 0 | 3.0 | VH | -67.709 | -54.422 | +13.287 | 56.265 |
