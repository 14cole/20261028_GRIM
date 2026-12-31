# Preselection measurements

Regenerate with `python -m checks.investigate` and `python -m checks.tables`. Reference runs use `checks.reference_run` as described in LOG.md. Each time is wall time for the indicated part. Memory is the peak resident set of that process including Python, reference arrays and imports. In multi-row processes, the peak carries forward. CPU quota was four cores on Linux. dB columns score magnitudes at or above −40 dB from the reference peak. Weak columns cover the remaining samples. Both magnitudes are clamped at −300 dB for ratios involving exact zeros. ΔF includes phase. All comparisons are per sample.

## Independent reference

PEC sphere, 0.5 GHz. Compared with the exact field.

AMD EPYC 9V74 80-Core Processor, 4 requested threads, linux, NumPy 2.3.5, SciPy 1.17.0.

| subdivisions | order | unknowns | s | peak MiB | % ≤1 dB | >3 dB | max dB | weak max dB | max ΔF/peak |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 8 | 30 | 0.8563 | 55.39 | 0 | 0 | 1.974 | 0 | 0.2317 |
| 1 | 4 | 120 | 0.5554 | 54.86 | 100 | 0 | 0.3928 | 0 | 0.05319 |
| 1 | 7 | 120 | 1.107 | 55.55 | 100 | 0 | 0.3938 | 0 | 0.05334 |
| 2 | 6 | 480 | 4.873 | 84.21 | 100 | 0 | 0.09049 | 0 | 0.01264 |


## Modal equation stress

Exact spherical trace projectors and radial finite elements. The PEC test perturbs the dimensionless pivot by a fixed complex offset. The dielectric test adds seeded independent errors to each small matrix. These probe conditioning and do not measure triangle discretization error.

AMD EPYC 9V74 80-Core Processor, 4 requested threads, linux, NumPy 2.3.5, SciPy 1.17.0.

| method | share | ε | cells | perturbation | min pivot | max κ | s | peak MiB | % ≤1 dB | >3 dB | max dB | weak max dB | max ΔF/peak |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| modal_pec | 0 | — | — | 0.0001 | 5.339e-06 | — | 0.6425 | 75.59 | 100 | 0 | 0.004267 | 0 | 0.0005338 |
| modal_pec | 0.01 | — | — | 0.0001 | 0.01 | — | 0.5706 | 75.67 | 100 | 0 | 0.003088 | 0 | 0.0004242 |
| modal_pec | 0.03 | — | — | 0.0001 | 0.03 | — | 0.5331 | 75.68 | 100 | 0 | 0.002966 | 0 | 0.0003976 |
| modal_pec | 0.05 | — | — | 0.0001 | 0.05 | — | 0.4807 | 75.68 | 100 | 0 | 0.002846 | 0 | 0.0003761 |
| modal_pec | 0.5 | — | — | 0.0001 | 0.2612 | — | 0.547 | 75.8 | 100 | 0 | 0.001296 | 0 | 0.0006521 |
| modal_pec | 1 | — | — | 0.0001 | 6.041e-06 | — | 0.5173 | 75.8 | 96.58 | 52 | 7.582 | 0 | 1.607 |
| pmchwt | — | 1.05 | — | 0 | — | 3835 | 0.06154 | 48.4 | 100 | 0 | 2.933e-12 | 0 | 4.564e-14 |
| pmchwt | — | 1.05 | — | 0.0001 | — | 3835 | 0.05665 | 48.53 | 81 | 9 | 7.065 | 0 | 0.2786 |
| muller | — | 1.05 | — | 0 | — | 1.328 | 0.05339 | 48.53 | 100 | 0 | 2.426e-12 | 0 | 2.327e-14 |
| muller | — | 1.05 | — | 0.0001 | — | 1.328 | 0.04725 | 48.53 | 95.5 | 2 | 3.806 | 0 | 0.05033 |
| mixed | — | 1.05 | — | 0 | — | 3770 | 0.04864 | 48.53 | 100 | 0 | 2.442e-12 | 0 | 4.359e-14 |
| mixed | — | 1.05 | — | 0.0001 | — | 3770 | 0.0594 | 48.53 | 80 | 8 | 9.037 | 0 | 0.2659 |
| pmchwt | — | 3.0 | — | 0 | — | 3834 | 0.07515 | 48.53 | 100 | 0 | 1.832e-14 | 0 | 5.964e-16 |
| pmchwt | — | 3.0 | — | 0.0001 | — | 3834 | 0.07 | 48.53 | 100 | 0 | 0.0827 | 0 | 0.001708 |
| muller | — | 3.0 | — | 0 | — | 23.75 | 0.06506 | 48.53 | 100 | 0 | 1.35e-14 | 0 | 7.068e-16 |
| muller | — | 3.0 | — | 0.0001 | — | 23.75 | 0.05948 | 48.53 | 100 | 0 | 0.1034 | 0 | 0.003454 |
| mixed | — | 3.0 | — | 0 | — | 3769 | 0.0638 | 48.53 | 100 | 0 | 1.736e-14 | 0 | 6.416e-16 |
| mixed | — | 3.0 | — | 0.0001 | — | 3769 | 0.06013 | 48.53 | 100 | 0 | 0.07904 | 0 | 0.001627 |
| pmchwt | — | 12.0 | — | 0 | — | 6514 | 0.0699 | 48.53 | 100 | 0 | 3.857e-14 | 0 | 3.625e-14 |
| pmchwt | — | 12.0 | — | 0.0001 | — | 6514 | 0.14 | 48.53 | 100 | 0 | 0.2968 | 0 | 0.035 |
| muller | — | 12.0 | — | 0 | — | 2.889e+04 | 0.07484 | 48.53 | 100 | 0 | 4.629e-14 | 0 | 6.724e-14 |
| muller | — | 12.0 | — | 0.0001 | — | 2.889e+04 | 0.08271 | 48.53 | 99.5 | 0 | 1.353 | 0 | 0.1675 |
| mixed | — | 12.0 | — | 0 | — | 9237 | 0.1045 | 48.53 | 100 | 0 | 4.05e-14 | 0 | 2.493e-14 |
| mixed | — | 12.0 | — | 0.0001 | — | 9237 | 0.1041 | 48.53 | 100 | 0 | 0.4071 | 0 | 0.04772 |
| pmchwt | — | (30-0.001j) | — | 0 | — | 3820 | 0.1044 | 48.53 | 100 | 0 | 5.4e-14 | 0 | 3.643e-15 |
| pmchwt | — | (30-0.001j) | — | 0.0001 | — | 3820 | 0.1075 | 48.53 | 100 | 0 | 0.251 | 0 | 0.00393 |
| muller | — | (30-0.001j) | — | 0 | — | 3735 | 0.1119 | 48.53 | 100 | 0 | 4.436e-14 | 0 | 4.371e-15 |
| muller | — | (30-0.001j) | — | 0.0001 | — | 3735 | 0.1438 | 48.53 | 100 | 0 | 0.8264 | 0 | 0.05725 |
| mixed | — | (30-0.001j) | — | 0 | — | 3755 | 0.1054 | 48.53 | 100 | 0 | 5.593e-14 | 0 | 4.603e-15 |
| mixed | — | (30-0.001j) | — | 0.0001 | — | 3755 | 0.1159 | 48.53 | 100 | 0 | 0.2393 | 0 | 0.004632 |
| FE_BI_radial | — | 1.05 | 12 | — | — | — | 0.1237 | 48.56 | 100 | 0 | 0.997 | 0 | 0.04599 |
| FE_BI_radial | — | 1.05 | 48 | — | — | — | 0.1446 | 48.56 | 100 | 0 | 0.05735 | 0 | 0.002798 |
| FE_BI_radial | — | 1.05 | 192 | — | — | — | 0.2317 | 48.56 | 100 | 0 | 0.003525 | 0 | 0.0001731 |
| FE_BI_radial | — | 3.0 | 12 | — | — | — | 0.1563 | 48.56 | 100 | 0 | 0.3059 | 0 | 0.112 |
| FE_BI_radial | — | 3.0 | 48 | — | — | — | 0.2339 | 48.56 | 100 | 0 | 0.01591 | 0 | 0.007067 |
| FE_BI_radial | — | 3.0 | 192 | — | — | — | 0.1398 | 48.56 | 100 | 0 | 0.000977 | 0 | 0.0004406 |
| FE_BI_radial | — | 12.0 | 12 | — | — | — | 0.1283 | 48.56 | 53.33 | 8 | 15.61 | 0 | 1.297 |
| FE_BI_radial | — | 12.0 | 48 | — | — | — | 0.1304 | 48.56 | 93.33 | 0 | 1.995 | 0 | 0.4785 |
| FE_BI_radial | — | 12.0 | 192 | — | — | — | 0.1491 | 48.56 | 100 | 0 | 0.1301 | 0 | 0.03386 |
| FE_BI_radial | — | (30-0.001j) | 12 | — | — | — | 0.09919 | 48.56 | 36.67 | 14 | 13.42 | 0 | 1.169 |
| FE_BI_radial | — | (30-0.001j) | 48 | — | — | — | 0.2396 | 48.56 | 53.33 | 6 | 6.919 | 0 | 0.7543 |
| FE_BI_radial | — | (30-0.001j) | 192 | — | — | — | 0.1576 | 48.56 | 100 | 0 | 0.3863 | 0 | 0.06882 |


## Elements

PEC sphere at 0.5 GHz. Flat or radially mapped triangles, Duffy self treatment and tensor quadrature for distinct panels. Compared with Mie.

AMD EPYC 9V74 80-Core Processor, 4 requested threads, linux, NumPy 2.3.5, SciPy 1.17.0.

| level | family | curved | order | unknowns | s | peak MiB | % ≤1 dB | >3 dB | max dB | weak max dB | max ΔF/peak |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | rt0 | False | 5 | 30 | 0.08087 | 51.2 | 0 | 0 | 2.097 | 0 | 0.2438 |
| 0 | rt0 | True | 5 | 30 | 0.1035 | 51.48 | 100 | 0 | 0.1093 | 0 | 0.02899 |
| 0 | rt0 | False | 9 | 30 | 0.5083 | 59.87 | 0 | 0 | 1.999 | 0 | 0.2343 |
| 0 | rt0 | True | 9 | 30 | 0.8829 | 63.3 | 100 | 0 | 0.0614 | 0 | 0.02398 |
| 1 | rt0 | False | 6 | 120 | 1.177 | 53.14 | 100 | 0 | 0.4091 | 0 | 0.05529 |
| 1 | rt0 | True | 6 | 120 | 1.918 | 53.4 | 100 | 0 | 0.01629 | 0 | 0.004042 |
| 0 | bdm1 | False | 5 | 60 | 0.08689 | 51.86 | 0 | 0 | 2.112 | 0 | 0.245 |
| 0 | bdm1 | True | 5 | 60 | 0.2029 | 51.92 | 100 | 0 | 0.1355 | 0 | 0.02987 |
| 0 | bdm1 | False | 9 | 60 | 0.9326 | 68.85 | 0 | 0 | 2.014 | 0 | 0.2356 |
| 0 | bdm1 | True | 9 | 60 | 1.362 | 73.72 | 100 | 0 | 0.07678 | 0 | 0.0233 |
| 1 | bdm1 | False | 6 | 240 | 1.239 | 58.95 | 100 | 0 | 0.4109 | 0 | 0.0555 |
| 1 | bdm1 | True | 6 | 240 | 1.846 | 58.93 | 100 | 0 | 0.01817 | 0 | 0.004166 |
| 0 | rt1 | False | 5 | 100 | 0.1456 | 53.18 | 0 | 0 | 1.925 | 0 | 0.2213 |
| 0 | rt1 | True | 5 | 100 | 0.4899 | 53.07 | 100 | 0 | 0.09901 | 0 | 0.01521 |
| 0 | rt1 | False | 9 | 100 | 1.296 | 72.88 | 0 | 0 | 1.833 | 0 | 0.2118 |
| 0 | rt1 | True | 9 | 100 | 1.449 | 81.46 | 100 | 0 | 0.0407 | 0 | 0.007865 |
| 1 | rt1 | False | 6 | 400 | 1.316 | 67.89 | 100 | 0 | 0.3993 | 0 | 0.05283 |
| 1 | rt1 | True | 6 | 400 | 2.328 | 67.82 | 100 | 0 | 0.01364 | 0 | 0.002004 |


## Interface continuity

Broken half functions with an edge penalty, compared with exact connectivity on the same discretization. Timing covers the solve.

AMD EPYC 9V74 80-Core Processor, 4 requested threads, linux, NumPy 2.3.5, SciPy 1.17.0.

| method | penalty | unknowns | κ | jump | s | peak MiB | % ≤1 dB | >3 dB | max dB | weak max dB | max ΔF/peak |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| conforming | 0 | 120 | 35.23 | 0 | 0.1409 | 53.68 | 100 | 0 | 0 | 0 | 0 |
| edge_penalty | 1 | 240 | 823 | 0.2054 | 0.01103 | 57.3 | 0 | 36 | 9.145 | 0 | 0.8839 |
| edge_penalty | 100 | 240 | 1.146e+04 | 0.007588 | 0.1123 | 57.3 | 100 | 0 | 0.4282 | 0 | 0.05151 |
| edge_penalty | 1e+04 | 240 | 1.146e+06 | 7.683e-05 | 0.1064 | 57.3 | 100 | 0 | 0.004389 | 0 | 0.0005383 |
| edge_penalty | 1e+06 | 240 | 1.146e+08 | 7.683e-07 | 0.03301 | 57.3 | 100 | 0 | 4.389e-05 | 0 | 5.385e-06 |


## Paired faces

Five integrations per row, separation in units of the triangle base. Compared with order 32 graded testing and analytic source moments.

AMD EPYC 9V74 80-Core Processor, 4 requested threads, linux, NumPy 2.3.5, SciPy 1.17.0.

| rule | gap | order | s | peak MiB | relative matrix error |
| --- | --- | --- | --- | --- | --- |
| short | 0 | 3 | 0.00304 | 47.82 | 0.004832 |
| short | 0 | 5 | 0.002683 | 47.82 | 0.0007663 |
| short | 0 | 8 | 0.003006 | 47.82 | 0.0001325 |
| short | 0 | 12 | 0.00384 | 47.82 | 2.818e-05 |
| graded | 0 | 3 | 0.004149 | 47.82 | 0.0124 |
| graded | 0 | 5 | 0.003279 | 47.82 | 0.0001188 |
| graded | 0 | 8 | 0.004441 | 47.82 | 7.158e-08 |
| graded | 0 | 12 | 0.005567 | 47.82 | 3.134e-09 |
| series | 0 | 3 | 0.003944 | 47.82 | 0.0124 |
| series | 0 | 5 | 0.004503 | 47.82 | 0.0001188 |
| series | 0 | 8 | 0.00774 | 47.82 | 7.158e-08 |
| series | 0 | 12 | 0.01045 | 47.82 | 3.134e-09 |
| tensor | 0.0001 | 3 | 0.002601 | 47.88 | 349.2 |
| tensor | 0.0001 | 5 | 0.001333 | 47.88 | 139.9 |
| tensor | 0.0001 | 8 | 0.002529 | 47.88 | 58.58 |
| tensor | 0.0001 | 12 | 0.008538 | 48.13 | 27.1 |
| short | 0.0001 | 3 | 0.002724 | 48.13 | 0.004833 |
| short | 0.0001 | 5 | 0.003632 | 48.13 | 0.0007664 |
| short | 0.0001 | 8 | 0.003343 | 48.13 | 0.0001324 |
| short | 0.0001 | 12 | 0.005258 | 48.13 | 2.804e-05 |
| graded | 0.0001 | 3 | 0.002902 | 48.13 | 0.01241 |
| graded | 0.0001 | 5 | 0.003184 | 48.13 | 0.0001188 |
| graded | 0.0001 | 8 | 0.004803 | 48.13 | 3.692e-08 |
| graded | 0.0001 | 12 | 0.01809 | 48.13 | 1.248e-08 |
| series | 0.0001 | 3 | 0.005351 | 48.13 | 0.01241 |
| series | 0.0001 | 5 | 0.005278 | 48.13 | 0.0001188 |
| series | 0.0001 | 8 | 0.007144 | 48.13 | 3.692e-08 |
| series | 0.0001 | 12 | 0.0133 | 48.13 | 1.248e-08 |
| tensor | 0.02 | 3 | 0.001182 | 48.13 | 1.41 |
| tensor | 0.02 | 5 | 0.001275 | 48.13 | 0.4794 |
| tensor | 0.02 | 8 | 0.002344 | 48.13 | 0.159 |
| tensor | 0.02 | 12 | 0.01336 | 48.13 | 0.05406 |
| short | 0.02 | 3 | 0.003087 | 48.13 | 0.003344 |
| short | 0.02 | 5 | 0.00264 | 48.13 | 6.371e-05 |
| short | 0.02 | 8 | 0.003196 | 48.13 | 3.489e-05 |
| short | 0.02 | 12 | 0.003821 | 48.13 | 5.04e-07 |
| graded | 0.02 | 3 | 0.003071 | 48.13 | 0.01326 |
| graded | 0.02 | 5 | 0.004171 | 48.13 | 0.0001049 |
| graded | 0.02 | 8 | 0.004487 | 48.13 | 1.058e-06 |
| graded | 0.02 | 12 | 0.005611 | 48.13 | 1.342e-08 |
| series | 0.02 | 3 | 0.006041 | 48.13 | 0.01326 |
| series | 0.02 | 5 | 0.01148 | 48.13 | 0.0001049 |
| series | 0.02 | 8 | 0.007219 | 48.13 | 1.058e-06 |
| series | 0.02 | 12 | 0.0108 | 48.13 | 1.342e-08 |
| tensor | 0.2 | 3 | 0.001193 | 48.13 | 0.01717 |
| tensor | 0.2 | 5 | 0.001704 | 48.13 | 0.001543 |
| tensor | 0.2 | 8 | 0.002464 | 48.13 | 6.731e-05 |
| tensor | 0.2 | 12 | 0.009927 | 48.13 | 1.741e-06 |
| short | 0.2 | 3 | 0.00272 | 48.13 | 0.0008295 |
| short | 0.2 | 5 | 0.002989 | 48.13 | 1.49e-05 |
| short | 0.2 | 8 | 0.003886 | 48.13 | 5.129e-08 |
| short | 0.2 | 12 | 0.005343 | 48.13 | 4.878e-11 |
| graded | 0.2 | 3 | 0.003878 | 48.13 | 0.01552 |
| graded | 0.2 | 5 | 0.003892 | 48.13 | 0.0002191 |
| graded | 0.2 | 8 | 0.00589 | 48.13 | 2.778e-07 |
| graded | 0.2 | 12 | 0.006086 | 48.13 | 6.771e-09 |
| series | 0.2 | 3 | 0.005128 | 48.13 | 0.01552 |
| series | 0.2 | 5 | 0.01125 | 48.13 | 0.0002191 |
| series | 0.2 | 8 | 0.0162 | 48.13 | 2.778e-07 |
| series | 0.2 | 12 | 0.01603 | 48.13 | 6.77e-09 |
| tensor | 1 | 3 | 0.009771 | 48.13 | 6.874e-05 |
| tensor | 1 | 5 | 0.001684 | 48.13 | 2.764e-08 |
| tensor | 1 | 8 | 0.005514 | 48.13 | 8.509e-13 |
| tensor | 1 | 12 | 0.01346 | 48.13 | 1.861e-15 |
| short | 1 | 3 | 0.008415 | 48.13 | 3.351e-05 |
| short | 1 | 5 | 0.005882 | 48.13 | 1.654e-08 |
| short | 1 | 8 | 0.009041 | 48.13 | 8.44e-09 |
| short | 1 | 12 | 0.00991 | 48.13 | 8.44e-09 |
| graded | 1 | 3 | 0.004606 | 48.13 | 0.00591 |
| graded | 1 | 5 | 0.003719 | 48.13 | 0.0001072 |
| graded | 1 | 8 | 0.008014 | 48.13 | 2.008e-07 |
| graded | 1 | 12 | 0.01036 | 48.13 | 8.437e-09 |
| series | 1 | 3 | 0.004652 | 48.13 | 0.00591 |
| series | 1 | 5 | 0.004839 | 48.13 | 0.0001072 |
| series | 1 | 8 | 0.007778 | 48.13 | 2.012e-07 |
| series | 1 | 12 | 0.01074 | 48.13 | 3.328e-11 |


## Volume cells

Homogeneous sphere. Dense dipole system compared with Mie.

AMD EPYC 9V74 80-Core Processor, 4 requested threads, linux, NumPy 2.3.5, SciPy 1.17.0.

| cells across | subsamples/axis | ε | unknowns | s | peak MiB | % ≤1 dB | >3 dB | max dB | weak max dB | max ΔF/peak |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 4 | 1 | (2.5-0.1j) | 96 | 0.01776 | 49.05 | 0 | 24 | 5.911 | 0 | 1.281 |
| 4 | 4 | (2.5-0.1j) | 192 | 0.08585 | 52.17 | 0 | 0 | 2.758 | 0 | 0.4195 |
| 6 | 1 | (2.5-0.1j) | 408 | 0.04165 | 61.78 | 0 | 0 | 2.353 | 0 | 1.02 |
| 6 | 4 | (2.5-0.1j) | 480 | 0.05567 | 65.46 | 0 | 0 | 2.722 | 0 | 0.3693 |
| 8 | 4 | (2.5-0.1j) | 1224 | 0.2716 | 146.5 | 0 | 0 | 2.163 | 0 | 0.2831 |
| 4 | 1 | (8+0j) | 96 | 0.002034 | 49.07 | 0 | 24 | 12.9 | 0 | 1.171 |
| 4 | 4 | (8+0j) | 192 | 0.009459 | 52.19 | 0 | 24 | 15.17 | 0 | 1.234 |
| 6 | 1 | (8+0j) | 408 | 0.08295 | 61.46 | 0 | 0 | 2.822 | 0 | 1.25 |
| 6 | 4 | (8+0j) | 480 | 0.07472 | 65.66 | 16.67 | 12 | 18.53 | 0 | 1.276 |
| 8 | 4 | (8+0j) | 1224 | 0.3032 | 146.5 | 0 | 8 | 4.162 | 0 | 1.221 |


## Algebra

Same reference EFIE, compared with full complex128 LU. Setup includes compression but excludes matrix generation. The factor fraction counts stored factor entries in double-complex equivalents, excluding workspace and the input. The number of incident columns includes both polarizations. See JSON for separate Mie errors.

AMD EPYC 9V74 80-Core Processor, 4 requested threads, linux, NumPy 2.3.5, SciPy 1.17.0.

| method | tol | samples | columns | factor fraction | solve s | s | peak MiB | % ≤1 dB | >3 dB | max dB | weak max dB | max ΔF/peak |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| gmres | 1e-05 | 2 | 2 | 1.125 | 0.4592 | 0.4611 | 57.87 | 100 | 0 | 6.642e-06 | 0 | 8.827e-07 |
| gmres | 1e-05 | 16 | 16 | 1.125 | 1.931 | 1.933 | 57.84 | 100 | 0 | 9.473e-06 | 0 | 1.148e-06 |
| lu | 1e-05 | 2 | 2 | 1 | 0.001127 | 0.02685 | 58.82 | 100 | 0 | 3.857e-15 | 0 | 3.96e-16 |
| lu | 1e-05 | 16 | 16 | 1 | 0.00372 | 0.01349 | 59.36 | 100 | 0 | 5.786e-15 | 0 | 7.312e-16 |
| lu | 1e-05 | 720 | 720 | 1 | 0.02396 | 0.03489 | 75.52 | 100 | 0 | 3.664e-14 | 0 | 4.142e-15 |
| sytrf | 1e-05 | 720 | 720 | 1 | 0.03552 | 0.05287 | 72.2 | 100 | 0 | 3.279e-14 | 0 | 4.081e-15 |
| single | 1e-05 | 720 | 720 | 0.5 | 0.04606 | 0.4352 | 75.07 | 100 | 0 | 7.311e-06 | 0 | 1.02e-06 |
| refine | 1e-05 | 720 | 720 | 0.5 | 0.09824 | 0.1074 | 82.91 | 100 | 0 | 1.148e-11 | 0 | 1.487e-12 |
| blr | 1e-05 | 720 | 720 | 0.6958 | 0.6276 | 3.035 | 72.41 | 100 | 0 | 2.28e-06 | 0 | 2.794e-07 |
| hodlr | 1e-05 | 720 | 720 | 1.849 | 0.6152 | 2.147 | 92.43 | 100 | 0 | 4.242e-07 | 0 | 5.003e-08 |
| fft | 1e-05 | 720 | 38 | 1 | 0.05484 | 0.07036 | 80.41 | 100 | 0 | 9.326e-09 | 0 | 2.151e-09 |
| svd | 1e-05 | 720 | 36 | 1 | 0.6529 | 0.9943 | 83.56 | 100 | 0 | 8.557e-07 | 0 | 1.098e-07 |
| blr | 0.001 | 720 | 720 | 0.4951 | 0.3307 | 1.134 | 71.42 | 100 | 0 | 0.001923 | 0 | 0.0002337 |
| hodlr | 0.001 | 720 | 720 | 1.178 | 0.1547 | 0.4535 | 88.69 | 100 | 0 | 0.0007842 | 0 | 9.034e-05 |


## Mirrors

Same discretization as the unsplit solve. Timed projection and solves only.

AMD EPYC 9V74 80-Core Processor, 4 requested threads, linux, NumPy 2.3.5, SciPy 1.17.0.

| planes | sizes | matrix fraction | s | peak MiB | % ≤1 dB | >3 dB | max dB | weak max dB | max ΔF/peak |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 480 | 1 | 0.08452 | 303.7 | 100 | 0 | 0 | 0 | 0 |
| 1 | 240, 240 | 0.5 | 0.05094 | 303.7 | 100 | 0 | 2.93e-08 | 0 | 7.771e-09 |
| 2 | 120, 120, 120, 120 | 0.25 | 0.057 | 303.7 | 100 | 0 | 2.93e-08 | 0 | 7.771e-09 |
| 3 | 60, 60, 60, 60, 60, 60, 60, 60 | 0.125 | 0.1036 | 303.7 | 100 | 0 | 2.93e-08 | 0 | 7.771e-09 |


## Separated primitive

Helmholtz Green function on separated strips. The middle-level trial measures only one complementary partition, not a full butterfly. Direct and SVD trials start with the sampled matrix. Diagonal translation builds both maps. Wall time includes five applications to each block of right-hand sides.

AMD EPYC 9V74 80-Core Processor, 4 requested threads, linux, NumPy 2.3.5, SciPy 1.17.0.

| method | width/λ | order | storage ratio | s/application | s | peak MiB | relative error |
| --- | --- | --- | --- | --- | --- | --- | --- |
| direct | 0.7 | 1 | 1 | 0.001053 | 0.00541 | 55.51 | 0 |
| svd | 0.7 | 1 | 0.03125 | 0.0001957 | 0.1356 | 67.01 | 4.178e-06 |
| middle | 0.7 | 1 | 0.08724 | 0.0009303 | 0.04036 | 67.01 | 5.592e-06 |
| diagonal | 0.7 | 6 | 0.5104 | 0.001416 | 0.0108 | 67.01 | 0.001751 |
| diagonal | 0.7 | 10 | 1.26 | 0.006899 | 0.05074 | 67.01 | 8.454e-06 |
| diagonal | 0.7 | 14 | 2.344 | 0.00165 | 0.01968 | 70.1 | 2.649e-07 |
| diagonal | 0.7 | 18 | 3.76 | 0.002482 | 0.03232 | 78.53 | 1.014e-08 |
| direct | 2 | 1 | 1 | 0.0006729 | 0.003488 | 78.53 | 0 |
| svd | 2 | 1 | 0.03646 | 0.0001723 | 0.1363 | 79.53 | 4.463e-06 |
| middle | 2 | 1 | 0.125 | 0.0009943 | 0.03243 | 79.53 | 5.375e-08 |
| diagonal | 2 | 6 | 0.5104 | 0.004682 | 0.0266 | 79.53 | 0.6312 |
| diagonal | 2 | 10 | 1.26 | 0.001645 | 0.01528 | 79.53 | 0.1028 |
| diagonal | 2 | 14 | 2.344 | 0.003052 | 0.02701 | 79.53 | 0.00428 |
| diagonal | 2 | 18 | 3.76 | 0.002464 | 0.03137 | 81.65 | 5.862e-05 |
| direct | 12 | 1 | 1 | 0.0008696 | 0.004482 | 81.65 | 0 |
| svd | 12 | 1 | 0.07292 | 0.0002062 | 0.1251 | 81.65 | 1.233e-06 |
| middle | 12 | 1 | 0.153 | 0.001114 | 0.03576 | 81.65 | 4.164e-06 |
| direct | 48 | 1 | 1 | 0.006026 | 0.0304 | 81.65 | 0 |
| svd | 48 | 1 | 0.1771 | 0.01824 | 0.1998 | 81.65 | 8.1e-07 |
| middle | 48 | 1 | 0.2083 | 0.002766 | 0.13 | 81.65 | 7.092e-07 |


## Coating and sweep shortcuts

Normal-incidence impedance versus a physical layer. Complex splines versus a direct frequency sweep. Neighboring LU as preconditioner versus new LU on the same triangles, excluding assembly.

AMD EPYC 9V74 80-Core Processor, 4 requested threads, linux, NumPy 2.3.5, SciPy 1.17.0.

| method | ε | body | stride | probe error | Δf/f | iterations | s | peak MiB | % ≤1 dB | >3 dB | max dB | weak max dB | max ΔF/peak |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| normal_impedance | (3-0.03j) | — | — | — | — | — | 0.01206 | 59.99 | 12.87 | 66 | 19.4 | 0 | 0.7434 |
| normal_impedance | (10-0.01j) | — | — | — | — | — | 0.0113 | 59.99 | 20.79 | 48 | 23.81 | 0 | 0.5989 |
| cubic_frequency | — | pec | 64 | 0.004721 | — | — | 0.005778 | 66.7 | 100 | 0 | 0.03823 | 0 | 0.005234 |
| cubic_frequency | — | pec | 16 | 6.865e-05 | — | — | 0.01607 | 66.7 | 100 | 0 | 0.0001985 | 0 | 7.526e-05 |
| cubic_frequency | — | pec | 4 | 3.22e-07 | — | — | 0.06252 | 66.7 | 100 | 0 | 1.836e-06 | 0 | 3.245e-07 |
| cubic_frequency | — | dielectric | 64 | 6.547 | — | — | 0.02107 | 67.25 | 19.44 | 762 | 31.47 | 0 | 1.005 |
| cubic_frequency | — | dielectric | 16 | 2.726 | — | — | 0.07956 | 67.25 | 60.58 | 148 | 33.74 | 0 | 0.77 |
| cubic_frequency | — | dielectric | 4 | 5.334 | — | — | 0.455 | 67.25 | 92.66 | 31 | 15.97 | 0 | 0.7317 |
| cubic_frequency | — | hard | 64 | 1.145 | — | — | 0.008449 | 67.25 | 39.23 | 242 | 8.698 | 13.3 | 0.5322 |
| cubic_frequency | — | hard | 16 | 0.03911 | — | — | 0.02495 | 67.25 | 100 | 0 | 0.2893 | 0.0449 | 0.02765 |
| cubic_frequency | — | hard | 4 | 4.615e-05 | — | — | 0.08377 | 67.25 | 100 | 0 | 0.0003642 | 3.564e-05 | 4.069e-05 |
| fresh | — | — | — | — | 0.001 | 0 | 0.001236 | 67.25 | 100 | 0 | 0 | 0 | 1.57e-16 |
| reuse | — | — | — | — | 0.001 | 24 | 0.0368 | 67.25 | 100 | 0 | 9.428e-09 | 0 | 6.247e-09 |
| fresh | — | — | — | — | 0.01 | 0 | 0.1002 | 67.86 | 100 | 0 | 0 | 0 | 1.032e-16 |
| reuse | — | — | — | — | 0.01 | 32 | 0.03381 | 67.86 | 100 | 0 | 4.748e-07 | 0 | 1.442e-07 |
| fresh | — | — | — | — | 0.05 | 0 | 0.04166 | 67.86 | 100 | 0 | 0 | 0 | 5.99e-17 |
| reuse | — | — | — | — | 0.05 | 48 | 0.1099 | 67.86 | 100 | 0 | 7.159e-08 | 0 | 1.047e-08 |
| fresh | — | — | — | — | 0.1 | 0 | 0.001348 | 67.91 | 100 | 0 | 0 | 0 | 8.059e-17 |
| reuse | — | — | — | — | 0.1 | 64 | 0.1175 | 67.91 | 100 | 0 | 4.869e-09 | 0 | 7.68e-10 |
| fresh | — | — | — | — | 0.2 | 0 | 0.001104 | 67.91 | 100 | 0 | 1.929e-15 | 0 | 1.536e-16 |
| reuse | — | — | — | — | 0.2 | 80 | 0.2289 | 67.91 | 100 | 0 | 1.663e-08 | 0 | 8.267e-09 |

