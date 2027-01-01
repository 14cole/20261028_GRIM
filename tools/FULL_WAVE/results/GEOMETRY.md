# Geometry changes between input and solution mesh

Four open sheets measure 240 by 150 mm with 8,000 original triangles, at 2 GHz. The sheet impedance is 65 + 4j Ω. The seam separates it from a region with 210 − 18j Ω. Bump is a shallow Gaussian cap. Beads has ridges and a depression. Crease is a low triangular ridge. See the [exact geometry script](../checks/displacement_trial.py). The light profile intentionally lowers the survey minimum to 125. These plans carry an additional coarse-resolution warning.

The 0.08-radian criterion is unchanged. A sliding seam can keep every new triangle center on the original sheet. New tests project vertices, centers and edge midpoints in both directions. Repeat on rim segments within each named boundary, including material seams. This check cannot bound the unsampled distance or the field error. It sees the specified triangulation, including any facets in a curved shape.

## Initial plans

Linux x64 on AMD EPYC 9V74 80-Core Processor, 1 BLAS and kernel worker at low priority sharing the host with a four-core sweep. Fresh process for every case. MiB gives peak process RSS. Total wall time covers advance planning alone for plans and includes the solver and field save for actual sweeps. Audit is the cost in seconds of the bidirectional test alone, included in total. Center is the previous one-way displacement check on new centroids. In → mesh and mesh → in include both surface and rim tests. Report all three in one-way phase radians in air. Site indicates the source location of the larger distance.

| Shape | Profile | GHz | Currents | Plan | Wall s | MiB | Audit s | Center | In → mesh | Mesh → in | Site | Old alarm | New alarm |
|:---|:---|---:|---:|:---|---:|---:|---:|---:|---:|---:|:---|:---|:---|
| bump | light | 2 | 152 | yes | 1.80 | 76.7 | 0.0510 | 0.078757 | 0.10973 | 0.090559 | vertex | no | yes |
| beads | light | 2 | 144 | yes | 1.41 | 76.5 | 0.0197 | 0.10518 | 0.14945 | 0.13272 | midpoint | yes | yes |
| crease | light | 2 | 153 | yes | 2.16 | 79.3 | 0.0241 | 0.054289 | 0.078703 | 0.054972 | vertex | no | no |
| seam | light | 2 | 143 | yes | 1.26 | 79.4 | 0.0149 | 0 | 0.12893 | 0.12394 | rim_vertex | no | yes |

## Production meshes

Linux x64 on AMD EPYC 9V74 80-Core Processor, 4 BLAS and kernel workers on a four-core quota. Fresh process for every case. MiB gives peak process RSS. Total wall time covers advance planning alone for plans and includes the solver and field save for actual sweeps. Audit is the cost in seconds of the bidirectional test alone, included in total. Center is the previous one-way displacement check on new centroids. In → mesh and mesh → in include both surface and rim tests. Report all three in one-way phase radians in air. Site indicates the source location of the larger distance.

| Shape | Profile | GHz | Currents | Plan | Wall s | MiB | Audit s | Center | In → mesh | Mesh → in | Site | Old alarm | New alarm |
|:---|:---|---:|---:|:---|---:|---:|---:|---:|---:|---:|:---|:---|:---|
| bump | light | 2 | 152 | no | 1.55 | 83.9 | 0.0205 | 0.078757 | 0.10973 | 0.090559 | vertex | no | yes |
| bump | survey | 2 | 1,026 | no | 3.27 | 170.5 | 0.0249 | 0.040326 | 0.042953 | 0.040326 | vertex | no | no |
| bump | standard | 2 | 2,940 | no | 10.26 | 367.7 | 0.0302 | 0.0059179 | 0.0084371 | 0.012813 | vertex | no | no |
| bump | fine | 2 | 5,072 | no | 29.47 | 817.0 | 0.0656 | 0.0042835 | 0.0064067 | 0.0072328 | vertex | no | no |
| beads | light | 2 | 144 | no | 1.43 | 83.9 | 0.0224 | 0.10518 | 0.14945 | 0.13272 | midpoint | yes | yes |
| beads | survey | 2 | 1,067 | no | 3.25 | 170.2 | 0.0400 | 0.048195 | 0.065555 | 0.067415 | midpoint | no | no |
| beads | standard | 2 | 2,878 | no | 6.97 | 358.9 | 0.0489 | 0.01923 | 0.028108 | 0.031008 | midpoint | no | no |
| beads | fine | 2 | 5,045 | no | 32.55 | 811.7 | 0.0405 | 0.014429 | 0.018 | 0.016688 | vertex | no | no |
| crease | light | 2 | 153 | no | 2.37 | 80.5 | 0.0198 | 0.054289 | 0.078703 | 0.054972 | vertex | no | no |
| crease | survey | 2 | 1,066 | no | 3.37 | 112.4 | 0.0255 | 0.023938 | 0.031548 | 0.028868 | vertex | no | no |
| crease | standard | 2 | 2,947 | no | 10.03 | 223.4 | 0.0325 | 0.016575 | 0.018595 | 0.017841 | midpoint | no | no |
| crease | fine | 2 | 5,654 | no | 18.68 | 465.6 | 0.0695 | 0.010388 | 0.013903 | 0.011804 | vertex | no | no |
| seam | light | 2 | 143 | no | 1.83 | 84.7 | 0.0223 | 0 | 0.12893 | 0.12394 | rim_vertex | no | yes |
| seam | survey | 2 | 1,061 | no | 6.45 | 169.1 | 0.0323 | 0 | 0.018975 | 0.018564 | vertex | no | no |
| seam | standard | 2 | 2,947 | no | 22.02 | 365.4 | 0.0358 | 0 | 0.0063377 | 0.0056085 | vertex | no | no |
| seam | fine | 2 | 5,414 | no | 29.00 | 906.9 | 0.0392 | 0 | 0.00079373 | 0.00046589 | vertex | no | no |
| rocket | coarse | 1.5 | 6,612 | yes | 1.42 | 78.2 | 0.0293 | 0.051696 | 0.062845 | 0.069248 | midpoint | no | no |
| rocket | default | 1.5 | 14,544 | yes | 2.45 | 81.5 | 0.0950 | 0.048589 | 0.059438 | 0.064541 | midpoint | no | no |
| rocket | tight | 1.5 | 27,180 | yes | 2.19 | 89.7 | 0.0777 | 0.023036 | 0.029759 | 0.032281 | vertex | no | no |
| rocket | coarse | 3 | 24,744 | yes | 2.32 | 85.9 | 0.0757 | 0.044967 | 0.057941 | 0.061965 | midpoint | no | no |
| rocket | default | 3 | 44,748 | yes | 4.11 | 101.1 | 0.1446 | 0.027681 | 0.040715 | 0.043857 | vertex | no | no |
| rocket | tight | 3 | 94,488 | yes | 9.36 | 134.6 | 0.3652 | 0.015198 | 0.027254 | 0.027519 | midpoint | no | no |
| rocket | coarse | 4 | 37,488 | yes | 4.16 | 95.2 | 0.1023 | 0.046985 | 0.059505 | 0.063476 | midpoint | no | no |
| rocket | default | 4 | 78,852 | yes | 8.45 | 124.3 | 0.2516 | 0.040944 | 0.043032 | 0.054293 | midpoint | no | no |
| rocket | tight | 4 | 147,348 | yes | 11.14 | 166.4 | 0.5127 | 0.037884 | 0.041729 | 0.04377 | midpoint | no | no |

## Field sensitivity

Check [all four amplitudes](displacement_fields.csv) at three elevations and 120 azimuths per sheet at 2 GHz. For the rocket plans, use the [current survey, default and tight field grids](CURRENT.md) and both co-polar channels only. The comparisons use fine for each sheet and tight for the rocket. Separate samples through and below −40 dB from the reference peak. ΔF is the largest complex discrepancy as a fraction of peak. A changed geometry is one possible source of these differences. Basis and quadrature errors also change. There is no exact field control.

| Shape | Profile | GHz | Alarm | Through | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak dB | ΔF |
|:---|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| bump | light | 2 | yes | 1360 | 68.97% | 70 | 12.87 | 80 | 28 | 15.34 | 0.1223 |
| bump | survey | 2 | no | 1360 | 98.68% | 1 | 4.317 | 80 | 2 | 3.351 | 0.01876 |
| bump | standard | 2 | no | 1360 | 99.78% | 0 | 1.733 | 80 | 1 | 3.341 | 0.007013 |
| beads | light | 2 | yes | 1399 | 51.39% | 141 | 25.08 | 41 | 33 | 16.91 | 0.1258 |
| beads | survey | 2 | no | 1399 | 96.57% | 8 | 6.043 | 41 | 12 | 9.598 | 0.02346 |
| beads | standard | 2 | no | 1399 | 99.64% | 0 | 1.292 | 41 | 0 | 1.478 | 0.006852 |
| crease | light | 2 | no | 1367 | 61.16% | 44 | 12.78 | 73 | 19 | 15.37 | 0.1007 |
| crease | survey | 2 | no | 1367 | 97.66% | 0 | 2.799 | 73 | 4 | 10.91 | 0.02213 |
| crease | standard | 2 | no | 1367 | 100.00% | 0 | 0.8082 | 73 | 1 | 7.062 | 0.006554 |
| seam | light | 2 | yes | 1286 | 67.34% | 96 | 13.23 | 154 | 58 | 18.11 | 0.111 |
| seam | survey | 2 | no | 1286 | 98.91% | 0 | 1.424 | 154 | 0 | 2.297 | 0.01929 |
| seam | standard | 2 | no | 1286 | 100.00% | 0 | 0.6749 | 154 | 0 | 2.13 | 0.005401 |
| rocket | coarse | 1.5 | no | 716 | 91.06% | 8 | 6.695 | 4 | 0 | 2.543 | 0.02092 |
| rocket | default | 1.5 | no | 716 | 99.16% | 0 | 1.404 | 4 | 0 | 1.308 | 0.005018 |
| rocket | coarse | 3 | no | 656 | 81.40% | 8 | 6.547 | 64 | 22 | 10.83 | 0.008195 |
| rocket | default | 3 | no | 656 | 99.39% | 0 | 1.482 | 64 | 6 | 5.746 | 0.002814 |
| rocket | coarse | 4 | no | 514 | 94.16% | 0 | 2.27 | 206 | 40 | 6.981 | 0.005578 |
| rocket | default | 4 | no | 514 | 100.00% | 0 | 0.844 | 206 | 0 | 2.829 | 0.001499 |

## Repeat from tools/FULL_WAVE

For a report using only archived data, run the last command without `--collect`.

~~~bash
for s in bump beads crease seam; do
 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 nice -n 19 python -m checks.displacement_trial "$s" light --threads 1 --plan || exit
done >results/geometry_plans.jsonl
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
(
for s in bump beads crease seam; do
 for mode in light survey standard fine; do
  python -m checks.displacement_trial "$s" "$mode" || exit
 done
done
for g in 1.5 3 4; do
 for mode in coarse default tight; do
  python -m checks.displacement_trial rocket "$mode" --plan --ghz "$g" || exit
 done
done
) >results/displacement.jsonl
python -m checks.displacement_report --full --collect
~~~
