# Fractions of Cartesian cells occupied by each material

Compare the earlier transverse sampling with direct integration of clipped planar triangles. On shared faces the earlier routine could accept different transverse orders for neighboring materials. The sum could exceed one even for a valid interface. These tests measure the geometry integration before any material homogenization or field solve.

Linux x64 on AMD EPYC 9V74 80-Core Processor with a four-core quota. Each row uses one worker in a fresh low-priority process with other simultaneous jobs. Time the complete geometry fraction kernel, including the Python to native interface. Give median wall seconds over 3 calls, total CPU seconds for those calls and reproducibility checks, and peak process RSS. Contention changes the wall times.

Use a cube of 48 cells per side. Block and partial have an analytic intersection volume in each cell, with partial extending past both ends of the grid. Post subtracts an interior opening. Simplex has three unequal intercepts. Tetra permutes its axes. Integrate the positive-part cubic by inclusion and exclusion at all cell corners after clamping to the lower simplex planes. For shell, check only the total signed volume of the closed sphere tessellation.

Order counts transverse midpoints along each axis. Exact integrates linear height over clipped polygons in double precision. Relative total is the signed volume discrepancy divided by the control volume. L1 divides the sum of absolute cell differences by that same volume. Maximum is the largest absolute fraction error. Missing counts cells occupied by more than 1e−8 of a cell but computed at or below 1e−10. A low total error alone can hide missing cells.

| Case | Faces | Order | Median s | CPU s | MiB | Relative total | L1 | Maximum | Missing |
|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|
| block | 12 | 4 | 0.063535 | 0.12518 | 69.6 | -0.00014544 | 0.0056054 | 0.114 | 1290 |
| block | 12 | 8 | 0.033910 | 0.10440 | 77.9 | -0.00014544 | 0.002491 | 0.049 | 1290 |
| block | 12 | 16 | 0.133948 | 0.56030 | 112.0 | -7.2485e-05 | 0.0012015 | 0.0225 | 0 |
| block | 12 | Exact | 0.006489 | 0.02355 | 68.6 | 0 | 6.7872e-19 | 2.2204e-16 | 0 |
| partial | 12 | 4 | 0.023053 | 0.08275 | 69.0 | 0.0019497 | 0.0019497 | 0.03 | 0 |
| partial | 12 | 8 | 0.021391 | 0.06456 | 75.2 | 0.0019497 | 0.0019497 | 0.03 | 0 |
| partial | 12 | 16 | 0.129371 | 0.38794 | 102.1 | 0.0019497 | 0.0019497 | 0.03 | 0 |
| partial | 12 | Exact | 0.008955 | 0.02418 | 68.4 | 0 | 2.5054e-19 | 1.1102e-16 | 0 |
| simplex | 4 | 4 | 0.004190 | 0.01450 | 70.4 | 0.012588 | 0.013228 | 0.10894 | 258 |
| simplex | 4 | 8 | 0.025344 | 0.08393 | 75.7 | -0.0060753 | 0.0062164 | 0.053 | 133 |
| simplex | 4 | 16 | 0.162821 | 0.53052 | 105.5 | -0.0011389 | 0.0026668 | 0.027 | 66 |
| simplex | 4 | Exact | 0.009414 | 0.02682 | 69.7 | 0 | 2.205e-16 | 4.5519e-15 | 0 |
| shell | 5120 | 4 | 0.786477 | 2.04238 | 67.8 | 1.2184e-05 | — | — | — |
| shell | 5120 | 8 | 0.765342 | 2.12536 | 67.8 | 8.1388e-06 | — | — | — |
| shell | 5120 | 16 | 0.763007 | 2.79309 | 67.6 | 4.7552e-07 | — | — | — |
| shell | 5120 | Exact | 0.042630 | 0.16036 | 67.7 | 6.1544e-15 | — | — | — |
| post | 24 | 4 | 0.014560 | 0.05060 | 68.5 | 0.0016939 | 0.0016939 | 0.07 | 0 |
| post | 24 | 8 | 0.021335 | 0.06843 | 73.7 | -0.0010378 | 0.0013418 | 0.055 | 0 |
| post | 24 | 16 | 0.116759 | 0.32983 | 94.9 | 0.00032809 | 0.00032809 | 0.01 | 0 |
| post | 24 | Exact | 0.016972 | 0.04655 | 68.6 | 1.7146e-16 | 1.7689e-16 | 7.1054e-15 | 0 |
| tetra | 4 | 4 | 0.009030 | 0.02415 | 70.0 | 0.0037638 | 0.0080405 | 0.077834 | 252 |
| tetra | 4 | 8 | 0.025398 | 0.10429 | 76.8 | -0.0061042 | 0.0062337 | 0.053 | 129 |
| tetra | 4 | 16 | 0.087879 | 0.33831 | 108.8 | -0.0011682 | 0.0026861 | 0.03 | 64 |
| tetra | 4 | Exact | 0.014744 | 0.04276 | 69.6 | -1.4318e-16 | 2.6263e-16 | 5.5511e-15 | 0 |

## Repeat

Use [the original rule](../checks/cell_samples.py) for historical samples and the packaged library for exact rows. See the [unit tests](../checks/test_cells.py) for permutation and subdivision checks.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for sample in 4 8 16; do
  for case in block partial simplex shell post tetra; do
    nice -n 19 python -m checks.cell_measure "$case" "$sample" || exit
  done
done >results/cell_samples.jsonl
for sample in 0; do
  for case in block partial simplex shell post tetra; do
    nice -n 19 python -m checks.cell_measure "$case" "$sample" || exit
  done
done >results/cell_exact.jsonl
python -m unittest checks.test_cells
python -m checks.clip_report
~~~
