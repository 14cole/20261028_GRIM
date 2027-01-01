# Enrich the current on fixed faces

Linux x64, AMD EPYC 9V74 80-Core Processor, four-core quota, 4 BLAS and native workers. A fresh process per row with all the variants of a single mesh in one run. Lower-priority volume and boundary tests shared the host. Time through solving the enriched system includes remeshing, the original face solve, all assemblies, local trials, exact Schur elimination, field evaluation and the equation checks. Exclude loading the modules and rescoring. Peak MiB is process RSS. This deliberately small, dense test spends extra time to isolate the element space. All timings and errors are for the same runs.

The closed bodies use the [supplied GHOST and sphere controls](FAMILY.md) with the general unstructured remesher, 0.225 wavelength bulk target, grading 0.78, no fin grading, symmetry or alignment and a magnetic share of 0.03. PEC and sheet are open disks with zero or 85 + 15j Ω impedance, using the conforming geometry and GHOST data from [the nonmatching sheet tests](DG.md). Case names give target, GHz, minimum current request or radial interval count and split. H selects higher quadrature on both old and child panels.

Use the [nested functions](../METHOD.md#nested-currents-on-fixed-triangles). Star divides a triangle in three at the centroid. Red divides by four using edge midpoints, adding edge differences too. Original uses the parent quadrature. Coarse restricts the enriched matrix to exactly those currents. The three inexact Schur inverses use local face and edge blocks of D, coupled D, or the block diagonal of the exact Schur matrix. Full eliminates the entire Schur matrix. ΔQ is the largest change between Original and Coarse divided by the Original peak. Residual is the largest relative column error for the full equation. Dual is the difference between the corrected reaction and the direct evaluation of the enriched currents, divided by peak.

| Case | Coarse size | Full size | Wall s | MiB | ΔQ | Residual | Dual |
|:---|---:|---:|---:|---:|---:|---:|---:|
| pec-1.7-2-red | 72 | 303 | 4.626 | 92.3 | 0.00036 | 1.69e-15 | 1.52e-15 |
| pec-1.7-4-red | 245 | 1,009 | 8.710 | 175.9 | 6.65e-05 | 3.29e-15 | 2.63e-15 |
| pec-1.7-6-red | 506 | 2,065 | 16.197 | 346.9 | 2.61e-05 | 3.14e-15 | 3.67e-15 |
| pec-1.7-8-red | 857 | 3,481 | 22.813 | 704.2 | 1.41e-05 | 3.79e-15 | 4.56e-15 |
| sheet-1.7-2-red | 72 | 303 | 4.586 | 92.0 | 0.000238 | 8.77e-16 | 2.04e-15 |
| sheet-1.7-4-red | 245 | 1,009 | 8.211 | 175.9 | 5.67e-05 | 1.14e-15 | 3.23e-15 |
| sheet-1.7-6-red | 506 | 2,065 | 17.979 | 347.0 | 2.12e-05 | 1.41e-15 | 5.93e-15 |
| sheet-1.7-8-red | 857 | 3,481 | 43.625 | 703.8 | 9.69e-06 | 1.82e-15 | 6.41e-15 |
| ball-1.3091-300-red | 330 | 1,320 | 13.416 | 436.1 | 0.00018 | 1.88e-15 | 6.08e-15 |
| ball-2-500-red | 549 | 2,196 | 21.864 | 691.3 | 0.000593 | 1.91e-15 | 6.39e-15 |
| can-1-280-red | 315 | 1,260 | 20.142 | 415.3 | 0.000525 | 3.35e-15 | 3.85e-15 |
| can-1.5-360-red | 759 | 3,036 | 37.591 | 965.0 | 0.000643 | 2e-15 | 5.23e-15 |
| can-2-720-red | 1,227 | 4,908 | 84.226 | 1780.4 | 0.000816 | 7.61e-15 | 7.05e-15 |
| disk-1-360-red | 480 | 1,920 | 20.659 | 616.6 | 2.24e-05 | 3.67e-15 | 3.72e-15 |
| disk-2-740-red | 849 | 3,396 | 49.296 | 1106.3 | 0.000115 | 4.06e-15 | 5.47e-15 |
| disk-3-640-red | 870 | 3,480 | 64.350 | 1140.3 | 0.000667 | 1.58e-14 | 6.75e-15 |
| spindle-1-280-red | 888 | 3,552 | 50.298 | 1173.0 | 0.00237 | 3.68e-15 | 8.69e-15 |
| pec-1.7-2-star | 72 | 231 | 5.576 | 85.3 | 0.00019 | 1.44e-15 | 1.26e-15 |
| pec-1.7-4-star | 245 | 764 | 12.531 | 140.9 | 5.87e-05 | 3.01e-15 | 2.45e-15 |
| pec-1.7-6-star | 506 | 1,559 | 24.480 | 266.8 | 3.73e-05 | 2.53e-15 | 4.22e-15 |
| pec-1.7-8-star | 857 | 2,624 | 32.650 | 463.6 | 2.57e-05 | 3.19e-15 | 3.56e-15 |
| sheet-1.7-2-star | 72 | 231 | 3.977 | 85.1 | 0.000111 | 9.05e-16 | 1.92e-15 |
| sheet-1.7-4-star | 245 | 764 | 13.300 | 140.5 | 4.67e-05 | 1.02e-15 | 3.72e-15 |
| sheet-1.7-6-star | 506 | 1,559 | 11.483 | 266.8 | 2.59e-05 | 1.28e-15 | 4.7e-15 |
| sheet-1.7-8-star | 857 | 2,624 | 44.378 | 463.7 | 1.7e-05 | 1.65e-15 | 5.06e-15 |
| ball-1.3091-300-star | 330 | 990 | 11.806 | 335.1 | 0.000129 | 1.76e-15 | 4.43e-15 |
| ball-2-500-star | 549 | 1,647 | 16.361 | 517.4 | 0.000324 | 1.86e-15 | 5.76e-15 |
| can-1-280-star | 315 | 945 | 16.046 | 319.8 | 0.000249 | 2.79e-15 | 3.74e-15 |
| can-1.5-360-star | 759 | 2,277 | 33.488 | 698.4 | 0.000419 | 1.91e-15 | 4.93e-15 |
| can-2-720-star | 1,227 | 3,681 | 67.400 | 1235.6 | 0.000545 | 7.54e-15 | 6.53e-15 |
| disk-1-360-star | 480 | 1,440 | 20.122 | 467.5 | 2.29e-05 | 3.38e-15 | 3.78e-15 |
| disk-2-740-star | 849 | 2,547 | 33.004 | 792.8 | 7.98e-05 | 3.9e-15 | 5.28e-15 |
| disk-3-640-star | 870 | 2,610 | 43.276 | 815.7 | 0.000344 | 1.44e-14 | 3.95e-15 |
| spindle-1-280-star | 888 | 2,664 | 43.076 | 837.1 | 0.00158 | 3.15e-15 | 4.55e-15 |
| ball-1.3091-300-red-H | 330 | 1,320 | 18.509 | 436.0 | 5.26e-07 | 1.89e-15 | 5.21e-15 |
| disk-2-740-red-H | 849 | 3,396 | 84.859 | 1106.4 | 1.18e-06 | 4.49e-15 | 6.82e-15 |
| pec-1.7-4-red-H | 245 | 1,009 | 29.330 | 175.9 | 6.02e-07 | 3.18e-15 | 2.93e-15 |
| sheet-1.7-4-red-H | 245 | 1,009 | 21.126 | 175.9 | 3.51e-07 | 1.19e-15 | 3.98e-15 |

## Largest differences from independent controls

Worst absolute difference in dB through / below 40 dB down from the joint peak of VV and HH. At control nulls below 10⁻¹² of peak, give the largest leakage over all methods in meters. A dash indicates an empty class.

| Case | Through | Weak | Original | Coarse | Local | Coupled | Diagonal | Full | Nulls | Leak m |
|:---|---:|---:|:---|:---|:---|:---|:---|:---|---:|---:|
| pec-1.7-2-red | 510 | 33 | 12.838 / 1.787 | 12.948 / 1.786 | 6.759 / 2.272 | 5.749 / 0.361 | 6.783 / 1.464 | 5.695 / 0.426 | 3 | 0 |
| pec-1.7-4-red | 510 | 33 | 3.195 / 0.210 | 3.197 / 0.210 | 2.207 / 0.498 | 1.991 / 0.091 | 2.197 / 0.525 | 2.011 / 0.104 | 3 | 0 |
| pec-1.7-6-red | 510 | 33 | 1.700 / 0.121 | 1.702 / 0.120 | 1.106 / 0.292 | 1.062 / 0.053 | 1.101 / 0.307 | 1.057 / 0.059 | 3 | 0 |
| pec-1.7-8-red | 510 | 33 | 1.096 / 0.072 | 1.096 / 0.071 | 0.701 / 0.196 | 0.677 / 0.035 | 0.698 / 0.207 | 0.671 / 0.037 | 3 | 0 |
| sheet-1.7-2-red | 507 | 36 | 6.908 / 2.729 | 6.902 / 2.723 | 4.311 / 1.749 | 3.877 / 0.984 | 5.067 / 1.781 | 3.670 / 0.928 | 3 | 0 |
| sheet-1.7-4-red | 507 | 36 | 2.158 / 0.400 | 2.159 / 0.399 | 1.506 / 0.490 | 1.074 / 0.163 | 1.502 / 0.490 | 1.062 / 0.145 | 3 | 0 |
| sheet-1.7-6-red | 507 | 36 | 1.081 / 0.166 | 1.082 / 0.166 | 0.721 / 0.214 | 0.546 / 0.063 | 0.710 / 0.217 | 0.539 / 0.056 | 3 | 0 |
| sheet-1.7-8-red | 507 | 36 | 0.598 / 0.085 | 0.598 / 0.084 | 0.365 / 0.112 | 0.322 / 0.029 | 0.356 / 0.114 | 0.316 / 0.027 | 3 | 0 |
| ball-1.3091-300-red | 1448 | 0 | 0.280 / – | 0.280 / – | 0.178 / – | 0.232 / – | 0.177 / – | 0.225 / – | 0 | – |
| ball-2-500-red | 1448 | 0 | 0.112 / – | 0.109 / – | 0.086 / – | 0.105 / – | 0.082 / – | 0.104 / – | 0 | – |
| can-1-280-red | 1448 | 0 | 8.866 / – | 8.873 / – | 5.747 / – | 7.686 / – | 5.539 / – | 7.284 / – | 0 | – |
| can-1.5-360-red | 1442 | 6 | 4.601 / 8.930 | 4.590 / 8.921 | 5.470 / 4.790 | 1.294 / 6.000 | 3.962 / 4.579 | 1.108 / 4.906 | 0 | – |
| can-2-720-red | 1442 | 6 | 3.971 / 8.223 | 3.925 / 8.131 | 3.663 / 7.718 | 3.247 / 5.683 | 3.634 / 7.683 | 2.501 / 5.149 | 0 | – |
| disk-1-360-red | 1448 | 0 | 1.081 / – | 1.086 / – | 1.716 / – | 0.500 / – | 1.826 / – | 0.448 / – | 0 | – |
| disk-2-740-red | 1446 | 2 | 0.552 / 0.068 | 0.552 / 0.082 | 0.413 / 0.071 | 0.225 / 0.319 | 0.412 / 0.072 | 0.211 / 0.324 | 0 | – |
| disk-3-640-red | 1444 | 4 | 2.200 / 2.945 | 2.142 / 2.964 | 1.313 / 2.089 | 1.311 / 1.135 | 1.326 / 1.975 | 1.258 / 1.223 | 0 | – |
| spindle-1-280-red | 1430 | 18 | 8.398 / 16.321 | 8.977 / 16.286 | 11.790 / 13.498 | 10.081 / 16.526 | 11.743 / 13.647 | 10.337 / 16.278 | 0 | – |
| pec-1.7-2-star | 510 | 33 | 12.838 / 1.787 | 12.904 / 1.788 | 8.122 / 0.803 | 7.205 / 0.634 | 8.025 / 0.923 | 7.840 / 0.913 | 3 | 0 |
| pec-1.7-4-star | 510 | 33 | 3.195 / 0.210 | 3.198 / 0.210 | 2.297 / 0.098 | 2.192 / 0.081 | 2.274 / 0.094 | 2.208 / 0.088 | 3 | 0 |
| pec-1.7-6-star | 510 | 33 | 1.700 / 0.121 | 1.703 / 0.121 | 1.174 / 0.056 | 1.133 / 0.048 | 1.163 / 0.053 | 1.134 / 0.050 | 3 | 0 |
| pec-1.7-8-star | 510 | 33 | 1.096 / 0.072 | 1.098 / 0.072 | 0.738 / 0.029 | 0.715 / 0.025 | 0.731 / 0.027 | 0.713 / 0.026 | 3 | 0 |
| sheet-1.7-2-star | 507 | 36 | 6.908 / 2.729 | 6.908 / 2.724 | 5.283 / 1.559 | 4.858 / 1.707 | 5.294 / 1.606 | 5.165 / 1.637 | 3 | 0 |
| sheet-1.7-4-star | 507 | 36 | 2.158 / 0.400 | 2.159 / 0.399 | 1.719 / 0.376 | 1.658 / 0.401 | 1.720 / 0.377 | 1.679 / 0.378 | 3 | 0 |
| sheet-1.7-6-star | 507 | 36 | 1.081 / 0.166 | 1.082 / 0.166 | 0.824 / 0.168 | 0.805 / 0.178 | 0.821 / 0.169 | 0.810 / 0.172 | 3 | 0 |
| sheet-1.7-8-star | 507 | 36 | 0.598 / 0.085 | 0.598 / 0.084 | 0.432 / 0.089 | 0.422 / 0.093 | 0.430 / 0.090 | 0.423 / 0.091 | 3 | 0 |
| ball-1.3091-300-star | 1448 | 0 | 0.280 / – | 0.280 / – | 0.248 / – | 0.240 / – | 0.247 / – | 0.238 / – | 0 | – |
| ball-2-500-star | 1448 | 0 | 0.112 / – | 0.111 / – | 0.102 / – | 0.101 / – | 0.101 / – | 0.095 / – | 0 | – |
| can-1-280-star | 1448 | 0 | 8.866 / – | 8.867 / – | 7.061 / – | 7.189 / – | 6.994 / – | 7.089 / – | 0 | – |
| can-1.5-360-star | 1442 | 6 | 4.601 / 8.930 | 4.595 / 8.842 | 1.945 / 8.016 | 2.346 / 7.899 | 1.982 / 6.609 | 2.106 / 7.377 | 0 | – |
| can-2-720-star | 1442 | 6 | 3.971 / 8.223 | 3.938 / 8.156 | 3.040 / 6.565 | 3.187 / 6.800 | 2.998 / 6.484 | 3.086 / 6.637 | 0 | – |
| disk-1-360-star | 1448 | 0 | 1.081 / – | 1.086 / – | 0.548 / – | 0.507 / – | 0.666 / – | 0.426 / – | 0 | – |
| disk-2-740-star | 1446 | 2 | 0.552 / 0.068 | 0.551 / 0.077 | 0.310 / 0.143 | 0.292 / 0.136 | 0.309 / 0.144 | 0.290 / 0.156 | 0 | – |
| disk-3-640-star | 1444 | 4 | 2.200 / 2.945 | 2.160 / 2.941 | 1.508 / 0.621 | 1.382 / 0.692 | 1.513 / 0.586 | 1.463 / 0.832 | 0 | – |
| spindle-1-280-star | 1430 | 18 | 8.398 / 16.321 | 8.858 / 16.299 | 10.917 / 13.843 | 9.277 / 14.534 | 11.023 / 13.839 | 9.631 / 14.539 | 0 | – |
| ball-1.3091-300-red-H | 1448 | 0 | 0.281 / – | 0.281 / – | 0.178 / – | 0.233 / – | 0.177 / – | 0.226 / – | 0 | – |
| disk-2-740-red-H | 1446 | 2 | 0.551 / 0.084 | 0.551 / 0.084 | 0.413 / 0.072 | 0.225 / 0.321 | 0.412 / 0.073 | 0.211 / 0.326 | 0 | – |
| pec-1.7-4-red-H | 510 | 33 | 3.197 / 0.211 | 3.197 / 0.211 | 2.208 / 0.498 | 1.991 / 0.091 | 2.198 / 0.524 | 2.012 / 0.104 | 3 | 0 |
| sheet-1.7-4-red-H | 507 | 36 | 2.159 / 0.398 | 2.159 / 0.398 | 1.506 / 0.490 | 1.074 / 0.162 | 1.502 / 0.489 | 1.062 / 0.145 | 3 | 0 |

## Missed samples and potential warnings

Test each enrichment as a local warning for errors in the restricted solution. The independent control alone determines the score. A miss exceeds 3 dB on the restricted solution. The warning uses only the two current spaces. Use the same relative complex thresholds as [refinement](../fullwave/refinement.py). When either amplitude reaches 1% of the enriched peak, flag a phasor change above 1 − 10^(−1/20) relative to the larger magnitude. For weaker values reaching 0.01% of peak use 1 − 10^(−3/20). Ignore the two cross channels. Repeat samples across grids are counted separately. This exercise evaluates a possible estimator. The public solver has no such enrichment option.

Found counts misses which the indicator flags. Remaining counts original misses still over 3 dB after applying the correction. New counts other samples pushed over 3 dB. See [individual misses](enrichment_misses.csv), including changes relative to the control at the same angle for all methods.

| Split | Band | Trial | Samples | Misses | Flags | Found | Missed flags | Remaining | New |
|:---|:---|:---|---:|---:|---:|---:|---:|---:|---:|
| red | main | local | 20,975 | 209 | 2213 | 203 | 6 | 89 | 50 |
| red | main | coupled | 20,975 | 209 | 768 | 191 | 18 | 119 | 1 |
| red | main | diagonal | 20,975 | 209 | 2151 | 190 | 19 | 92 | 49 |
| red | main | full | 20,975 | 209 | 785 | 195 | 14 | 111 | 6 |
| red | weak | local | 383 | 19 | 41 | 18 | 1 | 13 | 3 |
| red | weak | coupled | 383 | 19 | 12 | 9 | 10 | 13 | 1 |
| red | weak | diagonal | 383 | 19 | 42 | 18 | 1 | 13 | 2 |
| red | weak | full | 383 | 19 | 12 | 9 | 10 | 13 | 0 |
| star | main | local | 17,064 | 208 | 569 | 158 | 50 | 148 | 13 |
| star | main | coupled | 17,064 | 208 | 422 | 160 | 48 | 140 | 9 |
| star | main | diagonal | 17,064 | 208 | 603 | 166 | 42 | 136 | 7 |
| star | main | full | 17,064 | 208 | 416 | 153 | 55 | 142 | 7 |
| star | weak | local | 312 | 19 | 18 | 12 | 7 | 14 | 1 |
| star | weak | coupled | 312 | 19 | 8 | 6 | 13 | 15 | 0 |
| star | weak | diagonal | 312 | 19 | 19 | 12 | 7 | 14 | 1 |
| star | weak | full | 312 | 19 | 10 | 7 | 12 | 15 | 0 |

## Reproduce

In tools/FULL_WAVE first generate the supplied fixtures as in FAMILY and the two open disk references as in DG. To rebuild only the report from the checked results, run the last line without `--collect`.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
(
  python -m checks.enrich_cases pec 1.7 2 red || exit
  python -m checks.enrich_cases pec 1.7 4 red || exit
  python -m checks.enrich_cases pec 1.7 6 red || exit
  python -m checks.enrich_cases pec 1.7 8 red || exit
  python -m checks.enrich_cases sheet 1.7 2 red || exit
  python -m checks.enrich_cases sheet 1.7 4 red || exit
  python -m checks.enrich_cases sheet 1.7 6 red || exit
  python -m checks.enrich_cases sheet 1.7 8 red || exit
  python -m checks.enrich_cases ball 1.3091 300 red || exit
  python -m checks.enrich_cases ball 2 500 red || exit
  python -m checks.enrich_cases can 1 280 red || exit
  python -m checks.enrich_cases can 1.5 360 red || exit
  python -m checks.enrich_cases can 2 720 red || exit
  python -m checks.enrich_cases disk 1 360 red || exit
  python -m checks.enrich_cases disk 2 740 red || exit
  python -m checks.enrich_cases disk 3 640 red || exit
  python -m checks.enrich_cases spindle 1 280 red || exit
  python -m checks.enrich_cases pec 1.7 2 star || exit
  python -m checks.enrich_cases pec 1.7 4 star || exit
  python -m checks.enrich_cases pec 1.7 6 star || exit
  python -m checks.enrich_cases pec 1.7 8 star || exit
  python -m checks.enrich_cases sheet 1.7 2 star || exit
  python -m checks.enrich_cases sheet 1.7 4 star || exit
  python -m checks.enrich_cases sheet 1.7 6 star || exit
  python -m checks.enrich_cases sheet 1.7 8 star || exit
  python -m checks.enrich_cases ball 1.3091 300 star || exit
  python -m checks.enrich_cases ball 2 500 star || exit
  python -m checks.enrich_cases can 1 280 star || exit
  python -m checks.enrich_cases can 1.5 360 star || exit
  python -m checks.enrich_cases can 2 720 star || exit
  python -m checks.enrich_cases disk 1 360 star || exit
  python -m checks.enrich_cases disk 2 740 star || exit
  python -m checks.enrich_cases disk 3 640 star || exit
  python -m checks.enrich_cases spindle 1 280 star || exit
  python -m checks.enrich_cases ball 1.3091 300 red --high || exit
  python -m checks.enrich_cases disk 2 740 red --high || exit
  python -m checks.enrich_cases pec 1.7 4 red --high || exit
  python -m checks.enrich_cases sheet 1.7 4 red --high || exit
) >results/enrichment.jsonl
python -m checks.enrich_report --collect results/enrichment.jsonl
~~~
