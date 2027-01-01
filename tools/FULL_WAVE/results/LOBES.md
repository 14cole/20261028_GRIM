# Rotations on noncircular bodies

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota. Each trial has a fresh process. The 36 mm cases ran on one lower-priority worker during a separate benchmark. The 17 mm tests use four native and BLAS workers and shared the quota with lower-priority inputs and checks. Time covers mesh discovery, replication, incident testing, matrix, factors, substitution, residuals and far fields. Peak process MiB also includes control I/O and any extra covariance test.

Tilt and displace a [polygon with repeated teeth](../checks/lobes.py). The coordinate transform recovers a principal axis. Opposite diagonals in planar CAD quads can break exact permutation of original triangles. Infer a candidate order from surface moments. Check each generating motion against labeled facets and remesh one wedge. Recover a complete verification mesh by reflecting the wedge and rotating the result.

The first number in each label gives the rotation order. PEC and loaded denote closed, tapered solids. The loaded wall has 81 + 44j Ω. The open sheet has 37 − 12j Ω. The last number is the edge target in meters. Use k = 24 rad/m. The sweep has 60 arbitrary directions in local coordinates and four complex amplitudes at each. These are changes relative to a dense solve of the same discrete equations. They do not establish absolute accuracy.

## Sensitivity to welding

The symmetry planes meet at an axis. With **raw** welding, merging near-equal vertices can leave a point just off that axis. On a pair of coplanar triangles a projected edge can then cross the threshold for splitting a near integral on one copy of the triangle only. Average each vertex over the inverse images of its entire orbit and check the action again. To test the impact, assemble the unreduced matrix separately and rotate all rows and columns one step. Count entry changes above 1e−11 and divide the Frobenius norm of the matrix change by the original norm.

| Job | Entries | Max entry | Relative norm | Shared field change m |
|:---|---:|---:|---:|---:|
| 3-pec-0.036-raw | 36 | 1.511e-05 | 6.7387e-06 | 1.2221e-08 |
| 3-pec-0.036 | 0 | 9.4379e-16 | 9.8109e-16 | 6.9389e-17 |

## All directions and channels

Dense solves the entire matrix. Cyclic factors a Fourier block per angular order. Paired uses a verified reflection to share factors between opposite orders. Timing includes the check of every pair of Fourier matrices. MB counts LU and pivot storage. Δx gives the maximum complex current change relative to the largest reference current. Split field scores at −40 dB relative to the joint peak. The modal residual is for the reduced equations before reconstructing physical currents. It can miss the full matrix defect above.

| Test | Mode | DOF | Workers | s | MiB | Assembly s | Factor s | Solve s | LU | MB | Residual | Δx | Band dB | Weak dB | Max ΔF m |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 3-pec-0.036-raw | dense | 198 | 1 | 0.596 | 73.0 | 0.426 | 0.0037 | 0.0030 | 1 | 0.628 | 3.87e-15 | 0 | 0 | 0 | 0 |
| 3-pec-0.036-raw | cyclic | 198 | 1 | 0.160 | 72.3 | 0.083 | 0.0008 | 0.0021 | 3 | 0.210 | 1.59e-15 | 3.5e-06 | 1.58e-05 | 0.00547 | 1.22e-08 |
| 3-pec-0.036-raw | paired | 198 | 1 | 0.304 | 72.0 | 0.242 | 0.0035 | 0.0041 | 2 | 0.140 | 6.13e-14 | 3.5e-06 | 1.58e-05 | 0.00547 | 1.22e-08 |
| 3-pec-0.036 | dense | 198 | 1 | 0.498 | 73.3 | 0.406 | 0.0028 | 0.0030 | 1 | 0.628 | 3.69e-15 | 0 | 0 | 0 | 0 |
| 3-pec-0.036 | cyclic | 198 | 1 | 0.302 | 72.0 | 0.181 | 0.0012 | 0.0039 | 3 | 0.210 | 1.59e-15 | 8.92e-15 | 1.47e-13 | 1.76e-10 | 8.58e-17 |
| 3-pec-0.036 | paired | 198 | 1 | 0.336 | 72.3 | 0.165 | 0.0034 | 0.0306 | 2 | 0.140 | 1.97e-15 | 8.82e-15 | 1.49e-13 | 2.11e-10 | 6.94e-17 |
| 3-pec-0.017 | dense | 540 | 4 | 1.409 | 88.7 | 0.935 | 0.1278 | 0.1066 | 1 | 4.668 | 2.66e-15 | 0 | 0 | 0 | 0 |
| 3-pec-0.017 | cyclic | 540 | 4 | 0.732 | 81.4 | 0.422 | 0.0292 | 0.0462 | 3 | 1.557 | 2.46e-15 | 1.15e-14 | 2.2e-13 | 3.63e-10 | 7.66e-17 |
| 3-pec-0.017 | paired | 540 | 4 | 0.746 | 81.0 | 0.457 | 0.1023 | 0.0240 | 2 | 1.038 | 2.78e-15 | 1.07e-14 | 1.2e-13 | 4.99e-10 | 9.44e-17 |
| 4-pec-0.017 | dense | 672 | 4 | 1.897 | 95.5 | 0.680 | 0.9218 | 0.0564 | 1 | 7.228 | 2.61e-15 | 0 | 0 | 0 | 0 |
| 4-pec-0.017 | cyclic | 672 | 4 | 1.247 | 84.1 | 0.289 | 0.6233 | 0.1124 | 4 | 1.809 | 2.59e-15 | 1.21e-14 | 8.29e-14 | 2.36e-11 | 1.25e-16 |
| 4-pec-0.017 | paired | 672 | 4 | 1.297 | 82.8 | 0.228 | 0.7532 | 0.1653 | 3 | 1.357 | 2.96e-15 | 1.12e-14 | 1.02e-13 | 3.59e-11 | 1.12e-16 |
| 5-loaded-0.017 | dense | 1,620 | 4 | 4.869 | 172.0 | 2.887 | 1.5742 | 0.1065 | 1 | 41.997 | 4.72e-15 | 0 | 0 | 0 | 0 |
| 5-loaded-0.017 | cyclic | 1,620 | 4 | 1.042 | 107.3 | 0.785 | 0.0520 | 0.0462 | 5 | 8.405 | 1.84e-15 | 5.62e-14 | 4.21e-13 | 6.24e-12 | 1.4e-16 |
| 5-loaded-0.017 | paired | 1,620 | 4 | 1.774 | 104.4 | 0.889 | 0.1742 | 0.2384 | 3 | 5.043 | 4.5e-15 | 5.79e-14 | 4.17e-13 | 2.66e-12 | 1.41e-16 |
| 6-sheet-0.017 | dense | 120 | 4 | 0.367 | 72.3 | 0.103 | 0.1295 | 0.0043 | 1 | 0.231 | 7.37e-16 | 0 | 0 | 0 | 0 |
| 6-sheet-0.017 | cyclic | 120 | 4 | 0.174 | 70.5 | 0.034 | 0.0008 | 0.0909 | 6 | 0.039 | 3.42e-16 | 1.89e-15 | 2.22e-14 | 2.77e-12 | 1.71e-19 |
| 6-sheet-0.017 | paired | 120 | 4 | 0.285 | 70.4 | 0.046 | 0.0056 | 0.0733 | 4 | 0.026 | 7.47e-16 | 1.91e-15 | 1.35e-14 | 1.72e-12 | 2.71e-19 |
| 7-pec-0.017 | dense | 1,050 | 4 | 1.697 | 120.4 | 1.147 | 0.2305 | 0.0426 | 1 | 17.644 | 3.71e-15 | 0 | 0 | 0 | 0 |
| 7-pec-0.017 | cyclic | 1,050 | 4 | 0.797 | 89.5 | 0.292 | 0.1699 | 0.0584 | 7 | 2.524 | 2.86e-15 | 1.68e-14 | 2.06e-13 | 1.33e-11 | 1.53e-16 |
| 7-pec-0.017 | paired | 1,050 | 4 | 0.439 | 88.9 | 0.178 | 0.0165 | 0.0357 | 4 | 1.442 | 3.47e-15 | 1.71e-14 | 1.46e-13 | 5.7e-12 | 1.89e-16 |
| 8-loaded-0.017 | dense | 2,400 | 4 | 8.056 | 274.6 | 4.970 | 2.4075 | 0.1613 | 1 | 92.170 | 2.72e-15 | 0 | 0 | 0 | 0 |
| 8-loaded-0.017 | cyclic | 2,400 | 4 | 1.036 | 122.0 | 0.642 | 0.0471 | 0.1051 | 8 | 11.530 | 2.54e-15 | 5.56e-14 | 4.24e-13 | 3.03e-11 | 1.8e-16 |
| 8-loaded-0.017 | paired | 2,400 | 4 | 0.984 | 117.9 | 0.639 | 0.0359 | 0.0391 | 5 | 7.206 | 6.83e-15 | 5.59e-14 | 3.3e-13 | 4.37e-11 | 1.61e-16 |
| 12-pec-0.017 | dense | 1,800 | 4 | 3.851 | 195.9 | 2.603 | 0.6630 | 0.2480 | 1 | 51.847 | 5.44e-15 | 0 | 0 | 0 | 0 |
| 12-pec-0.017 | cyclic | 1,800 | 4 | 0.611 | 103.8 | 0.212 | 0.1029 | 0.0356 | 12 | 4.327 | 4.37e-15 | 2.65e-14 | 1.81e-13 | 2.39e-09 | 2.37e-16 |
| 12-pec-0.017 | paired | 1,800 | 4 | 0.801 | 102.0 | 0.246 | 0.0468 | 0.1410 | 7 | 2.524 | 5.2e-15 | 2.44e-14 | 2.88e-13 | 2.73e-09 | 2.18e-16 |

## Reproduce

Retained fields in [lobes_mini](lobes_mini.jsonl), [lobes_full](lobes_full.jsonl).

~~~bash
mkdir -p scratch
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
(
  nice -n 19 python -m checks.lobe_trial 3 pec dense --threads 1 --h 0.036 --raw || exit
  nice -n 19 python -m checks.lobe_trial 3 pec cyclic --threads 1 --h 0.036 --raw || exit
  nice -n 19 python -m checks.lobe_trial 3 pec paired --threads 1 --h 0.036 --raw || exit
  nice -n 19 python -m checks.lobe_trial 3 pec dense --threads 1 --h 0.036 || exit
  nice -n 19 python -m checks.lobe_trial 3 pec cyclic --threads 1 --h 0.036 || exit
  nice -n 19 python -m checks.lobe_trial 3 pec paired --threads 1 --h 0.036 || exit
) >results/lobes_mini.jsonl
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
(
  python -m checks.lobe_trial 3 pec dense --threads 4 --h 0.017 || exit
  python -m checks.lobe_trial 3 pec cyclic --threads 4 --h 0.017 || exit
  python -m checks.lobe_trial 3 pec paired --threads 4 --h 0.017 || exit
  python -m checks.lobe_trial 4 pec dense --threads 4 --h 0.017 || exit
  python -m checks.lobe_trial 4 pec cyclic --threads 4 --h 0.017 || exit
  python -m checks.lobe_trial 4 pec paired --threads 4 --h 0.017 || exit
  python -m checks.lobe_trial 5 loaded dense --threads 4 --h 0.017 || exit
  python -m checks.lobe_trial 5 loaded cyclic --threads 4 --h 0.017 || exit
  python -m checks.lobe_trial 5 loaded paired --threads 4 --h 0.017 || exit
  python -m checks.lobe_trial 6 sheet dense --threads 4 --h 0.017 || exit
  python -m checks.lobe_trial 6 sheet cyclic --threads 4 --h 0.017 || exit
  python -m checks.lobe_trial 6 sheet paired --threads 4 --h 0.017 || exit
  python -m checks.lobe_trial 7 pec dense --threads 4 --h 0.017 || exit
  python -m checks.lobe_trial 7 pec cyclic --threads 4 --h 0.017 || exit
  python -m checks.lobe_trial 7 pec paired --threads 4 --h 0.017 || exit
  python -m checks.lobe_trial 8 loaded dense --threads 4 --h 0.017 || exit
  python -m checks.lobe_trial 8 loaded cyclic --threads 4 --h 0.017 || exit
  python -m checks.lobe_trial 8 loaded paired --threads 4 --h 0.017 || exit
  python -m checks.lobe_trial 12 pec dense --threads 4 --h 0.017 || exit
  python -m checks.lobe_trial 12 pec cyclic --threads 4 --h 0.017 || exit
  python -m checks.lobe_trial 12 pec paired --threads 4 --h 0.017 || exit
) >results/lobes_full.jsonl
python -m checks.lobe_report --all
~~~
