# How long a metal sweep takes after meshing

Linux x64, AMD EPYC 9V74 80-Core Processor. Four-core quota, four native and BLAS threads. Each solver ran in a fresh process, without concurrent solves. Compare wall time after meshing and before writing to disk. MiB gives process peak RSS. The estimate keeps the [original work model](FORECAST.md), with a factor for standard in-memory monostatic PEC on long objects. It scales the time for the surface operations, excluding optional checks and mesh preparation. No storage limits or tolerances change.

The fit uses the isolated [matched comparison](MATCHED.md) and the rocket and asymmetric wedge from the [crossover](CROSSOVER.md). The mirrored wedge is reserved from fitting. Its timing discrepancies motivated this work. The keel is a new tapered body with one mirror plane, timed after the fit. See [the coordinates](../checks/crossover.py). Use 360 directions for each run. The time check uses the same input and result as the error measurement.

Let s be the sum of cubed distinct sector sizes divided by the sum of their squares. Fit log(actual/base) by ordinary least squares in log(s/6000). Use exp(intercept) and slope as c and p. Round both to two decimals. Clamp c (s/6000)ᵖ to [0.45, 1]. This limits extrapolation to other sizes. On a fresh timing set the least-squares coefficients can change. The tables use the published function in [forecast.py](../fullwave/forecast.py).

| Solver | Jobs | Fitted c | Fitted p |
|:---|---:|---:|---:|
| dense | 10 | 0.792664 | -0.180956 |
| axial | 8 | 0.608746 | -0.373346 |

## Prediction error

Absolute percentage error is measured relative to actual elapsed time. Use as a planning aid, especially when the available cores, SIMD width, BLAS, other CPU load or geometry differ.

| Group | Runs | Median base | Median new | Maximum base | Maximum new |
|:---|---:|---:|---:|---:|---:|
| fit | 18 | 47.4% | 14.8% | 231.3% | 49.1% |
| reserved | 6 | 99.0% | 24.7% | 186.5% | 63.8% |
| new | 10 | 27.2% | 15.0% | 120.6% | 37.0% |
| all | 34 | 43.8% | 15.0% | 231.3% | 63.8% |

For the matched data compare VV and HH to the finer control. For other bodies compare all nonzero channels to the dense solve on the identical current basis. The latter comparison tests the factorization and reconstruction. A zero error in a control row has no physical significance. Weak is below −40 dB of the control peak.

| Group | Source | Label | GHz | Algorithm | Effective size | Base s | New s | Actual s | New / actual | MiB | Worst dB | Weak worst dB | Residual |
|:---|:---|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fit | matched | standard | 1.5 | dense | 1,926 | 5.87 | 5.69 | 5.81 | 0.978 | 410.8 | 4.221 | 1.802 | 4e-12 |
| fit | matched | axial | 1.5 | axial | 2,734 | 14.07 | 11.48 | 8.60 | 1.335 | 410.0 | 1.321 | 1.146 | 3.75e-06 |
| fit | matched | fins | 1.5 | dense | 2,734 | 10.73 | 9.77 | 7.50 | 1.302 | 679.3 | 1.321 | 1.146 | 4.85e-12 |
| fit | matched | standard | 3 | dense | 6,427 | 61.03 | 47.62 | 36.99 | 1.287 | 2945.3 | 1.905 | 9.701 | 2.59e-11 |
| fit | matched | axial | 3 | axial | 8,408 | 116.66 | 62.81 | 64.32 | 0.976 | 1775.6 | 1.284 | 2.458 | 6.39e-06 |
| fit | matched | fins | 3 | dense | 8,408 | 114.22 | 84.91 | 87.31 | 0.973 | 4774.1 | 1.284 | 2.457 | 3.33e-11 |
| fit | matched | standard | 4 | dense | 10,681 | 203.29 | 144.76 | 121.88 | 1.188 | 7462.7 | 1.826 | 3.91 | 8.64e-11 |
| fit | matched | axial | 4 | axial | 14,814 | 371.01 | 166.96 | 111.98 | 1.491 | 3454.3 | 0.7762 | 3.079 | 6.06e-06 |
| fit | crossover | rocket | 2 | dense | 4,344 | 26.26 | 21.98 | 27.17 | 0.809 | 1490.2 | 0 | 0 | 1.88e-11 |
| fit | crossover | rocket | 2 | axial | 4,344 | 33.20 | 22.82 | 30.33 | 0.752 | 764.4 | 0.0001418 | 0.000437 | 4.15e-06 |
| fit | crossover | rocket | 2.5 | dense | 6,323 | 58.75 | 45.97 | 63.16 | 0.728 | 2855.6 | 0 | 0 | 4.11e-11 |
| fit | crossover | rocket | 2.5 | axial | 6,323 | 66.57 | 39.83 | 44.26 | 0.900 | 1247.8 | 0.0001939 | 0.000414 | 7.06e-06 |
| fit | crossover | offset | 2.1 | dense | 4,734 | 11.00 | 9.07 | 10.17 | 0.892 | 728.0 | 0 | 0 | 1.37e-11 |
| fit | crossover | offset | 2.1 | axial | 4,734 | 13.11 | 8.73 | 8.70 | 1.003 | 346.2 | 0.0002229 | 0.001673 | 3.2e-06 |
| fit | crossover | offset | 2.7 | dense | 7,263 | 26.13 | 19.94 | 20.86 | 0.956 | 1535.9 | 0 | 0 | 8.6e-11 |
| fit | crossover | offset | 2.7 | axial | 7,263 | 27.82 | 15.81 | 14.90 | 1.061 | 622.0 | 0.000168 | 0.002291 | 3.18e-06 |
| fit | crossover | offset | 3.5 | dense | 11,481 | 76.62 | 53.86 | 53.04 | 1.015 | 3613.2 | 0 | 0 | 1.57e-11 |
| fit | crossover | offset | 3.5 | axial | 11,481 | 68.14 | 32.69 | 43.60 | 0.750 | 1204.2 | 0.0002624 | 0.004113 | 4.78e-06 |
| reserved | crossover | wedge | 4.4 | dense | 5,093 | 40.22 | 32.72 | 32.48 | 1.008 | 2217.3 | 0 | 0 | 4.03e-12 |
| reserved | crossover | wedge | 4.4 | axial | 5,093 | 49.05 | 31.79 | 19.41 | 1.638 | 769.3 | 0.0002816 | 0.0031 | 8.44e-06 |
| reserved | crossover | wedge | 5.5 | dense | 7,312 | 91.14 | 69.48 | 64.85 | 1.071 | 4253.8 | 0 | 0 | 8.13e-12 |
| reserved | crossover | wedge | 5.5 | axial | 7,312 | 97.72 | 55.40 | 34.11 | 1.624 | 1201.0 | 0.000327 | 0.00562 | 8.09e-06 |
| reserved | crossover | wedge | 6.4 | dense | 9,511 | 170.23 | 123.78 | 117.19 | 1.056 | 6957.5 | 0 | 0 | 7.2e-12 |
| reserved | crossover | wedge | 6.4 | axial | 9,511 | 161.91 | 83.29 | 58.57 | 1.422 | 1683.0 | 0.0005614 | 0.005895 | 9.58e-06 |
| new | keel | keel | 1.55 | dense | 2,515 | 5.73 | 5.29 | 4.51 | 1.172 | 392.3 | 0 | 0 | 5.48e-12 |
| new | keel | keel | 1.55 | axial | 2,515 | 7.60 | 6.39 | 9.26 | 0.690 | 212.4 | 0.0005393 | 0.001459 | 5.03e-06 |
| new | keel | keel | 2.1 | dense | 3,060 | 7.96 | 7.10 | 6.42 | 1.105 | 521.2 | 0 | 0 | 1.23e-11 |
| new | keel | keel | 2.1 | axial | 3,060 | 10.48 | 8.20 | 8.21 | 0.998 | 276.1 | 0.0006651 | 0.001841 | 4.09e-06 |
| new | keel | keel | 2.65 | dense | 4,576 | 17.54 | 14.55 | 13.71 | 1.061 | 1076.2 | 0 | 0 | 2.73e-11 |
| new | keel | keel | 2.65 | axial | 4,576 | 21.63 | 14.59 | 23.16 | 0.630 | 503.2 | 0.000542 | 0.005339 | 3.81e-06 |
| new | keel | keel | 3.65 | dense | 8,250 | 62.70 | 46.77 | 53.56 | 0.873 | 3046.9 | 0 | 0 | 6.48e-12 |
| new | keel | keel | 3.65 | axial | 8,250 | 63.77 | 34.58 | 28.90 | 1.196 | 1028.0 | 0.0007293 | 0.002301 | 4.96e-06 |
| new | keel | keel | 4.45 | dense | 12,017 | 154.77 | 107.90 | 100.81 | 1.070 | 6125.0 | 0 | 0 | 6.17e-12 |
| new | keel | keel | 4.45 | axial | 12,017 | 133.31 | 62.89 | 90.23 | 0.697 | 1777.2 | 0.00119 | 0.002524 | 6.99e-06 |

## New single-mirror keel

Each pair uses the same input cut at elevation 13°. The ratio divides dense time by axial time, including mesh generation. The rule uses geometry and matrix sizes. It does not select the smaller prediction in the table.

| GHz | Size | Sectors | Rule | Faster | Time ratio | ΔF / peak | Alerts |
|---:|---:|---:|:---|:---|---:|---:|:---|
| 1.55 | 5,016 | 2 | dense | dense | 0.514× | 1.762e-06 | – |
| 2.1 | 6,108 | 2 | dense | dense | 0.780× | 1.51e-06 | – |
| 2.65 | 9,141 | 2 | dense | dense | 0.598× | 1.514e-06 | – |
| 3.65 | 16,482 | 2 | axial | axial | 1.787× | 1.929e-06 | – |
| 4.45 | 24,021 | 2 | axial | axial | 1.117× | 2.408e-06 | – |

## Reproduce from tools/FULL_WAVE

Use the two linked experiments for the first input files. For a replay without additional sweeps run the last line.

~~~bash
mkdir -p scratch
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
(
  python -m checks.crossover keel 1.55 dense --rims || exit
  python -m checks.crossover keel 1.55 axial --rims || exit
  python -m checks.crossover keel 2.1 dense --rims || exit
  python -m checks.crossover keel 2.1 axial --rims || exit
  python -m checks.crossover keel 2.65 dense --rims || exit
  python -m checks.crossover keel 2.65 axial --rims || exit
  python -m checks.crossover keel 3.65 dense --rims || exit
  python -m checks.crossover keel 3.65 axial --rims || exit
  python -m checks.crossover keel 4.45 dense --rims || exit
  python -m checks.crossover keel 4.45 axial --rims || exit
) >results/keel.jsonl
python -m checks.estimate_report results/matched.jsonl results/crossover.jsonl results/keel.jsonl
~~~
