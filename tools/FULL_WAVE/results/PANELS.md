# Dividing the physical rectangle

Linux x64, AMD EPYC 9V74 80-Core Processor, four-core quota. Four native workers and four BLAS threads. Fresh process for each rectangle. Survey resolution on the 100 inch rocket, using the historical mesh ordering. Loaded uses a 100 + 15j ohm wall. PEC uses the combined field. A per-panel saving is only relevant to the portions of the matrix that use that layout. These differences measure matrix accuracy. They do not measure RCS.

## Reusing the support of adjacent currents

Rows integrates short slabs and partitions test rows between workers. Cluster orders test rows with a k-d tree first. Columns assigns disjoint source columns per worker, keeping the original test slab. Tiles uses contiguous source leaves spanning the full test interval. Every source orbit stays intact. Joint combines tiles and clustering. Run rows at each end of the sequence. Divide their median wall time by the trial wall time. Time integration and signed reduction only, before any rank selection. The times include work to prepare individual panels. The common geometry, support points and worker-pair counts are outside the timer. These are direct interactions. No far interpolation is attempted.

The lower bound counts distinct physical test triangles times distinct physical source triangles. Pairs counts the work over the actual worker calls, including repetitions. Check every projected entry against the first run. Block and sketch report the largest relative Frobenius difference over all symmetry sectors. For reciprocal systems the full sketch is a separate operation and is omitted here. MiB is process peak through scoring, including the original comparison blocks and any preceding trials in the same rectangle.

### 1. pec at 4 GHz

37,512 currents, leaf 3 of 8 from zero. Source leaves [4, 8). 614 × 18,604 entries. The lower bound is 5,677,768 triangle pairs.

| Layout | Slabs | Calls | Pairs | Multiple | Integrate s | Reduce s | CPU s | Wall s | Ratio | MiB | Block | Sketch |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| rows | 2 | 8 | 6,373,512 | 1.123 | 0.731 | 0.123 | 2.950 | 0.855 | 1.041 | 352.7 | 0 | 0 |
| cluster | 2 | 8 | 6,348,664 | 1.118 | 0.666 | 0.125 | 2.706 | 0.793 | 1.123 | 482.9 | 0 | 0 |
| columns | 2 | 8 | 5,857,605 | 1.032 | 0.825 | 0.189 | 3.321 | 1.017 | 0.876 | 488.1 | 0 | 1.675e-16 |
| tiles | 2 | 8 | 5,965,440 | 1.051 | 1.110 | 0.167 | 4.275 | 1.279 | 0.696 | 488.1 | 0 | 1.219e-16 |
| joint | 2 | 8 | 5,990,400 | 1.055 | 1.019 | 0.148 | 3.562 | 1.168 | 0.762 | 488.1 | 0 | 1.219e-16 |
| rows | 2 | 8 | 6,373,512 | 1.123 | 0.795 | 0.128 | 2.983 | 0.925 | 0.962 | 488.1 | 0 | 0 |

### 2. loaded at 4 GHz

75,024 currents, leaf 7 of 16 from zero. Source leaves [8, 16). 614 × 37,208 entries. The lower bound is 2,857,520 triangle pairs.

| Layout | Slabs | Calls | Pairs | Multiple | Integrate s | Reduce s | CPU s | Wall s | Ratio | MiB | Block | Sketch |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| rows | 3 | 12 | 3,925,984 | 1.374 | 1.239 | 0.296 | 4.953 | 1.537 | 1.292 | 498.9 | 0 | – |
| cluster | 3 | 12 | 3,839,016 | 1.343 | 1.322 | 0.250 | 4.644 | 1.574 | 1.262 | 675.5 | 0 | – |
| columns | 3 | 12 | 3,089,450 | 1.081 | 1.509 | 0.289 | 5.908 | 1.799 | 1.104 | 675.5 | 0 | – |
| tiles | 4 | 16 | 3,189,824 | 1.116 | 1.937 | 0.508 | 6.963 | 2.452 | 0.810 | 675.5 | 4.21e-19 | – |
| joint | 4 | 16 | 3,227,648 | 1.130 | 1.500 | 0.356 | 5.404 | 1.858 | 1.069 | 675.5 | 4.21e-19 | – |
| rows | 3 | 12 | 3,925,984 | 1.374 | 1.878 | 0.556 | 7.246 | 2.436 | 0.816 | 675.5 | 0 | – |

### 3. loaded at 6 GHz

187,464 currents, leaf 15 of 32 from zero. Source leaves [16, 22). 756 × 34,944 entries. The lower bound is 3,297,816 triangle pairs.

| Layout | Slabs | Calls | Pairs | Multiple | Integrate s | Reduce s | CPU s | Wall s | Ratio | MiB | Block | Sketch |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| rows | 4 | 16 | 5,034,744 | 1.527 | 2.366 | 0.429 | 9.076 | 2.797 | 0.888 | 716.5 | 0 | – |
| cluster | 4 | 16 | 4,577,040 | 1.388 | 2.361 | 0.390 | 9.012 | 2.752 | 0.903 | 919.0 | 0 | – |
| columns | 4 | 16 | 3,792,000 | 1.150 | 1.265 | 0.248 | 5.074 | 1.514 | 1.641 | 919.0 | 1.345e-15 | – |
| tiles | 6 | 24 | 3,872,472 | 1.174 | 1.178 | 0.297 | 4.522 | 1.477 | 1.681 | 919.0 | 1.345e-15 | – |
| joint | 6 | 24 | 3,725,880 | 1.130 | 1.276 | 0.330 | 4.914 | 1.608 | 1.545 | 919.0 | 1.345e-15 | – |
| rows | 4 | 16 | 5,034,744 | 1.527 | 1.883 | 0.288 | 7.329 | 2.172 | 1.144 | 919.0 | 0 | – |

### 4. loaded at 10 GHz

474,408 currents, leaf 31 of 64 from zero. Source leaves [32, 37). 949 × 36,800 entries. The lower bound is 4,370,432 triangle pairs.

| Layout | Slabs | Calls | Pairs | Multiple | Integrate s | Reduce s | CPU s | Wall s | Ratio | MiB | Block | Sketch |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| rows | 5 | 20 | 8,169,728 | 1.869 | 3.298 | 0.512 | 12.527 | 3.811 | 1.062 | 1183.2 | 0 | – |
| cluster | 5 | 20 | 6,108,672 | 1.398 | 2.603 | 0.422 | 9.747 | 3.028 | 1.337 | 1451.9 | 0 | – |
| columns | 5 | 20 | 5,490,288 | 1.256 | 2.649 | 0.493 | 9.945 | 3.144 | 1.287 | 1452.2 | 6.851e-17 | – |
| tiles | 5 | 20 | 5,326,560 | 1.219 | 2.188 | 0.460 | 8.464 | 2.649 | 1.528 | 1452.2 | 6.851e-17 | – |
| joint | 5 | 20 | 5,080,320 | 1.162 | 2.317 | 0.477 | 8.740 | 2.797 | 1.447 | 1452.2 | 6.851e-17 | – |
| rows | 5 | 20 | 8,169,728 | 1.869 | 3.740 | 0.540 | 14.152 | 4.284 | 0.945 | 1452.2 | 0 | – |

### 5. pec at 10 GHz

237,204 currents, leaf 31 of 64 from zero. Source leaves [32, 40). 475 × 29,452 entries. The lower bound is 6,958,336 triangle pairs.

| Layout | Slabs | Calls | Pairs | Multiple | Integrate s | Reduce s | CPU s | Wall s | Ratio | MiB | Block | Sketch |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| rows | 2 | 8 | 9,330,496 | 1.341 | 1.488 | 0.213 | 5.902 | 1.702 | 0.874 | 673.3 | 0 | 0 |
| cluster | 2 | 8 | 8,440,936 | 1.213 | 1.452 | 0.254 | 5.837 | 1.708 | 0.870 | 855.0 | 0 | 0 |
| columns | 2 | 8 | 7,444,944 | 1.070 | 1.908 | 0.227 | 6.192 | 2.136 | 0.696 | 855.0 | 6.571e-13 | 1.958e-16 |
| tiles | 2 | 8 | 8,140,736 | 1.170 | 1.127 | 0.237 | 4.544 | 1.366 | 1.089 | 855.0 | 4.01e-17 | 1.53e-16 |
| joint | 2 | 8 | 7,722,752 | 1.110 | 1.114 | 0.192 | 4.467 | 1.307 | 1.138 | 855.0 | 4.01e-17 | 1.53e-16 |
| rows | 2 | 8 | 9,330,496 | 1.341 | 1.090 | 0.182 | 4.376 | 1.272 | 1.169 | 855.0 | 0 | 0 |

### 6. loaded at 10 GHz

474,408 currents, leaf 11 of 64 from zero. Source leaves [32, 37). 949 × 36,800 entries. The lower bound is 4,804,992 triangle pairs.

| Layout | Slabs | Calls | Pairs | Multiple | Integrate s | Reduce s | CPU s | Wall s | Ratio | MiB | Block | Sketch |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| rows | 5 | 20 | 11,224,064 | 2.336 | 2.321 | 0.398 | 9.255 | 2.720 | 0.954 | 1192.7 | 0 | – |
| cluster | 5 | 20 | 5,847,936 | 1.217 | 2.459 | 0.489 | 9.801 | 2.951 | 0.879 | 1494.1 | 0 | – |
| columns | 5 | 20 | 7,874,568 | 1.639 | 1.965 | 0.451 | 7.977 | 2.419 | 1.073 | 1494.1 | 2.919e-18 | – |
| tiles | 5 | 20 | 7,568,640 | 1.575 | 2.089 | 0.446 | 7.883 | 2.537 | 1.022 | 1494.1 | 3.887e-13 | – |
| joint | 5 | 20 | 5,209,920 | 1.084 | 1.683 | 0.401 | 6.879 | 2.088 | 1.243 | 1494.1 | 3.887e-13 | – |
| rows | 5 | 20 | 11,224,064 | 2.336 | 2.123 | 0.342 | 8.415 | 2.469 | 1.051 | 1494.1 | 0 | – |

## Avoiding the expansion of the far part

Integrate the near end N of one sibling and use the [split check](SPLIT.md) to get the distant product L R. Subscripts in the source are zero based. Expand forms the ordinary wide [N, L R] and reduces its range. For QR write Rᵀ = U T with U orthonormal and reduce [N, L Tᵀ]. Multiply the last columns of the result by Uᵀ. For Gram compute C C* = R R* + δ I in double precision. Compress [N, L C] and multiply its far part on the right by C⁻¹ R, using a triangular solve. The last transform is contractive in exact arithmetic. The diagonal regularization can include extra directions in the small matrix. A 32 suffix requests single precision for the final product and for QR. All methods store single precision factors.

Keep the strip if the range passes at 0.45 times the stated tolerance. For the experiment additionally reconstruct each stored product in double precision and require an error of at most half the tolerance. The reference is the single precision rectangle after projection and expansion, before any range reduction. Compare Frobenius norms. This tests compression only. A no-fit result needs an alternative representation. A declined split needs direct integration. Neither has a compressed field error.

Time the compression, including formation of the right coordinates and lifting back to the full width. Exclude the initial integration, projection and subsequent scoring. Time and peak process RSS for preparing the inputs appear separately. This includes generating the mesh and choosing the interpolant. The setup errors use independent columns and verification rows on the distant part. MiB includes all prior work in each process.

| ID | Skin | GHz | Test leaf | Currents | Near quarters | Pivot rows | Held column | Held row | Setup s | MiB |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | loaded | 4 | 7 | 75,024 | 1 | 155 | 3.239e-06 | 2.892e-06 | 3.321 | 347.9 |
| 2 | pec | 6 | 15 | 93,732 | 1 | 111 | 2.879e-06 | 1.629e-06 | 6.410 | 376.3 |
| 3 | loaded | 6 | 15 | 187,464 | 1 | 163 | 3.976e-06 | 2.354e-06 | 9.678 | 675.5 |
| 4 | pec | 10 | 31 | 237,204 | 1 | 139 | 1.762e-06 | 1.584e-06 | 17.881 | 795.0 |
| 5 | loaded | 10 | 31 | 474,408 | 1 | 200 | 3.757e-06 | 3.218e-06 | 24.019 | 1427.4 |
| 6 | loaded | 10 | 27 | 474,408 | 1 | 147 | 7.12e-06 | 9.492e-06 | 22.336 | 1284.0 |

### 1. Sector 0 at 4 GHz

587 rows, 1,170 direct and 3,481 distant columns. Right factor height 155. Tolerance 3e-05.

| Method | Rank | MB | Prep s | Range s | Lift s | CPU s | Wall s | MiB | Internal | Measured | Pass |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|
| expand | 213 | 8.926 | 0.070 | 0.103 | 0.000 | 0.688 | 0.173 | 347.9 | 1.29e-05 | 1.229e-05 | yes |
| gram | 212 | 8.884 | 0.012 | 0.031 | 0.013 | 0.236 | 0.057 | 347.9 | 1.27e-05 | 1.159e-05 | yes |
| gram32 | 212 | 8.884 | 0.010 | 0.028 | 0.007 | 0.176 | 0.044 | 347.9 | 1.27e-05 | 1.159e-05 | yes |
| qr | 210 | 8.800 | 0.030 | 0.028 | 0.018 | 0.304 | 0.077 | 347.9 | 1.258e-05 | 1.202e-05 | yes |
| qr32 | 210 | 8.800 | 0.016 | 0.035 | 0.006 | 0.237 | 0.057 | 347.9 | 1.261e-05 | 1.203e-05 | yes |
| expand | 213 | 8.926 | 0.035 | 0.093 | 0.000 | 0.511 | 0.128 | 347.9 | 1.29e-05 | 1.229e-05 | yes |

### 1. Sector 2 at 4 GHz

1,174 rows, 2,340 direct and 6,962 distant columns. Right factor height 310. Tolerance 3e-05.

| Method | Rank | MB | Prep s | Range s | Lift s | CPU s | Wall s | MiB | Internal | Measured | Pass |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|
| expand | 420 | 35.199 | 0.303 | 0.575 | 0.000 | 3.504 | 0.878 | 598.3 | 1.287e-05 | 1.075e-05 | yes |
| gram | 429 | 35.954 | 0.061 | 0.181 | 0.082 | 1.295 | 0.324 | 598.3 | 1.284e-05 | 9.693e-06 | yes |
| gram32 | 429 | 35.954 | 0.064 | 0.292 | 0.049 | 1.598 | 0.404 | 598.3 | 1.284e-05 | 9.694e-06 | yes |
| qr | 420 | 35.199 | 0.195 | 0.171 | 0.079 | 1.776 | 0.445 | 598.3 | 1.293e-05 | 1.086e-05 | yes |
| qr32 | 420 | 35.199 | 0.108 | 0.173 | 0.038 | 1.279 | 0.319 | 598.3 | 1.295e-05 | 1.086e-05 | yes |
| expand | 420 | 35.199 | 0.257 | 0.764 | 0.000 | 3.922 | 1.021 | 598.6 | 1.287e-05 | 1.075e-05 | yes |

### 2. Sector 0 at 6 GHz

364 rows, 1,456 direct and 4,350 distant columns. Right factor height 111. Tolerance 1e-05.

| Method | Rank | MB | Prep s | Range s | Lift s | CPU s | Wall s | MiB | Internal | Measured | Pass |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|
| expand | 191 | 9.428 | 0.024 | 0.065 | 0.000 | 0.353 | 0.089 | 376.3 | 3.84e-06 | 2.976e-06 | yes |
| gram | 191 | 9.428 | 0.008 | 0.017 | 0.010 | 0.143 | 0.036 | 376.3 | 4.064e-06 | 3.253e-06 | yes |
| gram32 | 191 | 9.428 | 0.007 | 0.016 | 0.006 | 0.126 | 0.029 | 376.3 | 4.064e-06 | 3.254e-06 | yes |
| qr | 189 | 9.329 | 0.028 | 0.016 | 0.011 | 0.220 | 0.055 | 376.3 | 4.315e-06 | 3.143e-06 | yes |
| qr32 | 190 | 9.378 | 0.011 | 0.016 | 0.005 | 0.128 | 0.032 | 376.3 | 3.881e-06 | 2.94e-06 | yes |
| expand | 191 | 9.428 | 0.020 | 0.061 | 0.000 | 0.321 | 0.081 | 376.3 | 3.84e-06 | 2.976e-06 | yes |

### 2. Sector 2 at 6 GHz

729 rows, 2,912 direct and 8,697 distant columns. Right factor height 222. Tolerance 1e-05.

| Method | Rank | MB | Prep s | Range s | Lift s | CPU s | Wall s | MiB | Internal | Measured | Pass |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|
| expand | 379 | 37.409 | 0.158 | 0.367 | 0.000 | 2.091 | 0.525 | 582.9 | 4.224e-06 | 3.064e-06 | yes |
| gram | 383 | 37.804 | 0.033 | 0.111 | 0.070 | 0.855 | 0.214 | 582.9 | 4.142e-06 | 3.447e-06 | yes |
| gram32 | 383 | 37.804 | 0.048 | 0.103 | 0.044 | 0.784 | 0.196 | 582.9 | 4.142e-06 | 3.449e-06 | yes |
| qr | 379 | 37.409 | 0.185 | 0.128 | 0.070 | 1.519 | 0.384 | 582.9 | 4.155e-06 | 3.023e-06 | yes |
| qr32 | 378 | 37.310 | 0.077 | 0.113 | 0.037 | 0.907 | 0.227 | 582.9 | 4.32e-06 | 3.115e-06 | yes |
| expand | 379 | 37.409 | 0.146 | 0.356 | 0.000 | 1.998 | 0.502 | 594.6 | 4.224e-06 | 3.064e-06 | yes |

### 3. Sector 0 at 6 GHz

729 rows, 2,913 direct and 8,696 distant columns. Right factor height 163. Tolerance 3e-05.

| Method | Rank | MB | Prep s | Range s | Lift s | CPU s | Wall s | MiB | Internal | Measured | Pass |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|
| expand | 319 | 31.487 | 0.201 | 0.356 | 0.000 | 2.224 | 0.557 | 768.8 | 1.259e-05 | 1.134e-05 | yes |
| gram | 320 | 31.585 | 0.021 | 0.092 | 0.045 | 0.626 | 0.159 | 768.8 | 1.283e-05 | 1.106e-05 | yes |
| gram32 | 320 | 31.585 | 0.024 | 0.121 | 0.028 | 0.686 | 0.173 | 768.8 | 1.283e-05 | 1.106e-05 | yes |
| qr | 318 | 31.388 | 0.953 | 0.502 | 0.097 | 4.908 | 1.553 | 768.8 | 1.262e-05 | 1.136e-05 | yes |
| qr32 | 318 | 31.388 | 0.110 | 0.194 | 0.024 | 1.064 | 0.328 | 768.8 | 1.262e-05 | 1.136e-05 | yes |
| expand | 319 | 31.487 | 0.152 | 0.462 | 0.000 | 1.981 | 0.614 | 769.9 | 1.259e-05 | 1.134e-05 | yes |

### 3. Sector 2 at 6 GHz

1,458 rows, 5,826 direct and 17,392 distant columns. Right factor height 326. Tolerance 3e-05.

| Method | Rank | MB | Prep s | Range s | Lift s | CPU s | Wall s | MiB | Internal | Measured | Pass |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|
| expand | 648 | 127.920 | 1.429 | 2.897 | 0.000 | 16.094 | 4.326 | 1601.7 | 1.288e-05 | 9.123e-06 | yes |
| gram | 654 | 129.105 | 0.131 | 0.623 | 0.338 | 4.360 | 1.092 | 1601.7 | 1.276e-05 | 9.006e-06 | yes |
| gram32 | 654 | 129.105 | 0.129 | 0.746 | 0.203 | 4.137 | 1.079 | 1601.7 | 1.276e-05 | 9.007e-06 | yes |
| qr | 648 | 127.920 | 0.530 | 0.639 | 0.345 | 6.021 | 1.514 | 1601.7 | 1.275e-05 | 9.036e-06 | yes |
| qr32 | 648 | 127.920 | 0.326 | 0.899 | 0.211 | 4.835 | 1.436 | 1601.7 | 1.276e-05 | 9.05e-06 | yes |
| expand | 648 | 127.920 | 1.189 | 2.996 | 0.000 | 14.455 | 4.186 | 1602.1 | 1.288e-05 | 9.123e-06 | yes |

### 4. Sector 0 at 10 GHz

461 rows, 3,682 direct and 11,020 distant columns. Right factor height 139. Tolerance 1e-05.

| Method | Rank | MB | Prep s | Range s | Lift s | CPU s | Wall s | MiB | Internal | Measured | Pass |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|
| expand | 324 | 39.302 | 0.099 | 0.423 | 0.000 | 2.070 | 0.522 | 912.4 | 4.32e-06 | 3.244e-06 | yes |
| gram | 326 | 39.545 | 0.020 | 0.078 | 0.057 | 0.623 | 0.155 | 912.4 | 4.305e-06 | 3.138e-06 | yes |
| gram32 | 326 | 39.545 | 0.020 | 0.084 | 0.032 | 0.544 | 0.136 | 912.4 | 4.305e-06 | 3.139e-06 | yes |
| qr | 324 | 39.302 | 0.094 | 0.076 | 0.057 | 0.911 | 0.228 | 912.4 | 4.239e-06 | 3.19e-06 | yes |
| qr32 | 324 | 39.302 | 0.042 | 0.077 | 0.028 | 0.590 | 0.147 | 912.4 | 4.244e-06 | 3.199e-06 | yes |
| expand | 324 | 39.302 | 0.083 | 0.281 | 0.000 | 1.455 | 0.364 | 923.9 | 4.32e-06 | 3.244e-06 | yes |

### 4. Sector 2 at 10 GHz

923 rows, 7,363 direct and 22,037 distant columns. Right factor height 278. Tolerance 1e-05.

| Method | Rank | MB | Prep s | Range s | Lift s | CPU s | Wall s | MiB | Internal | Measured | Pass |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|
| expand | 648 | 157.194 | 0.552 | 1.947 | 0.000 | 9.676 | 2.499 | 1674.1 | 4.299e-06 | 3.058e-06 | yes |
| gram | 656 | 159.135 | 0.115 | 0.631 | 0.380 | 4.329 | 1.126 | 1674.1 | 4.293e-06 | 3.029e-06 | yes |
| gram32 | 656 | 159.135 | 0.159 | 0.592 | 0.217 | 3.827 | 0.968 | 1674.1 | 4.293e-06 | 3.03e-06 | yes |
| qr | 648 | 157.194 | 0.715 | 0.525 | 0.364 | 6.398 | 1.605 | 1674.1 | 4.305e-06 | 3.064e-06 | yes |
| qr32 | 648 | 157.194 | 0.273 | 0.523 | 0.200 | 3.976 | 0.996 | 1674.1 | 4.299e-06 | 3.064e-06 | yes |
| expand | 648 | 157.194 | 0.866 | 2.085 | 0.000 | 11.691 | 2.951 | 1674.3 | 4.299e-06 | 3.058e-06 | yes |

### 5. Sector 0 at 10 GHz

922 rows, 7,363 direct and 22,037 distant columns. Right factor height 200. Tolerance 3e-05.

| Method | Rank | MB | Prep s | Range s | Lift s | CPU s | Wall s | MiB | Internal | Measured | Pass |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|
| expand | 554 | 134.387 | 0.453 | 2.725 | 0.000 | 12.396 | 3.178 | 2203.0 | 1.292e-05 | 9.188e-06 | yes |
| gram | 557 | 135.115 | 0.094 | 0.873 | 0.343 | 5.197 | 1.310 | 2203.0 | 1.286e-05 | 9.091e-06 | yes |
| gram32 | 557 | 135.115 | 0.090 | 0.460 | 0.134 | 2.736 | 0.685 | 2203.0 | 1.286e-05 | 9.091e-06 | yes |
| qr | 556 | 134.872 | 0.366 | 0.429 | 0.264 | 4.220 | 1.058 | 2203.0 | 1.281e-05 | 9.084e-06 | yes |
| qr32 | 556 | 134.872 | 0.161 | 0.448 | 0.135 | 2.981 | 0.745 | 2203.0 | 1.281e-05 | 9.088e-06 | yes |
| expand | 554 | 134.387 | 0.407 | 1.846 | 0.000 | 8.982 | 2.253 | 2203.9 | 1.292e-05 | 9.188e-06 | yes |

### 5. Sector 2 at 10 GHz

1,844 rows, 14,726 direct and 44,074 distant columns. Right factor height 400. Tolerance 3e-05.

| Method | Rank | MB | Prep s | Range s | Lift s | CPU s | Wall s | MiB | Internal | Measured | Pass |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|
| expand | 1109 | 538.034 | 3.329 | 17.490 | 0.000 | 75.056 | 20.820 | 5057.8 | 1.292e-05 | 9.181e-06 | yes |
| gram | 1114 | 540.459 | 0.473 | 3.188 | 1.950 | 22.028 | 5.612 | 5057.8 | 1.295e-05 | 9.142e-06 | yes |
| gram32 | 1114 | 540.459 | 0.438 | 3.846 | 0.930 | 20.449 | 5.215 | 5057.8 | 1.295e-05 | 9.143e-06 | yes |
| qr | 1109 | 538.034 | 2.301 | 3.473 | 2.219 | 31.544 | 7.994 | 5057.8 | 1.295e-05 | 9.205e-06 | yes |
| qr32 | 1110 | 538.519 | 1.165 | 3.436 | 0.950 | 21.729 | 5.552 | 5057.8 | 1.287e-05 | 9.141e-06 | yes |
| expand | 1109 | 538.034 | 3.095 | 13.355 | 0.000 | 62.779 | 16.450 | 5058.1 | 1.292e-05 | 9.181e-06 | yes |

### 6. Sector 0 at 10 GHz

925 rows, 7,363 direct and 22,037 distant columns. Right factor height 147. Tolerance 0.0001.

| Method | Rank | MB | Prep s | Range s | Lift s | CPU s | Wall s | MiB | Internal | Measured | Pass |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|
| expand | 95 | 23.047 | 0.378 | 0.327 | 0.000 | 2.666 | 0.705 | 1849.5 | 4.039e-05 | 3.135e-05 | yes |
| gram | 95 | 23.047 | 0.044 | 0.089 | 0.032 | 0.650 | 0.165 | 1849.5 | 3.812e-05 | 2.928e-05 | yes |
| gram32 | 95 | 23.047 | 0.043 | 0.085 | 0.020 | 0.591 | 0.148 | 1849.5 | 3.812e-05 | 2.928e-05 | yes |
| qr | 95 | 23.047 | 0.228 | 0.090 | 0.033 | 1.406 | 0.351 | 1849.5 | 4.058e-05 | 3.18e-05 | yes |
| qr32 | 95 | 23.047 | 0.097 | 0.087 | 0.020 | 0.811 | 0.204 | 1849.5 | 4.056e-05 | 3.181e-05 | yes |
| expand | 95 | 23.047 | 0.332 | 0.309 | 0.000 | 2.564 | 0.642 | 1852.6 | 4.039e-05 | 3.135e-05 | yes |

### 6. Sector 2 at 10 GHz

1,850 rows, 14,726 direct and 44,074 distant columns. Right factor height 294. Tolerance 0.0001.

| Method | Rank | MB | Prep s | Range s | Lift s | CPU s | Wall s | MiB | Internal | Measured | Pass |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|
| expand | 188 | 91.218 | 2.344 | 2.319 | 0.000 | 17.589 | 4.663 | 4008.6 | 4.218e-05 | 3.104e-05 | yes |
| gram | 188 | 91.218 | 0.266 | 0.604 | 0.226 | 4.232 | 1.096 | 4008.6 | 4.303e-05 | 3.14e-05 | yes |
| gram32 | 188 | 91.218 | 0.271 | 0.584 | 0.139 | 3.834 | 0.994 | 4008.6 | 4.303e-05 | 3.14e-05 | yes |
| qr | 190 | 92.188 | 2.083 | 0.605 | 0.241 | 11.124 | 2.929 | 4008.6 | 3.816e-05 | 3.002e-05 | yes |
| qr32 | 189 | 91.703 | 0.650 | 0.664 | 0.124 | 5.533 | 1.438 | 4008.6 | 4.312e-05 | 3.192e-05 | yes |
| expand | 188 | 91.218 | 2.324 | 3.261 | 0.000 | 21.116 | 5.585 | 4008.6 | 4.218e-05 | 3.104e-05 | yes |

## Repeat

~~~bash
mkdir -p scratch
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
(
  python -m checks.tiling_trial --old --kind pec --ghz 4.0 --leaf 1280 --offset -1 --level 1 --width 0 --cap 8388608 || exit
  python -m checks.tiling_trial --old --kind loaded --ghz 4.0 --leaf 2048 --offset -1 --level 1 --width 0 --cap 8388608 || exit
  python -m checks.tiling_trial --old --kind loaded --ghz 6.0 --leaf 2048 --offset -1 --level 1 --width 6 --cap 8388608 || exit
  python -m checks.tiling_trial --old --kind loaded --ghz 10.0 --leaf 2048 --offset -1 --level 1 --width 5 --cap 8388608 || exit
  python -m checks.tiling_trial --old --kind pec --ghz 10.0 --leaf 1280 --offset -1 --level 1 --width 8 --cap 8388608 || exit
  python -m checks.tiling_trial --old --kind loaded --ghz 10.0 --leaf 2048 --offset -21 --level 1 --width 5 --cap 8388608 || exit
) >results/tile_samples.jsonl
(
  python -m checks.condense_trial --old --kind loaded --ghz 4.0 --leaf 2048 --offset -1 --level 1 --blocks 0 2 --tolerance 3e-05 || exit
  python -m checks.condense_trial --old --kind pec --ghz 6.0 --leaf 1280 --offset -1 --level 1 --blocks 0 2 --tolerance 1e-05 || exit
  python -m checks.condense_trial --old --kind loaded --ghz 6.0 --leaf 2048 --offset -1 --level 1 --blocks 0 2 --tolerance 3e-05 || exit
  python -m checks.condense_trial --old --kind pec --ghz 10.0 --leaf 1280 --offset -1 --level 1 --blocks 0 2 --tolerance 1e-05 || exit
  python -m checks.condense_trial --old --kind loaded --ghz 10.0 --leaf 2048 --offset -1 --level 1 --blocks 0 2 --tolerance 3e-05 || exit
  python -m checks.condense_trial --old --kind loaded --ghz 10.0 --leaf 2048 --offset -5 --level 1 --blocks 0 2 --tolerance 0.0001 || exit
) >results/condensed.jsonl
python -m checks.panel_report
~~~
