# Redundant CAD rings and spurious cross-polar fields

Linux x64 on AMD EPYC 9V74 80-Core Processor, 4 native and BLAS threads, four-core quota. One process per case. Use the same standard targets, material laws and circular GHOST controls as [COMPETE](COMPETE.md). These are full 3-D solves on polygonal wedges with 80 input sides. Azimuth zero is a mirror plane. Take 145 directions through the poles. The angular error refers to the circular control and includes the difference between polygon and circle. The copolar floor is −40 dB relative to the joint reference peak. Keep [all amplitudes](straight_fields.csv) and [every copolar change over 1 dB](straight_misses.csv).

## Overresolved straight edges

Subdivide each original meridian segment uniformly at a specified maximum edge length. Each sample makes another circumferential strip in the input. Raw preserves this sampling. Trial first replaces a path by one straight segment when successive displacements have positive dot product, every interior vertex has degree two away from the axis and both incident labels agree. Keep poles, material changes, corners and junctions. Require local and whole-path deviations at most 256 times double precision machine epsilon times the largest meridian extent. Also require a monotone projection over at least three original strips with at least 1.5 times the needed segment count. The normal wavelength and grading rules then apply.

| Shape | Method | GHz | Input mm | CAD faces | Strips in | Strips out | Chains | Largest deviation m |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|
| fin | raw | 1.7 | 3.8 | 8,480 | 54 | 54 | 0 | 0 |
| fin | trial | 1.7 | 3.8 | 8,480 | 54 | 4 | 2 | 1.251e-18 |
| washer | raw | 1.8 | 5 | 11,360 | 72 | 72 | 0 | 0 |
| washer | trial | 1.8 | 5 | 11,360 | 72 | 7 | 6 | 7.286e-17 |
| skirt | raw | 2.15 | 5 | 10,720 | 68 | 68 | 0 | 0 |
| skirt | trial | 2.15 | 5 | 10,720 | 68 | 39 | 5 | 4.142e-15 |
| channel | raw | 1.63 | 7 | 16,000 | 101 | 101 | 0 | 0 |
| channel | trial | 1.63 | 7 | 16,000 | 101 | 7 | 6 | 1.499e-16 |
| disk-loaded | raw | 1.7 | 3.8 | 8,480 | 54 | 54 | 0 | 0 |
| disk-loaded | trial | 1.7 | 3.8 | 8,480 | 54 | 4 | 2 | 1.251e-18 |

## Symmetry of the triangular supports

Original alternates the diagonal from one meridian interval to the next. It preserves cyclic symmetry and can break mirror symmetry. Paired reflects the alternate wedges through their bisectors. The face count stays constant and the rotational group order halves. Centers replaces both triangles of a trapezoid with four triangles about their common centroid. Keep pole fans. The full rotational symmetry remains. The last two methods verify a material-preserving face permutation through a meridian ray. The symmetry checks are included in their times. None of the trials sets a scattered amplitude to zero after the solve. Each uses the shared BLAS dispatch from [POOL](POOL.md). Brief lower-priority geometry tests ran during the large disk trials.

Public builds the four triangles directly in the solver with `mirror_rings=true`. Centers first builds the ordinary mesh and splits its diagonals in a separate pass. It also checks the entire permutation after that split. Expect a different face order.

## Cost and leakage

Wall s covers mesh preparation and all field evaluations. MiB is peak process RSS. Rows per mode gives the width of each factor. Count sectors before discarding unexcited modes. Cross is the largest VH or HV in meters, with its fraction of the co-polar GHOST peak. A small linear residual can coexist with symmetry leakage.

| Run | Currents | Sectors | Rows per mode | s | CPU s | MiB | Residual | Cross m | Cross / peak |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fin-line-raw-0.0038 | 25,440 | 80 | 318 | 5.010 | 11.730 | 424.9 | 7.44e-14 | 7.344e-06 | 4.136e-05 |
| fin-line-trial-0.0038 | 15,840 | 80 | 198 | 2.621 | 4.915 | 304.5 | 4.55e-14 | 7.701e-06 | 4.337e-05 |
| washer-line-raw-0.005 | 17,040 | 80 | 213 | 2.647 | 5.317 | 313.2 | 3.01e-14 | 1.033e-05 | 4.882e-05 |
| washer-line-trial-0.005 | 11,520 | 80 | 144 | 1.863 | 3.499 | 240.8 | 1.92e-14 | 1.055e-05 | 4.986e-05 |
| skirt-line-raw-0.005 | 16,080 | 80 | 201 | 2.246 | 4.901 | 304.8 | 4.58e-14 | 1.877e-05 | 0.0001099 |
| skirt-line-trial-0.005 | 14,160 | 80 | 177 | 2.326 | 4.816 | 287.9 | 3.84e-14 | 1.896e-05 | 0.000111 |
| channel-line-raw-0.007 | 24,000 | 80 | 300 | 4.243 | 9.467 | 398.7 | 1.97e-14 | 1.343e-05 | 0.0001134 |
| channel-line-trial-0.007 | 14,400 | 80 | 180 | 2.474 | 4.802 | 286.7 | 1.16e-14 | 1.59e-05 | 0.0001342 |
| disk-loaded-line-raw-0.0038 | 50,880 | 80 | 636 | 6.897 | 19.540 | 1020.1 | 4.54e-15 | 1.705e-05 | 0.0001702 |
| disk-loaded-line-trial-0.0038 | 31,680 | 80 | 396 | 5.881 | 13.018 | 525.0 | 5.03e-15 | 1.36e-05 | 0.0001357 |
| fin-mirror-original | 15,360 | 80 | 192 | 2.395 | 4.548 | 292.7 | 3.74e-14 | 1.036e-05 | 5.834e-05 |
| fin-mirror-paired | 15,360 | 40 | 384 | 3.237 | 7.695 | 369.5 | 5.13e-14 | 2.911e-16 | 1.64e-15 |
| fin-mirror-centers | 30,240 | 80 | 378 | 5.979 | 15.601 | 534.6 | 6.66e-14 | 2.918e-16 | 1.643e-15 |
| duct-mirror-original | 14,880 | 80 | 186 | 2.343 | 5.346 | 294.6 | 5.17e-15 | 2.276e-05 | 0.0001578 |
| duct-mirror-paired | 14,880 | 40 | 372 | 3.071 | 8.833 | 365.6 | 1e-14 | 1.178e-15 | 8.166e-15 |
| duct-mirror-centers | 29,520 | 80 | 369 | 4.573 | 12.400 | 534.7 | 8.04e-15 | 2.271e-16 | 1.575e-15 |
| washer-mirror-original | 11,520 | 80 | 144 | 1.315 | 3.231 | 237.4 | 1.94e-14 | 1.055e-05 | 4.986e-05 |
| washer-mirror-paired | 11,520 | 40 | 288 | 2.299 | 5.409 | 254.9 | 2.45e-14 | 7.812e-16 | 3.693e-15 |
| washer-mirror-centers | 22,800 | 80 | 285 | 3.397 | 8.184 | 376.4 | 3.57e-14 | 1.366e-15 | 6.456e-15 |
| skirt-mirror-original | 11,280 | 80 | 141 | 1.475 | 3.322 | 241.9 | 2.84e-14 | 1.93e-05 | 0.000113 |
| skirt-mirror-paired | 11,280 | 40 | 282 | 3.029 | 7.990 | 258.2 | 1.72e-14 | 6.21e-16 | 3.636e-15 |
| skirt-mirror-centers | 22,320 | 80 | 279 | 2.826 | 7.298 | 376.2 | 3.27e-14 | 1.272e-15 | 7.449e-15 |
| channel-mirror-original | 14,400 | 80 | 180 | 1.632 | 3.875 | 282.2 | 1.2e-14 | 1.59e-05 | 0.0001342 |
| channel-mirror-paired | 14,400 | 40 | 360 | 2.530 | 6.712 | 332.4 | 1.23e-14 | 7.684e-15 | 6.487e-14 |
| channel-mirror-centers | 28,560 | 80 | 357 | 4.040 | 10.161 | 491.9 | 5.69e-14 | 1.375e-14 | 1.161e-13 |
| disk-loaded-mirror-original | 30,720 | 80 | 384 | 5.872 | 14.933 | 496.3 | 4.38e-15 | 2.048e-05 | 0.0002044 |
| disk-loaded-mirror-paired | 30,720 | 40 | 768 | 9.868 | 28.489 | 951.4 | 4.27e-15 | 1.486e-16 | 1.483e-15 |
| disk-loaded-mirror-centers | 60,480 | 80 | 756 | 20.247 | 59.960 | 1333.7 | 6.09e-15 | 1.517e-16 | 1.514e-15 |
| disk-capacitive-mirror-original | 30,720 | 80 | 384 | 5.922 | 13.951 | 498.1 | 3.41e-14 | 4.437e-06 | 3.225e-05 |
| disk-capacitive-mirror-paired | 30,720 | 40 | 768 | 8.407 | 23.243 | 866.3 | 3.9e-14 | 2.755e-16 | 2.003e-15 |
| disk-capacitive-mirror-centers | 60,480 | 80 | 756 | 14.520 | 42.304 | 1277.2 | 5.38e-14 | 3.128e-16 | 2.274e-15 |
| washer-inductive-mirror-original | 23,040 | 80 | 288 | 2.284 | 6.401 | 334.3 | 2.22e-14 | 6.067e-05 | 0.0004926 |
| washer-inductive-mirror-paired | 23,040 | 40 | 576 | 4.080 | 11.897 | 558.0 | 3.07e-14 | 1.067e-15 | 8.661e-15 |
| washer-inductive-mirror-centers | 45,600 | 80 | 570 | 7.282 | 21.980 | 846.1 | 4.83e-14 | 1.857e-15 | 1.508e-14 |
| fin-mirror-public | 30,240 | 80 | 378 | 8.167 | 19.284 | 535.3 | 8.06e-14 | 3.895e-16 | 2.193e-15 |
| duct-mirror-public | 29,520 | 80 | 369 | 8.942 | 24.252 | 534.6 | 8.73e-15 | 3.523e-16 | 2.443e-15 |
| washer-mirror-public | 22,800 | 80 | 285 | 4.322 | 11.327 | 379.3 | 4.31e-14 | 1.46e-15 | 6.899e-15 |
| skirt-mirror-public | 22,320 | 80 | 279 | 3.257 | 7.918 | 378.9 | 2.9e-14 | 1.05e-15 | 6.148e-15 |
| channel-mirror-public | 28,560 | 80 | 357 | 4.324 | 10.548 | 492.5 | 1.6e-14 | 1.427e-14 | 1.205e-13 |
| disk-loaded-mirror-public | 60,480 | 80 | 756 | 15.680 | 46.176 | 1327.9 | 4.66e-15 | 1.925e-16 | 1.921e-15 |
| disk-capacitive-mirror-public | 60,480 | 80 | 756 | 17.328 | 50.989 | 1273.4 | 5.08e-14 | 2.834e-16 | 2.06e-15 |
| washer-inductive-mirror-public | 45,600 | 80 | 570 | 11.007 | 33.873 | 848.1 | 3.38e-14 | 1.917e-15 | 1.557e-14 |

## Accuracy against GHOST

| Run | Through floor | Within 1 dB | >3 | Worst dB | Weak >3 | Weak dB | ΔF / peak |
|:---|---:|---:|---:|---:|---:|---:|---:|
| fin-line-raw-0.0038 | 267 | 100.00% | 0 | 0.6074 | 0 | 2.133 | 0.001941 |
| fin-line-trial-0.0038 | 267 | 100.00% | 0 | 0.6156 | 0 | 2.212 | 0.002022 |
| washer-line-raw-0.005 | 290 | 100.00% | 0 | 0.1146 | 0 | 0 | 0.002317 |
| washer-line-trial-0.005 | 290 | 100.00% | 0 | 0.1235 | 0 | 0 | 0.002371 |
| skirt-line-raw-0.005 | 290 | 100.00% | 0 | 0.4555 | 0 | 0 | 0.003888 |
| skirt-line-trial-0.005 | 290 | 100.00% | 0 | 0.4564 | 0 | 0 | 0.003908 |
| channel-line-raw-0.007 | 290 | 100.00% | 0 | 0.1711 | 0 | 0 | 0.01939 |
| channel-line-trial-0.007 | 290 | 100.00% | 0 | 0.2088 | 0 | 0 | 0.02161 |
| disk-loaded-line-raw-0.0038 | 290 | 100.00% | 0 | 0.1414 | 0 | 0 | 0.001128 |
| disk-loaded-line-trial-0.0038 | 290 | 100.00% | 0 | 0.1665 | 0 | 0 | 0.001196 |
| fin-mirror-original | 267 | 100.00% | 0 | 0.7567 | 2 | 3.192 | 0.002299 |
| fin-mirror-paired | 267 | 100.00% | 0 | 0.8047 | 2 | 3.481 | 0.002314 |
| fin-mirror-centers | 267 | 100.00% | 0 | 0.5133 | 0 | 2.03 | 0.001914 |
| duct-mirror-original | 290 | 100.00% | 0 | 0.6963 | 0 | 0 | 0.007609 |
| duct-mirror-paired | 290 | 100.00% | 0 | 0.7068 | 0 | 0 | 0.007693 |
| duct-mirror-centers | 290 | 100.00% | 0 | 0.4324 | 0 | 0 | 0.006135 |
| washer-mirror-original | 290 | 100.00% | 0 | 0.1235 | 0 | 0 | 0.002371 |
| washer-mirror-paired | 290 | 100.00% | 0 | 0.1371 | 0 | 0 | 0.00279 |
| washer-mirror-centers | 290 | 100.00% | 0 | 0.08378 | 0 | 0 | 0.001735 |
| skirt-mirror-original | 290 | 100.00% | 0 | 0.4592 | 0 | 0 | 0.003978 |
| skirt-mirror-paired | 290 | 100.00% | 0 | 0.4425 | 0 | 0 | 0.003742 |
| skirt-mirror-centers | 290 | 100.00% | 0 | 0.3036 | 0 | 0 | 0.002567 |
| channel-mirror-original | 290 | 100.00% | 0 | 0.2088 | 0 | 0 | 0.02161 |
| channel-mirror-paired | 290 | 100.00% | 0 | 0.2687 | 0 | 0 | 0.02963 |
| channel-mirror-centers | 290 | 100.00% | 0 | 0.1544 | 0 | 0 | 0.009689 |
| disk-loaded-mirror-original | 290 | 100.00% | 0 | 0.2188 | 0 | 0 | 0.001316 |
| disk-loaded-mirror-paired | 290 | 100.00% | 0 | 0.2344 | 0 | 0 | 0.001322 |
| disk-loaded-mirror-centers | 290 | 100.00% | 0 | 0.1235 | 0 | 0 | 0.001223 |
| disk-capacitive-mirror-original | 257 | 100.00% | 0 | 0.6721 | 0 | 2.341 | 0.00384 |
| disk-capacitive-mirror-paired | 257 | 100.00% | 0 | 0.6384 | 0 | 2.235 | 0.003623 |
| disk-capacitive-mirror-centers | 257 | 100.00% | 0 | 0.4977 | 0 | 2.117 | 0.002838 |
| washer-inductive-mirror-original | 290 | 100.00% | 0 | 0.3135 | 0 | 0 | 0.04915 |
| washer-inductive-mirror-paired | 290 | 100.00% | 0 | 0.3268 | 0 | 0 | 0.04971 |
| washer-inductive-mirror-centers | 290 | 100.00% | 0 | 0.1759 | 0 | 0 | 0.03064 |
| fin-mirror-public | 267 | 100.00% | 0 | 0.5133 | 0 | 2.03 | 0.001914 |
| duct-mirror-public | 290 | 100.00% | 0 | 0.4324 | 0 | 0 | 0.006135 |
| washer-mirror-public | 290 | 100.00% | 0 | 0.08378 | 0 | 0 | 0.001735 |
| skirt-mirror-public | 290 | 100.00% | 0 | 0.3036 | 0 | 0 | 0.002567 |
| channel-mirror-public | 290 | 100.00% | 0 | 0.1544 | 0 | 0 | 0.009689 |
| disk-loaded-mirror-public | 290 | 100.00% | 0 | 0.1235 | 0 | 0 | 0.001223 |
| disk-capacitive-mirror-public | 257 | 100.00% | 0 | 0.4977 | 0 | 2.117 | 0.002838 |
| washer-inductive-mirror-public | 290 | 100.00% | 0 | 0.1759 | 0 | 0 | 0.03064 |

The public option ran 8 cases. The worst of 2,264 samples through the floor differed by 0.5133 dB. Among 56 weaker samples the worst difference was 2.1173 dB. The maximum cross-polar leakage was 1.427e-14 m. Every case is a rotational shape with a principal mirror cut. A small cross field in that cut cannot establish accuracy at other angles or validate strong surface waves. The diagnostic alerts below still apply.

## Alerts and refusals

* washer-mirror-paired. Exterior fields fail to cancel inside the body (maximum 0.187 times the incident field). Check mesh resolution, resonances and material interfaces
* channel-mirror-paired. Exterior fields fail to cancel inside the body (maximum 0.195 times the incident field). Check mesh resolution, resonances and material interfaces
* disk-capacitive-mirror-original. Surface waves may return from the rims. Check a finer mesh
* disk-capacitive-mirror-paired. Surface waves may return from the rims. Check a finer mesh
* disk-capacitive-mirror-centers. Surface waves may return from the rims. Check a finer mesh
* washer-inductive-mirror-original. Surface waves may return from the rims. Check a finer mesh
* washer-inductive-mirror-paired. Surface waves may return from the rims. Check a finer mesh
* washer-inductive-mirror-paired. Exterior fields fail to cancel inside the body (maximum 0.319 times the incident field). Check mesh resolution, resonances and material interfaces
* washer-inductive-mirror-centers. Surface waves may return from the rims. Check a finer mesh
* disk-capacitive-mirror-public. Surface waves may return from the rims. Check a finer mesh
* washer-inductive-mirror-public. Surface waves may return from the rims. Check a finer mesh
* washer-inductive-mirror-public. Exterior fields fail to cancel inside the body (maximum 0.36 times the incident field). Check mesh resolution, resonances and material interfaces

## Reproduce

Use Bash from tools/FULL_WAVE. Restore the GHOST controls from the stored complex fields. For the independent calculations see [COMPETE](COMPETE.md). To rebuild the comparison using stored fields only, run the final command without `--collect`.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
python -m checks.restore_rings
(
  python -m checks.straight fin 0.0038 raw || exit
  python -m checks.straight fin 0.0038 trial || exit
  python -m checks.straight washer 0.005 raw || exit
  python -m checks.straight washer 0.005 trial || exit
  python -m checks.straight skirt 0.005 raw || exit
  python -m checks.straight skirt 0.005 trial || exit
  python -m checks.straight channel 0.007 raw || exit
  python -m checks.straight channel 0.007 trial || exit
  python -m checks.straight disk-loaded 0.0038 raw || exit
  python -m checks.straight disk-loaded 0.0038 trial || exit
) >results/straight.jsonl
(
  python -m checks.dihedral fin original || exit
  python -m checks.dihedral fin paired || exit
  python -m checks.dihedral fin centers || exit
  python -m checks.dihedral duct original || exit
  python -m checks.dihedral duct paired || exit
  python -m checks.dihedral duct centers || exit
  python -m checks.dihedral washer original || exit
  python -m checks.dihedral washer paired || exit
  python -m checks.dihedral washer centers || exit
  python -m checks.dihedral skirt original || exit
  python -m checks.dihedral skirt paired || exit
  python -m checks.dihedral skirt centers || exit
  python -m checks.dihedral channel original || exit
  python -m checks.dihedral channel paired || exit
  python -m checks.dihedral channel centers || exit
  python -m checks.dihedral disk-loaded original || exit
  python -m checks.dihedral disk-loaded paired || exit
  python -m checks.dihedral disk-loaded centers || exit
  python -m checks.dihedral disk-capacitive original || exit
  python -m checks.dihedral disk-capacitive paired || exit
  python -m checks.dihedral disk-capacitive centers || exit
  python -m checks.dihedral washer-inductive original || exit
  python -m checks.dihedral washer-inductive paired || exit
  python -m checks.dihedral washer-inductive centers || exit
) >results/dihedral.jsonl
(
  python -m checks.dihedral fin public || exit
  python -m checks.dihedral duct public || exit
  python -m checks.dihedral washer public || exit
  python -m checks.dihedral skirt public || exit
  python -m checks.dihedral channel public || exit
  python -m checks.dihedral disk-loaded public || exit
  python -m checks.dihedral disk-capacitive public || exit
  python -m checks.dihedral washer-inductive public || exit
) >results/ring_public.jsonl
python -m checks.ring_geometry_report --collect results/straight.jsonl results/dihedral.jsonl results/ring_public.jsonl
~~~
