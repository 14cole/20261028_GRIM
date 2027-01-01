# Rotations on noncircular bodies

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota. Each trial has a fresh process. The 36 mm cases ran on one lower-priority worker during a separate benchmark. The 17 mm tests use four native and BLAS workers. Time covers mesh discovery, replication, incident testing, matrix, factors, substitution, residuals and far fields. Peak process MiB also includes control I/O and any extra covariance test.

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

## Reproduce

Retained fields in [lobes_mini](lobes_mini.jsonl).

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
python -m checks.lobe_report
~~~
