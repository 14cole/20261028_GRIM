# Measured wedge errors

Error entries are the worse of TE and TM, over 180 angles, compared to the finest nominally uniform-input P3 mesh with shipping endpoint grading. An input-equal comparison uses the same requested number of pieces on each original edge as the two-layer graded mesh. Actual counts are saved in summary.json.

| Geometry / GHz / order | Base | Equal-count uniform | L2 q=.25 | L2 q=.45 | L2 q=.65 | L3 q=.45 | Tip-only L2 q=.45 | L4 q=.30 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| w35_4.2 / P1 | 0.00182 | 0.000821 | timeout/fail | 0.00121 | 0.00132 | 0.00113 | 0.0013 | — |
| w35_4.2 / P2 | 0.000294 | 0.000176 | 2.91e-05 | 5.41e-05 | 0.000115 | 1.43e-05 | 0.000212 | 1.42e-05 |
| w35_4.2 / P3 | 0.000135 | 8.12e-05 | 2.56e-06 | 2.22e-05 | 5.12e-05 | 3.51e-06 | 9.62e-05 | 6.49e-07 |
| w85_4.2 / P1 | 0.00329 | 0.00161 | timeout/fail | 0.00221 | 0.00237 | 0.00208 | 0.00302 | — |
| w85_4.2 / P2 | 0.000424 | 0.000255 | 3.73e-05 | 6.87e-05 | 0.000151 | 2.45e-05 | 0.000331 | 2.28e-05 |
| w85_4.2 / P3 | 0.000173 | 0.000106 | 1.72e-06 | 2.26e-05 | 5.84e-05 | 3.55e-06 | 0.000136 | 1.06e-06 |
| w135_4.2 / P1 | 0.00204 | 0.0013 | timeout/fail | 0.00114 | 0.00123 | 0.00108 | 0.00194 | — |
| w135_4.2 / P2 | 0.000301 | 0.000219 | 2.75e-05 | 4.51e-05 | 0.000104 | 1.47e-05 | 0.000276 | 1.67e-05 |
| w135_4.2 / P3 | 0.00012 | 8.95e-05 | 3.61e-07 | 1.39e-05 | 3.9e-05 | 8.4e-07 | 0.000113 | 1.86e-06 |
| w85_15 / P2 | 0.000105 | 8.87e-05 | 9.89e-06 | 1.65e-05 | — | 7.31e-06 | — | — |
| w85_15 / P3 | 4.04e-05 | 3.38e-05 | 5.17e-06 | 7.28e-07 | — | 4.87e-06 | — | — |

## Uniform asymptotic rate

The prediction here is the primal/adjoint product h^(2ν) for a far-field linear functional. The observed rate uses consecutive field differences on truly uniform P3 meshes at 48, 96 and 192 elements/edge. Reference uncertainty is empirical.

| Nominal angle | Smallest exponent ν | Predicted order 2ν | Measured TE | Measured TM | Uniform extrapolation vs finest stock P3, max | Last stock P3 change, max |
|---|---:|---:|---:|---:|---:|---:|
| w35_4.2 | 0.55385 | 1.1077 | 1.1097 | 1.1068 | 1.3704e-06 | 2.5342e-06 |
| w85_4.2 | 0.60639 | 1.2128 | 1.2344 | 1.2154 | 2.963e-06 | 2.3621e-06 |
| w135_4.2 | 0.60998 | 1.22 | 1.2319 | 1.2269 | 3.596e-06 | 2.9832e-06 |

## Local predictor experiment

For each target the two entries are realized unknowns per polarization and observed worst complex-field error.

| Wedge | P1, 1e−3 | P2, 1e−3 | P3, 1e−3 | P2, 1e−4 | P3, 1e−4 |
|---|---:|---:|---:|---:|---:|
| w35_4.2 | 63 / 0.00122 | 108 / 0.000108 | 156 / 6.19e-05 | 136 / 8.33e-05 | 198 / 2.5e-05 |
| w85_4.2 | 64 / 0.00223 | 108 / 0.000307 | 156 / 0.000173 | 152 / 4.24e-05 | 204 / 4.11e-05 |
| w135_4.2 | 70 / 0.00135 | 120 / 0.000228 | 174 / 0.00012 | 156 / 0.000103 | 210 / 4.18e-05 |
| w85_15 | — | 270 / 9.11e-05 | 399 / 4.04e-05 | 314 / 1.14e-05 | 447 / 9.88e-06 |

## Interleaved equal-count timing control

Three independent processes per route, sharing no same-affinity rule trials. The two inputs use the same number of submitted panels per edge and the same native end grading. Time covers .geo read through .grim field write. Ratios from the large screening grid are not suitable timing benchmarks because jobs in that grid may overlap.

| Order, 35° at 4.2 GHz | Route | Actual panels | Med. s | Range, s | Med. peak RSS, MiB | Worst fractional field error | Max. cond., TE / TM |
|---|---|---:|---:|---:|---:|---:|---:|
| P1 | equal | 64 | 0.468 | 0.310–0.534 | 90.1 | 0.000821 | 44.7 / 61.9 |
| P1 | grad | 64 | 0.338 | 0.331–0.432 | 90.3 | 0.00121 | 95.7 / 120.1 |
| P2 | equal | 64 | 0.459 | 0.443–0.484 | 97.6 | 0.000176 | 106.2 / 87.2 |
| P2 | grad | 64 | 0.490 | 0.477–0.594 | 98.2 | 5.41e-05 | 209.2 / 195.6 |
| P3 | equal | 64 | 0.568 | 0.504–0.732 | 98.6 | 8.12e-05 | 174.5 / 102.1 |
| P3 | grad | 64 | 0.507 | 0.503–0.524 | 98.9 | 2.22e-05 | 319.5 / 163.2 |
