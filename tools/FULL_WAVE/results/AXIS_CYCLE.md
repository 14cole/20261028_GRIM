# Retaining an input symmetry in weak returns

At an azimuth offset of 90°, the leading electric dipole of an
isotropic sphere makes no HH return. The smaller magnetic and
higher moments can still produce measurable fields. A slight
directional bias in a new mesh can mask them. The
[dissipative sheet trials](SHEET_CHARGES.md) include this failure.
These are selected cases from that experiment, with the same
material, geometry, mesher and bistatic sampling.

Each isometry belongs to the original labeled geometry. Rotate both
look and polarization on transmission and reception around the center,
restore the origin phase and average the complex reaction matrices.
Keep the same discretized operator and factors. Order 1 is unchanged.
Order 3 cycles the coordinate axes. Order 12 also includes even sign
changes, and order 24 includes all signs. The set at each order is
closed under composition. The maximum change at order 1 compared
with the archived solve is 1.242e-19 of peak.

## Entire pilot runs

Linux x64, AMD EPYC 9V74 80-Core Processor, one core, NumPy 2.3.5, SciPy 1.17.0.
Each row is a separate, low-priority process on a shared host. All rows
include meshing, assembly and solves for both incident polarizations
in all 24 frames. The last columns show the cumulative time to test
receive directions through each order. These timings exclude optical
checks. See the group comparison below for errors at every order.

| index | load | k₀a | currents | wall s | CPU s | peak MiB | before receive s | receive wall s | receive CPU s |
|---:|---|---:|---:|---:|---:|---:|---:|---|---|
| 3 | small | 2e-10 | 456 | 10.030 | 6.312 | 85.7 | 4.204 | 0.734 / 0.933 / 2.738 / 5.814 | 0.095 / 0.291 / 1.770 / 3.953 |
| 5 | usual | 0.00051 | 456 | 14.357 | 6.419 | 85.8 | 6.431 | 1.723 / 1.972 / 4.793 / 7.922 | 0.442 / 0.675 / 2.069 / 4.567 |
| 6 | usual | 2e-06 | 456 | 10.143 | 5.685 | 85.8 | 4.034 | 0.230 / 0.531 / 2.624 / 6.037 | 0.202 / 0.452 / 1.637 / 3.558 |
| 7 | usual | 2e-10 | 456 | 9.667 | 4.398 | 86.1 | 4.688 | 0.119 / 0.666 / 3.375 / 4.976 | 0.098 / 0.536 / 1.363 / 2.639 |
| 8 | large | 0.09 | 456 | 9.410 | 5.652 | 86.1 | 4.524 | 0.247 / 0.871 / 2.771 / 4.885 | 0.186 / 0.573 / 2.136 / 3.815 |
| 9 | large | 0.00051 | 456 | 10.189 | 6.239 | 86.0 | 4.120 | 0.186 / 0.631 / 2.424 / 6.064 | 0.178 / 0.421 / 1.847 / 4.109 |
| 10 | large | 2e-06 | 456 | 9.957 | 5.540 | 86.3 | 5.397 | 0.128 / 0.499 / 2.466 / 4.556 | 0.126 / 0.368 / 1.672 / 2.790 |
| 13 | usual | 2e-10 | 2856 | 72.662 | 39.657 | 463.5 | 35.281 | 2.667 / 6.272 / 21.658 / 37.378 | 1.245 / 2.963 / 10.885 / 20.254 |
| 14 | large | 0.09 | 2856 | 69.663 | 43.348 | 463.1 | 30.699 | 2.678 / 5.200 / 22.053 / 38.956 | 1.150 / 3.410 / 14.190 / 26.112 |

## Errors against the sheet series

Split the nonzero analytic samples at −40 dB relative to peak. Exclude
numerical zeros below 1e−12 of peak, reporting the largest absolute
leakage there instead. The field column is max |ΔF| divided by peak.
Miss counts are above 3 dB. Use [the per-look list](cycle_misses.csv)
for all signed differences above 1 dB in absolute value. A dash means
there were no nonzero weak returns.

For a possible warning, compare the complex averages with the original
directions at the same 1 and 3 dB relative thresholds as the grid test.
Quiet counts original misses left unflagged. Other counts flags on the
remaining nonzero samples, including changes in phase. A large change
here indicates numerical sensitivity, even if the average is better.

| index | order | % within 1 dB above floor | worst dB | weak dB | misses | field | leakage m | quiet | other |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 3 | 1 | 100.000 | 0.16526 | 49.673 | 0/14 | 0.01593 | 1.868e-24 | 14 | 0 |
| 3 | 3 | 100.000 | 0.13635 | 0.22755 | 0/0 | 0.01557 | 1.977e-36 | 0 | 0 |
| 3 | 12 | 100.000 | 0.13635 | 0.22755 | 0/0 | 0.01557 | 2.408e-37 | 0 | 0 |
| 3 | 24 | 100.000 | 0.13635 | 0.22755 | 0/0 | 0.01557 | 2.781e-37 | 0 | 0 |
| 5 | 1 | 100.000 | 0.16527 | 11.438 | 0/14 | 0.01593 | 1.215e-11 | 14 | 0 |
| 5 | 3 | 100.000 | 0.13638 | 0.22754 | 0/0 | 0.01558 | 2.438e-18 | 0 | 0 |
| 5 | 12 | 100.000 | 0.13638 | 0.22754 | 0/0 | 0.01558 | 2.438e-18 | 0 | 0 |
| 5 | 24 | 100.000 | 0.13638 | 0.22754 | 0/0 | 0.01558 | 2.438e-18 | 0 | 0 |
| 6 | 1 | 100.000 | 0.16526 | 58.854 | 0/14 | 0.01593 | 1.868e-16 | 14 | 0 |
| 6 | 3 | 100.000 | 0.13635 | 0.22755 | 0/0 | 0.01557 | 7.141e-28 | 0 | 0 |
| 6 | 12 | 100.000 | 0.13635 | 0.22755 | 0/0 | 0.01557 | 6.029e-28 | 0 | 0 |
| 6 | 24 | 100.000 | 0.13635 | 0.22755 | 0/0 | 0.01557 | 5.984e-28 | 0 | 0 |
| 7 | 1 | 100.000 | 0.16526 | 138.85 | 0/14 | 0.01593 | 1.868e-24 | 14 | 0 |
| 7 | 3 | 100.000 | 0.13635 | 0.22761 | 0/0 | 0.01557 | 1.708e-36 | 0 | 0 |
| 7 | 12 | 100.000 | 0.13635 | 0.22759 | 0/0 | 0.01557 | 3.009e-37 | 0 | 0 |
| 7 | 24 | 100.000 | 0.13635 | 0.22759 | 0/0 | 0.01557 | 3.009e-37 | 0 | 0 |
| 8 | 1 | 100.000 | 0.11794 | 20.307 | 0/14 | 0.01038 | 5.639e-10 | 14 | 0 |
| 8 | 3 | 100.000 | 0.090429 | 0.10397 | 0/0 | 0.01035 | 4.485e-12 | 0 | 0 |
| 8 | 12 | 100.000 | 0.090429 | 0.10397 | 0/0 | 0.01035 | 4.485e-12 | 0 | 0 |
| 8 | 24 | 100.000 | 0.090429 | 0.10397 | 0/0 | 0.01035 | 4.485e-12 | 0 | 0 |
| 9 | 1 | 100.000 | 0.12212 | 91.642 | 0/14 | 0.01085 | 3.181e-12 | 14 | 0 |
| 9 | 3 | 100.000 | 0.093778 | 0.21225 | 0/0 | 0.01081 | 7.7e-19 | 0 | 0 |
| 9 | 12 | 100.000 | 0.093778 | 0.21225 | 0/0 | 0.01081 | 7.7e-19 | 0 | 0 |
| 9 | 24 | 100.000 | 0.093778 | 0.21225 | 0/0 | 0.01081 | 7.7e-19 | 0 | 0 |
| 10 | 1 | 100.000 | 0.16524 | 146.15 | 0/14 | 0.01593 | 1.868e-16 | 14 | 0 |
| 10 | 3 | 100.000 | 0.13634 | 0.22756 | 0/0 | 0.01557 | 6.618e-28 | 0 | 0 |
| 10 | 12 | 100.000 | 0.13634 | 0.22756 | 0/0 | 0.01557 | 5.776e-28 | 0 | 0 |
| 10 | 24 | 100.000 | 0.13634 | 0.22756 | 0/0 | 0.01557 | 5.779e-28 | 0 | 0 |
| 13 | 1 | 100.000 | 0.073252 | 0.10504 | 0/0 | 0.008398 | 1.704e-35 | 0 | 0 |
| 13 | 3 | 100.000 | 0.073252 | 0.10473 | 0/0 | 0.008398 | 2.591e-36 | 0 | 0 |
| 13 | 12 | 100.000 | 0.073252 | 0.10472 | 0/0 | 0.008398 | 1.313e-37 | 0 | 0 |
| 13 | 24 | 100.000 | 0.073252 | 0.10472 | 0/0 | 0.008398 | 1.313e-37 | 0 | 0 |
| 14 | 1 | 100.000 | 0.048682 | 0.075415 | 0/0 | 0.005589 | 4.562e-14 | 0 | 0 |
| 14 | 3 | 100.000 | 0.048682 | 0.075415 | 0/0 | 0.005589 | 4.562e-14 | 0 | 0 |
| 14 | 12 | 100.000 | 0.048682 | 0.075415 | 0/0 | 0.005589 | 4.562e-14 | 0 | 0 |
| 14 | 24 | 100.000 | 0.048682 | 0.075415 | 0/0 | 0.005589 | 4.562e-14 | 0 | 0 |

## Repeat from tools/FULL_WAVE

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for i in 3 5 6 7 8 9 10 13 14; do
  nice -n 19 python -m checks.cycle_sweeps "$i" || exit
done >results/cycle_pilot.jsonl
python -m checks.cycle_sweeps_report
```
