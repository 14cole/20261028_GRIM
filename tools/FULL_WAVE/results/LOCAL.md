# How much does local geometry control change the field?

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota, four native and BLAS workers. Each calculation uses a fresh process. Time includes all requested remeshes, the solve, field checks and saving the test array. MiB is process peak RSS. Each run uses the same four [test surfaces](GEOMETRY.md), a 2 GHz wave and all four polarizations at 120 azimuths by three elevations.

## Direct control on each original sheet

Use all 8,000 original triangles with no movement or simplification. Solve the resistive electric field equation with the fine quadrature, double precision LU and no symmetry decomposition. The control still has finite current and quadrature errors. No physical truth is available. The two rightmost columns are maximum relative linear residual and largest cross-channel reciprocity discrepancy divided by the peak amplitude.

| Case | Currents | s | MiB | Residual | Reciprocity |
|:---|---:|---:|---:|---:|---:|
| bump | 11,870 | 297.57 | 4898.4 | 1.255e-14 | 1.327e-09 |
| crease | 11,870 | 315.58 | 4898.8 | 1.186e-14 | 1.525e-09 |
| beads | 11,870 | 313.92 | 4898.8 | 1.119e-14 | 2.406e-09 |
| seam | 11,870 | 294.45 | 4899.0 | 9.431e-15 | 2.041e-09 |

## Cost and accuracy by starting grid

Base uses the [archived unmodified meshes](displacement_fields.csv). Local requests the sampled geometry limit in radians, with the ordinary motion limit on local fitting. Pin additionally preserves original vertices at chosen sites and suppresses fitting there. It is an isolated experiment. The final column is the largest complex difference relative to the peak of the input-triangle calculation. Use a −40 dB cutoff relative to that same peak. See [retained fields](geometry_fields.csv) and [every change above 1 dB](geometry_misses.csv).

| Shape | Grid | Policy | Target | Final rad | Passes | Currents | s | MiB | Through | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak dB | ΔF |
|:---|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| bump | light | base | – | 0.10973 | 1 | 152 | 1.55 | 83.9 | 1361 | 68.77% | 70 | 12.9777 | 79 | 27 | 15.6914 | 0.1227 |
| bump | light | local | 0.04 | 0.01731 | 3 | 277 | 3.03 | 93.9 | 1361 | 71.57% | 50 | 23.9685 | 79 | 19 | 11.2877 | 0.109 |
| bump | light | pin | 0.04 | 0.02346 | 2 | 288 | 3.50 | 93.8 | 1361 | 69.80% | 70 | 16.1387 | 79 | 16 | 9.7353 | 0.1061 |
| bump | survey | base | – | 0.04295 | 1 | 1,026 | 3.27 | 170.5 | 1361 | 98.82% | 1 | 4.0786 | 79 | 2 | 3.5598 | 0.0185 |
| bump | survey | local | 0.02 | 0.00987 | 2 | 1,191 | 5.91 | 186.2 | 1361 | 98.90% | 1 | 4.1145 | 79 | 1 | 14.5031 | 0.01761 |
| bump | survey | pin | 0.02 | 0.00583 | 2 | 1,218 | 10.62 | 186.6 | 1361 | 98.90% | 1 | 4.1519 | 79 | 1 | 9.4135 | 0.01764 |
| bump | standard | base | – | 0.01281 | 1 | 2,940 | 10.26 | 367.7 | 1361 | 99.85% | 0 | 1.6321 | 79 | 0 | 2.9860 | 0.006232 |
| bump | standard | local | 0.012 | 0.00679 | 2 | 2,967 | 17.05 | 368.9 | 1361 | 99.85% | 0 | 1.6381 | 79 | 0 | 2.6370 | 0.00622 |
| bump | standard | pin | 0.012 | 0.00822 | 2 | 2,967 | 11.20 | 372.3 | 1361 | 99.85% | 0 | 1.6332 | 79 | 1 | 3.1490 | 0.006263 |
| bump | fine | base | – | 0.00723 | 1 | 5,072 | 29.47 | 817.0 | 1361 | 100.00% | 0 | 0.5117 | 79 | 0 | 0.5307 | 0.001551 |
| crease | light | base | – | 0.07870 | 1 | 153 | 2.37 | 80.5 | 1365 | 61.54% | 44 | 12.7632 | 75 | 19 | 19.9439 | 0.1005 |
| crease | light | local | 0.04 | 0.02577 | 3 | 541 | 4.36 | 92.5 | 1365 | 73.33% | 44 | 12.7260 | 75 | 18 | 23.0522 | 0.08484 |
| crease | light | pin | 0.04 | 0.02643 | 2 | 1,000 | 6.88 | 110.8 | 1365 | 70.40% | 56 | 16.4025 | 75 | 18 | 26.0074 | 0.09164 |
| crease | survey | base | – | 0.03155 | 1 | 1,066 | 3.37 | 112.4 | 1365 | 97.66% | 1 | 3.0023 | 75 | 4 | 15.4825 | 0.02179 |
| crease | survey | local | 0.02 | 0.01770 | 3 | 1,488 | 6.39 | 132.9 | 1365 | 97.14% | 3 | 3.5997 | 75 | 3 | 16.8093 | 0.02004 |
| crease | survey | pin | 0.02 | 0.01821 | 2 | 1,399 | 4.71 | 131.8 | 1365 | 97.73% | 0 | 2.6922 | 75 | 4 | 14.4829 | 0.02003 |
| crease | standard | base | – | 0.01860 | 1 | 2,947 | 10.03 | 223.4 | 1365 | 100.00% | 0 | 0.7545 | 75 | 0 | 2.4908 | 0.005835 |
| crease | standard | local | 0.012 | 0.01067 | 3 | 3,984 | 11.83 | 321.0 | 1365 | 100.00% | 0 | 0.6467 | 75 | 0 | 2.1688 | 0.005696 |
| crease | standard | pin | 0.012 | 0.01052 | 3 | 4,191 | 33.58 | 339.9 | 1365 | 100.00% | 0 | 0.6347 | 75 | 0 | 1.7875 | 0.006007 |
| crease | fine | base | – | 0.01390 | 1 | 5,654 | 18.68 | 465.6 | 1365 | 100.00% | 0 | 0.2834 | 75 | 1 | 4.5716 | 0.001652 |
| beads | light | base | – | 0.14945 | 1 | 144 | 1.43 | 83.9 | 1399 | 51.32% | 142 | 24.8871 | 41 | 32 | 15.4450 | 0.1258 |
| beads | light | local | 0.04 | 0.03917 | 3 | 1,610 | 9.17 | 204.4 | 1399 | 92.64% | 9 | 10.1039 | 41 | 23 | 16.1558 | 0.04052 |
| beads | light | pin | 0.04 | 0.03981 | 3 | 3,997 | 35.69 | 567.7 | 1399 | 91.99% | 13 | 13.9063 | 41 | 25 | 14.6711 | 0.04801 |
| beads | survey | base | – | 0.06742 | 1 | 1,067 | 3.25 | 170.2 | 1399 | 96.35% | 6 | 5.4469 | 41 | 14 | 9.5048 | 0.0239 |
| beads | survey | local | 0.02 | 0.01863 | 3 | 3,609 | 17.20 | 487.3 | 1399 | 98.43% | 1 | 3.2960 | 41 | 6 | 19.2263 | 0.01927 |
| beads | survey | pin | 0.02 | 0.01939 | 3 | 4,428 | 28.71 | 660.8 | 1399 | 98.36% | 1 | 4.3889 | 41 | 7 | 9.4682 | 0.01956 |
| beads | standard | base | – | 0.03101 | 1 | 2,878 | 6.97 | 358.9 | 1399 | 99.86% | 0 | 1.1195 | 41 | 0 | 1.3848 | 0.00625 |
| beads | standard | local | 0.012 | 0.00986 | 2 | 5,034 | 25.51 | 808.6 | 1399 | 99.93% | 0 | 1.0967 | 41 | 0 | 1.5617 | 0.006064 |
| beads | standard | pin | 0.012 | 0.01096 | 2 | 5,109 | 36.51 | 829.9 | 1399 | 99.93% | 0 | 1.1578 | 41 | 0 | 1.9484 | 0.006055 |
| beads | fine | base | – | 0.01800 | 1 | 5,045 | 32.55 | 811.7 | 1399 | 100.00% | 0 | 0.5964 | 41 | 0 | 1.7066 | 0.001675 |
| seam | light | base | – | 0.12893 | 1 | 143 | 1.83 | 84.7 | 1286 | 67.19% | 95 | 13.5085 | 154 | 58 | 18.3968 | 0.1111 |
| seam | light | local | 0.04 | 0.01968 | 4 | 521 | 6.65 | 113.7 | 1286 | 71.23% | 59 | 8.6518 | 154 | 55 | 17.6658 | 0.07833 |
| seam | light | pin | 0.04 | 0.03958 | 2 | 345 | 4.05 | 99.4 | 1286 | 70.53% | 84 | 9.1891 | 154 | 48 | 12.3561 | 0.07945 |
| seam | survey | base | – | 0.01898 | 1 | 1,061 | 6.45 | 169.1 | 1286 | 99.22% | 0 | 1.5174 | 154 | 2 | 3.2400 | 0.01928 |
| seam | survey | local | 0.02 | 0.01898 | 1 | 1,061 | 4.61 | 168.9 | 1286 | 99.22% | 0 | 1.5174 | 154 | 2 | 3.2400 | 0.01928 |
| seam | survey | pin | 0.02 | 0.01898 | 1 | 1,061 | 3.21 | 168.7 | 1286 | 99.22% | 0 | 1.5174 | 154 | 2 | 3.2400 | 0.01928 |
| seam | standard | base | – | 0.00634 | 1 | 2,947 | 22.02 | 365.4 | 1286 | 100.00% | 0 | 0.5628 | 154 | 0 | 1.8400 | 0.005368 |
| seam | standard | local | 0.012 | 0.00634 | 1 | 2,947 | 13.72 | 368.4 | 1286 | 100.00% | 0 | 0.5628 | 154 | 0 | 1.8400 | 0.005368 |
| seam | standard | pin | 0.012 | 0.00634 | 1 | 2,947 | 13.00 | 368.0 | 1286 | 100.00% | 0 | 0.5628 | 154 | 0 | 1.8400 | 0.005368 |
| seam | fine | base | – | 0.00079 | 1 | 5,414 | 29.00 | 906.9 | 1286 | 100.00% | 0 | 0.5309 | 154 | 0 | 1.6732 | 0.001538 |

## Every accepted mesh sequence

| Run | Maximum sampled error in radians | Triangle count |
|:---|:---|:---|
| bump-light-local | 0.10973 → 0.04591 → 0.01731 | 113 → 145 → 197 |
| bump-light-pin | 0.10973 → 0.02346 | 113 → 204 |
| bump-survey-local | 0.04295 → 0.00987 | 717 → 827 |
| bump-survey-pin | 0.04295 → 0.00583 | 717 → 845 |
| bump-standard-local | 0.01281 → 0.00679 | 2012 → 2030 |
| bump-standard-pin | 0.01281 → 0.00822 | 2012 → 2030 |
| crease-light-local | 0.07870 → 0.04876 → 0.02577 | 114 → 238 → 376 |
| crease-light-pin | 0.07870 → 0.02643 | 114 → 680 |
| crease-survey-local | 0.03155 → 0.02482 → 0.01770 | 744 → 964 → 1026 |
| crease-survey-pin | 0.03155 → 0.01821 | 744 → 966 |
| crease-standard-local | 0.01860 → 0.01314 → 0.01067 | 2018 → 2492 → 2710 |
| crease-standard-pin | 0.01860 → 0.01399 → 0.01052 | 2018 → 2476 → 2848 |
| beads-light-local | 0.14945 → 0.08544 → 0.03917 | 108 → 437 → 1095 |
| beads-light-pin | 0.14945 → 0.07400 → 0.03981 | 108 → 2585 → 2699 |
| beads-survey-local | 0.06742 → 0.02757 → 0.01863 | 745 → 2192 → 2447 |
| beads-survey-pin | 0.06742 → 0.02851 → 0.01939 | 745 → 2565 → 2995 |
| beads-standard-local | 0.03101 → 0.00986 | 1973 → 3412 |
| beads-standard-pin | 0.03101 → 0.01096 | 1973 → 3462 |
| seam-light-local | 0.12893 → 0.05986 → 0.07158 → 0.01968 | 107 → 176 → 281 → 363 |
| seam-light-pin | 0.12893 → 0.03958 | 107 → 243 |
| seam-survey-local | 0.01898 | 741 |
| seam-survey-pin | 0.01898 | 741 |
| seam-standard-local | 0.00634 | 2022 |
| seam-standard-pin | 0.00634 | 2022 |

## Alerts and refusals

* bump-light — Sampled geometry error exceeds 0.08 radians. Refine the mesh
* bump-light — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* bump-light — Geometry sensitivity at 648 samples near larger returns. Check HH at az 144.7, el 67 degrees and inspect fullwave.review --motion
* bump-light-local — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* bump-light-local — Geometry sensitivity at 91 samples near larger returns. Check HH at az 144.7, el 67 degrees and inspect fullwave.review --motion
* bump-light-pin — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* bump-light-pin — Geometry sensitivity at 175 samples near larger returns. Check HH at az 144.7, el 67 degrees and inspect fullwave.review --motion
* bump-survey — Geometry sensitivity at 360 samples near larger returns. Check HH at az 36.7, el 67 degrees and inspect fullwave.review --motion
* bump-survey-local — Geometry sensitivity at 30 samples near larger returns. Check HH at az 36.7, el 67 degrees and inspect fullwave.review --motion
* bump-survey-pin — Geometry sensitivity at 9 samples near larger returns. Check HH at az 36.7, el 67 degrees and inspect fullwave.review --motion
* bump-standard — Geometry sensitivity at 47 samples near larger returns. Check HH at az 36.7, el 67 degrees and inspect fullwave.review --motion
* bump-standard-local — Geometry sensitivity at 14 samples near larger returns. Check HH at az 36.7, el 67 degrees and inspect fullwave.review --motion
* bump-standard-pin — Geometry sensitivity at 20 samples near larger returns. Check HH at az 36.7, el 67 degrees and inspect fullwave.review --motion
* bump-fine — Geometry sensitivity at 16 samples near larger returns. Check HH at az 36.7, el 67 degrees and inspect fullwave.review --motion
* crease-light — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* crease-light — Geometry sensitivity at 513 samples near larger returns. Check HH at az 321.7, el 67 degrees and inspect fullwave.review --motion
* crease-light-local — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* crease-light-local — Geometry sensitivity at 195 samples near larger returns. Check HH at az 321.7, el 67 degrees and inspect fullwave.review --motion
* crease-light-pin — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* crease-light-pin — Geometry sensitivity at 197 samples near larger returns. Check HH at az 216.7, el 67 degrees and inspect fullwave.review --motion
* crease-survey — Geometry sensitivity at 228 samples near larger returns. Check HH at az 321.7, el 67 degrees and inspect fullwave.review --motion
* crease-survey-local — Geometry sensitivity at 117 samples near larger returns. Check HH at az 321.7, el 67 degrees and inspect fullwave.review --motion
* crease-survey-pin — Geometry sensitivity at 117 samples near larger returns. Check HH at az 321.7, el 67 degrees and inspect fullwave.review --motion
* crease-standard — Geometry sensitivity at 120 samples near larger returns. Check HH at az 321.7, el 67 degrees and inspect fullwave.review --motion
* crease-standard-local — Geometry sensitivity at 36 samples near larger returns. Check HH at az 36.7, el 67 degrees and inspect fullwave.review --motion
* crease-standard-pin — Geometry sensitivity at 34 samples near larger returns. Check HH at az 36.7, el 67 degrees and inspect fullwave.review --motion
* crease-fine — Geometry sensitivity at 86 samples near larger returns. Check HH at az 321.7, el 67 degrees and inspect fullwave.review --motion
* beads-light — Sampled geometry error exceeds 0.08 radians. Refine the mesh
* beads-light — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* beads-light — Geometry sensitivity at 710 samples near larger returns. Check HH at az 324.7, el 67 degrees and inspect fullwave.review --motion
* beads-light-local — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* beads-light-local — Geometry sensitivity at 237 samples near larger returns. Check HH at az 324.7, el 67 degrees and inspect fullwave.review --motion
* beads-light-pin — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* beads-light-pin — Geometry sensitivity at 240 samples near larger returns. Check HH at az 324.7, el 67 degrees and inspect fullwave.review --motion
* beads-survey — Geometry sensitivity at 395 samples near larger returns. Check HH at az 324.7, el 67 degrees and inspect fullwave.review --motion
* beads-survey-local — Geometry sensitivity at 83 samples near larger returns. Check HH at az 216.7, el 67 degrees and inspect fullwave.review --motion
* beads-survey-pin — Geometry sensitivity at 88 samples near larger returns. Check HH at az 216.7, el 67 degrees and inspect fullwave.review --motion
* beads-standard — Geometry sensitivity at 176 samples near larger returns. Check HH at az 216.7, el 67 degrees and inspect fullwave.review --motion
* beads-standard-local — Geometry sensitivity at 40 samples near larger returns. Check HH at az 216.7, el 67 degrees and inspect fullwave.review --motion
* beads-standard-pin — Geometry sensitivity at 42 samples near larger returns. Check HH at az 216.7, el 67 degrees and inspect fullwave.review --motion
* beads-fine — Geometry sensitivity at 81 samples near larger returns. Check HH at az 216.7, el 67 degrees and inspect fullwave.review --motion
* seam-light — Sampled geometry error exceeds 0.08 radians. Refine the mesh
* seam-light — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* seam-light — Geometry sensitivity at 673 samples near larger returns. Check HH at az 42.7, el 67 degrees and inspect fullwave.review --motion
* seam-light-local — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* seam-light-local — Geometry sensitivity at 148 samples near larger returns. Check VV at az 90.7, el 9 degrees and inspect fullwave.review --motion
* seam-light-pin — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* seam-light-pin — Geometry sensitivity at 264 samples near larger returns. Check VV at az 270.7, el 9 degrees and inspect fullwave.review --motion
* seam-survey — Geometry sensitivity at 144 samples near larger returns. Check VV at az 90.7, el 9 degrees and inspect fullwave.review --motion
* seam-survey-local — Geometry sensitivity at 144 samples near larger returns. Check VV at az 90.7, el 9 degrees and inspect fullwave.review --motion
* seam-survey-pin — Geometry sensitivity at 144 samples near larger returns. Check VV at az 90.7, el 9 degrees and inspect fullwave.review --motion
* seam-standard — Geometry sensitivity at 25 samples near larger returns. Check VV at az 333.7, el 31 degrees and inspect fullwave.review --motion
* seam-standard-local — Geometry sensitivity at 25 samples near larger returns. Check VV at az 333.7, el 31 degrees and inspect fullwave.review --motion
* seam-standard-pin — Geometry sensitivity at 25 samples near larger returns. Check VV at az 333.7, el 31 degrees and inspect fullwave.review --motion

## Repeat in tools/FULL_WAVE

Rebuild [GEOMETRY](GEOMETRY.md) with the full suite first. Omit `--collect` on the last command to check only the retained records.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
(
for name in bump beads crease seam; do
  python -m checks.geometry_cut "$name" input || exit
  for mode in light survey standard; do
    for choice in local pin; do
      python -m checks.geometry_cut "$name" "$mode" --choice "$choice" || exit
    done
  done
done
) >results/geometry_cut.jsonl
python -m checks.geometry_report --collect
~~~
