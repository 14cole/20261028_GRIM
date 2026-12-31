# Replaying a full physical symmetry sector

Linux x64, AMD EPYC 9V74 80-Core Processor, four-core quota, four native and BLAS threads. Every run starts a fresh process. Use the 100 inch assembly rocket at survey resolution with 100 + 15j Ω. Save the largest D4 sector before recompression or factorization. This includes both electric and magnetic currents, all diagonal and rectangular blocks, the independent projection, transmit vectors and receive rows. Each trial uses these same arrays. Storage for the archive is additional to solver RAM. It is for testing only.

## Freeze and reload

Call the production axial assembly. The time columns include the mesh, all symmetry sectors, source and receive preparation. Exclude file I/O and the following check. Compare the original and reloaded operators on 12 seeded test vectors, first by full products, then by comparing the signed projection with separately integrated rows. Restore error is a relative Frobenius norm. Projection error is the maximum difference in 2-norm relative to the full result in each column. Peak MiB includes verification.

| GHz | All | Sector | Leaf | Input MB | RHS | Wall s | CPU s | MiB | Restore error | Projection error |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | 75,024 | 18,756 | 1280 | 584.76 | 128 | 74.087 | 251.078 | 1670.8 | 0 | 4.658e-07 |

## Factorization and solves

Current reproduces the solver at 90275f8 with a 1,536-current minimum for packed LDLᵀ. The profiled repeat measures cumulative function time with cProfile. Plain omits the protected row interpolant. Adaptive adjusts batch sizes to the observed decay of the projected residual. Tri and svd3 try [column bands](BANDS.md) for sufficiently large wide stacks. The trials still attempt row interpolation first. A rejected band falls back on an intact copy. Quarter first merges four groups of strips when at least eight strips are available. Qsvd uses the same partition with svd3 on the nearest quarter only. See also the [isolated join](CHAIN.md). The size and shape gates can suppress a trial completely. The table after the error checks counts actual attempts.

Total excludes reading inputs, computing the unprojected residual and writing results. Combine, expand, LU and join are portions of factor time. LU includes packed LDLᵀ. Solve includes the independent projection check. MiB is process peak before reopening the source. Factor MB counts only persistent factor arrays.

| GHz | Method | Total s | CPU s | Combine s | Expand s | LU s | Join s | Solve s | Rank | Factor MB | MiB |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | current | 23.938 | 93.761 | 8.148 | 0.200 | 2.669 | 11.938 | 0.981 | 1283 | 627.53 | 933.6 |
| 4 | profile | 17.146 | 67.041 | 3.900 | 0.126 | 1.937 | 10.261 | 0.920 | 1283 | 627.53 | 933.8 |
| 4 | plain | 15.819 | 62.656 | 4.089 | 0.177 | 1.872 | 8.687 | 0.992 | 1283 | 627.53 | 933.6 |
| 4 | adaptive | 21.449 | 84.649 | 6.073 | 0.212 | 1.897 | 12.320 | 0.946 | 1276 | 628.85 | 936.4 |
| 4 | tri | 19.184 | 75.830 | 5.084 | 0.134 | 1.976 | 11.095 | 0.892 | 1283 | 652.57 | 972.4 |
| 4 | svd3 | 16.890 | 66.749 | 4.367 | 0.141 | 1.744 | 9.453 | 1.183 | 1283 | 643.22 | 969.4 |
| 4 | quarter | 14.443 | 57.447 | 3.828 | 0.130 | 1.681 | 7.909 | 0.893 | 1283 | 628.22 | 935.5 |
| 4 | qsvd | 24.173 | 95.054 | 7.020 | 0.227 | 2.463 | 13.546 | 0.912 | 1283 | 628.22 | 935.4 |
| 4 | repeat1 | 20.898 | 82.760 | 6.369 | 0.128 | 1.843 | 11.637 | 0.920 | 1283 | 627.53 | 933.6 |
| 4 | denseAuto | 20.821 | 80.150 | 1.631 | 0.733 | 10.890 | 6.559 | 1.005 | 503 | 646.25 | 1707.1 |
| 4 | ldl | 15.368 | 60.864 | 4.058 | 0.146 | 1.801 | 8.501 | 0.860 | 1283 | 584.58 | 933.6 |
| 4 | dense5 | 18.671 | 73.752 | 3.717 | 0.623 | 5.217 | 8.170 | 0.943 | 1283 | 629.58 | 938.7 |
| 4 | qsvd480 | 14.522 | 57.761 | 3.991 | 0.122 | 1.497 | 7.990 | 0.921 | 1283 | 628.22 | 935.7 |
| 4 | wide | 15.344 | 60.711 | 3.938 | 0.123 | 1.669 | 8.686 | 0.926 | 1283 | 627.53 | 933.8 |
| 4 | dense25 | 16.705 | 65.968 | 4.507 | 0.385 | 2.272 | 8.690 | 0.849 | 1283 | 576.93 | 933.5 |
| 4 | single | 15.659 | 62.241 | 4.011 | 0.129 | 1.576 | 8.996 | 0.946 | 1283 | 627.53 | 933.5 |
| 4 | medium | 14.526 | 57.573 | 3.816 | 0.123 | 1.577 | 8.044 | 0.965 | 1283 | 627.53 | 933.5 |
| 4 | repeat2 | 15.678 | 62.132 | 3.859 | 0.123 | 1.534 | 9.225 | 0.935 | 1283 | 627.53 | 933.7 |
| 4 | panels | 16.932 | 67.066 | 4.360 | 0.171 | 1.774 | 9.694 | 0.931 | 1283 | 627.53 | 933.7 |
| 4 | column | 17.348 | 69.064 | 4.045 | 0.129 | 2.175 | 10.037 | 0.960 | 1283 | 627.53 | 933.6 |
| 4 | lu | 17.048 | 67.512 | 4.268 | 0.116 | 2.113 | 9.640 | 0.908 | 1283 | 732.72 | 1029.4 |
| 4 | svd2 | 17.871 | 70.752 | 3.189 | 0.130 | 1.675 | 11.517 | 1.358 | 1516 | 686.96 | 1059.7 |
| 4 | dense10 | 27.462 | 106.136 | 0.854 | 1.553 | 19.555 | 4.264 | 1.235 | 503 | 804.38 | 1707.1 |
| 4 | repeat3 | 16.831 | 66.779 | 4.483 | 0.135 | 1.614 | 9.713 | 0.886 | 1283 | 627.53 | 933.7 |
| 4 | r1-current | 16.587 | 65.330 | 3.814 | 0.125 | 1.758 | 9.740 | 1.148 | 1283 | 627.53 | 933.4 |
| 4 | r1-medium | 15.253 | 60.287 | 4.084 | 0.132 | 2.071 | 8.087 | 0.877 | 1283 | 627.53 | 933.7 |
| 4 | r1-ldl | 14.908 | 59.243 | 3.717 | 0.126 | 1.711 | 8.505 | 0.847 | 1283 | 584.58 | 933.8 |
| 4 | r1-packed256 | 15.024 | 59.544 | 3.816 | 0.126 | 1.625 | 8.315 | 1.139 | 1283 | 584.58 | 933.6 |
| 4 | r1-wide | 16.556 | 65.178 | 4.762 | 0.142 | 1.930 | 8.818 | 0.901 | 1283 | 627.53 | 933.8 |
| 4 | r1-quarter | 14.601 | 58.158 | 4.179 | 0.139 | 1.556 | 7.843 | 0.883 | 1283 | 628.22 | 935.7 |
| 4 | r1-packed768 | 15.221 | 60.042 | 4.181 | 0.120 | 1.667 | 8.208 | 1.044 | 1283 | 584.58 | 933.8 |
| 4 | r1-dense25 | 15.216 | 60.234 | 3.642 | 0.298 | 2.244 | 8.109 | 0.920 | 1283 | 576.93 | 933.7 |
| 4 | r2-dense25 | 16.253 | 64.369 | 3.718 | 0.307 | 2.134 | 9.182 | 0.908 | 1283 | 576.93 | 933.4 |
| 4 | r2-packed768 | 14.763 | 58.569 | 3.551 | 0.120 | 1.570 | 8.642 | 0.878 | 1283 | 584.58 | 933.5 |
| 4 | r2-quarter | 15.710 | 62.444 | 4.696 | 0.176 | 1.929 | 8.050 | 0.858 | 1283 | 628.22 | 935.4 |
| 4 | r2-wide | 16.304 | 64.650 | 5.126 | 0.175 | 1.889 | 8.250 | 0.859 | 1283 | 627.53 | 933.8 |
| 4 | r2-packed256 | 15.705 | 62.231 | 3.742 | 0.145 | 1.614 | 8.891 | 1.311 | 1283 | 584.58 | 933.5 |
| 4 | r2-ldl | 14.773 | 58.550 | 4.078 | 0.121 | 1.598 | 8.064 | 0.910 | 1283 | 584.58 | 933.4 |
| 4 | r2-medium | 16.450 | 65.096 | 3.876 | 0.120 | 1.558 | 9.857 | 1.037 | 1283 | 627.53 | 933.4 |
| 4 | r2-current | 14.403 | 57.120 | 3.522 | 0.121 | 1.528 | 8.385 | 0.846 | 1283 | 627.53 | 933.6 |
| 4 | r3-ldl | 14.268 | 56.368 | 3.567 | 0.126 | 1.601 | 8.081 | 0.889 | 1283 | 584.58 | 933.9 |
| 4 | r3-wide | 14.402 | 57.085 | 3.534 | 0.133 | 1.911 | 7.972 | 0.849 | 1283 | 627.53 | 933.8 |
| 4 | r3-current | 17.470 | 69.109 | 4.251 | 0.191 | 1.785 | 10.208 | 1.032 | 1283 | 627.53 | 933.8 |
| 4 | r3-dense25 | 16.110 | 64.050 | 4.047 | 0.316 | 2.938 | 7.956 | 0.851 | 1283 | 576.93 | 933.7 |
| 4 | r3-quarter | 16.507 | 65.473 | 4.173 | 0.122 | 1.596 | 9.336 | 1.278 | 1283 | 628.22 | 935.4 |
| 4 | r3-medium | 15.804 | 62.873 | 3.842 | 0.137 | 1.850 | 9.116 | 0.858 | 1283 | 627.53 | 933.4 |
| 4 | r3-packed768 | 19.231 | 72.977 | 4.074 | 0.174 | 2.085 | 11.910 | 0.987 | 1283 | 584.58 | 933.5 |
| 4 | r3-packed256 | 15.892 | 62.941 | 4.306 | 0.125 | 1.759 | 8.755 | 0.947 | 1283 | 584.58 | 933.8 |

## Error on every excitation

Take an evenly spaced subset of the nonzero polarization and lift columns of the 360-look cut after angular symmetry. Check all currents against all stored matrix rows in complex double. Full is the largest relative residual over those columns. Projected uses the independent directly integrated witness rows. Defect is the difference between the two matrix actions under the projection. Normalize each by the norm of the corresponding full weighted right-hand side. The stored input already includes assembly approximations. MiB here includes the second copy used in the checks.

Compare with current using the maximum relative 2-norm change in currents and the change of each complex reaction with its matching receive column. The last two dB columns split the reactions at −40 dB relative to their peak. These are individual sector contributions. They do not determine the RCS without all sectors.

| GHz | Method | Full | Projected | Defect | Δ current | Δ reaction / peak | Worst dB | Weak worst dB | MiB |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | current | 1.108e-06 | 1.714e-06 | 1.16e-06 | 0 | 0 | 0 | 0 | 1152.4 |
| 4 | profile | 1.108e-06 | 1.714e-06 | 1.16e-06 | 0 | 0 | 0 | 0 | 1152.8 |
| 4 | plain | 1.108e-06 | 1.714e-06 | 1.16e-06 | 0 | 0 | 0 | 0 | 1152.8 |
| 4 | adaptive | 1.048e-06 | 1.643e-06 | 1.16e-06 | 3.477e-06 | 1.258e-07 | 1.979e-05 | 0.00514 | 1158.3 |
| 4 | tri | 1.29e-06 | 1.799e-06 | 1.16e-06 | 3.063e-06 | 2.978e-08 | 1.124e-05 | 0.0005817 | 1152.5 |
| 4 | svd3 | 1.292e-06 | 1.817e-06 | 1.16e-06 | 3.086e-06 | 2.708e-08 | 8.765e-06 | 0.0004417 | 1153.1 |
| 4 | quarter | 1.108e-06 | 1.687e-06 | 1.16e-06 | 2.864e-06 | 2.909e-08 | 7.594e-06 | 0.0003558 | 1157.8 |
| 4 | qsvd | 1.108e-06 | 1.687e-06 | 1.16e-06 | 2.864e-06 | 2.909e-08 | 7.594e-06 | 0.0003558 | 1157.7 |
| 4 | repeat1 | 1.108e-06 | 1.714e-06 | 1.16e-06 | 0 | 0 | 0 | 0 | 1152.5 |
| 4 | denseAuto | 9.941e-07 | 1.651e-06 | 1.16e-06 | 2.578e-06 | 5.828e-08 | 1.026e-05 | 0.001241 | 1707.1 |
| 4 | ldl | 1.115e-06 | 1.651e-06 | 1.16e-06 | 2.372e-06 | 4.276e-08 | 8.493e-06 | 0.001365 | 1152.4 |
| 4 | dense5 | 9.963e-07 | 1.628e-06 | 1.16e-06 | 3.137e-06 | 4.667e-08 | 1.654e-05 | 0.001387 | 1152.5 |
| 4 | qsvd480 | 1.108e-06 | 1.687e-06 | 1.16e-06 | 2.864e-06 | 2.909e-08 | 7.594e-06 | 0.0003558 | 1158.2 |
| 4 | wide | 1.102e-06 | 1.683e-06 | 1.16e-06 | 2.206e-06 | 8.865e-08 | 6.943e-06 | 0.0008369 | 1152.6 |
| 4 | dense25 | 1.098e-06 | 1.733e-06 | 1.16e-06 | 2.504e-06 | 4.459e-08 | 1.2e-05 | 0.001435 | 1152.6 |
| 4 | single | 1.103e-06 | 1.709e-06 | 1.16e-06 | 1.095e-06 | 2.227e-08 | 4.448e-06 | 0.0001878 | 1152.6 |
| 4 | medium | 1.099e-06 | 1.678e-06 | 1.16e-06 | 2.409e-06 | 5.357e-08 | 8.521e-06 | 0.001464 | 1152.5 |
| 4 | repeat2 | 1.108e-06 | 1.714e-06 | 1.16e-06 | 0 | 0 | 0 | 0 | 1152.5 |
| 4 | panels | 1.076e-06 | 1.65e-06 | 1.16e-06 | 2.52e-06 | 3.193e-08 | 9.703e-06 | 0.001027 | 1152.5 |
| 4 | column | 1.097e-06 | 1.716e-06 | 1.16e-06 | 1.191e-06 | 2.508e-08 | 3.813e-06 | 0.0002896 | 1152.7 |
| 4 | lu | 1.086e-06 | 1.713e-06 | 1.16e-06 | 1.852e-06 | 3.41e-08 | 5.909e-06 | 0.0004137 | 1152.5 |
| 4 | svd2 | 1.291e-06 | 1.869e-06 | 1.16e-06 | 4.012e-06 | 7.18e-08 | 1.38e-05 | 0.001334 | 1152.9 |
| 4 | dense10 | 8.119e-07 | 1.466e-06 | 1.16e-06 | 3.626e-06 | 7.976e-08 | 1.885e-05 | 0.001273 | 1707.1 |
| 4 | repeat3 | 1.108e-06 | 1.714e-06 | 1.16e-06 | 0 | 0 | 0 | 0 | 1152.7 |
| 4 | r1-current | 1.108e-06 | 1.714e-06 | 1.16e-06 | 0 | 0 | 0 | 0 | 1152.5 |
| 4 | r1-medium | 1.099e-06 | 1.678e-06 | 1.16e-06 | 2.409e-06 | 5.357e-08 | 8.521e-06 | 0.001464 | 1152.3 |
| 4 | r1-ldl | 1.115e-06 | 1.651e-06 | 1.16e-06 | 2.372e-06 | 4.276e-08 | 8.493e-06 | 0.001365 | 1152.7 |
| 4 | r1-packed256 | 1.108e-06 | 1.681e-06 | 1.16e-06 | 2.618e-06 | 4.042e-08 | 1.326e-05 | 0.0009088 | 1152.5 |
| 4 | r1-wide | 1.102e-06 | 1.683e-06 | 1.16e-06 | 2.206e-06 | 8.865e-08 | 6.943e-06 | 0.0008369 | 1152.5 |
| 4 | r1-quarter | 1.108e-06 | 1.687e-06 | 1.16e-06 | 2.864e-06 | 2.909e-08 | 7.594e-06 | 0.0003558 | 1157.9 |
| 4 | r1-packed768 | 1.108e-06 | 1.657e-06 | 1.16e-06 | 2.611e-06 | 4.364e-08 | 1.243e-05 | 0.00154 | 1152.6 |
| 4 | r1-dense25 | 1.098e-06 | 1.733e-06 | 1.16e-06 | 2.504e-06 | 4.459e-08 | 1.2e-05 | 0.001435 | 1152.3 |
| 4 | r2-dense25 | 1.098e-06 | 1.733e-06 | 1.16e-06 | 2.504e-06 | 4.459e-08 | 1.2e-05 | 0.001435 | 1152.5 |
| 4 | r2-packed768 | 1.108e-06 | 1.657e-06 | 1.16e-06 | 2.611e-06 | 4.364e-08 | 1.243e-05 | 0.00154 | 1152.6 |
| 4 | r2-quarter | 1.108e-06 | 1.687e-06 | 1.16e-06 | 2.864e-06 | 2.909e-08 | 7.594e-06 | 0.0003558 | 1157.9 |
| 4 | r2-wide | 1.102e-06 | 1.683e-06 | 1.16e-06 | 2.206e-06 | 8.865e-08 | 6.943e-06 | 0.0008369 | 1152.6 |
| 4 | r2-packed256 | 1.108e-06 | 1.681e-06 | 1.16e-06 | 2.618e-06 | 4.042e-08 | 1.326e-05 | 0.0009088 | 1152.4 |
| 4 | r2-ldl | 1.115e-06 | 1.651e-06 | 1.16e-06 | 2.372e-06 | 4.276e-08 | 8.493e-06 | 0.001365 | 1152.5 |
| 4 | r2-medium | 1.099e-06 | 1.678e-06 | 1.16e-06 | 2.409e-06 | 5.357e-08 | 8.521e-06 | 0.001464 | 1152.6 |
| 4 | r2-current | 1.108e-06 | 1.714e-06 | 1.16e-06 | 0 | 0 | 0 | 0 | 1152.4 |
| 4 | r3-ldl | 1.115e-06 | 1.651e-06 | 1.16e-06 | 2.372e-06 | 4.276e-08 | 8.493e-06 | 0.001365 | 1152.6 |
| 4 | r3-wide | 1.102e-06 | 1.683e-06 | 1.16e-06 | 2.206e-06 | 8.865e-08 | 6.943e-06 | 0.0008369 | 1152.6 |
| 4 | r3-current | 1.108e-06 | 1.714e-06 | 1.16e-06 | 0 | 0 | 0 | 0 | 1152.6 |
| 4 | r3-dense25 | 1.098e-06 | 1.733e-06 | 1.16e-06 | 2.504e-06 | 4.459e-08 | 1.2e-05 | 0.001435 | 1152.6 |
| 4 | r3-quarter | 1.108e-06 | 1.687e-06 | 1.16e-06 | 2.864e-06 | 2.909e-08 | 7.594e-06 | 0.0003558 | 1157.7 |
| 4 | r3-medium | 1.099e-06 | 1.678e-06 | 1.16e-06 | 2.409e-06 | 5.357e-08 | 8.521e-06 | 0.001464 | 1152.6 |
| 4 | r3-packed768 | 1.108e-06 | 1.657e-06 | 1.16e-06 | 2.611e-06 | 4.364e-08 | 1.243e-05 | 0.00154 | 1152.4 |
| 4 | r3-packed256 | 1.108e-06 | 1.681e-06 | 1.16e-06 | 2.618e-06 | 4.042e-08 | 1.326e-05 | 0.0009088 | 1152.7 |

## Operation counts

Rows shows the smallest permitted height for a band trial, and aspect the required ratio of width to height. The two pairs of counts give successful and attempted band and row interpolation calls. A successful local compression does not imply a smaller final rank. The last columns describe the resulting factor tree.

| GHz | Method | Rows | Aspect | Bands | Row interpolation | Dense leaves | Largest leaf | Joins |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|
| 4 | current | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |
| 4 | profile | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |
| 4 | plain | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |
| 4 | adaptive | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |
| 4 | tri | 800 | 3 | 1/1 | 0/0 | 12 | 4,738 | 11 |
| 4 | svd3 | 800 | 3 | 1/1 | 0/0 | 12 | 4,738 | 11 |
| 4 | quarter | 800 | 3 | 0/0 | 2/4 | 12 | 4,738 | 11 |
| 4 | qsvd | 800 | 3 | 0/0 | 2/4 | 12 | 4,738 | 11 |
| 4 | repeat1 | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |
| 4 | denseAuto | 800 | 3 | 0/0 | 0/0 | 7 | 9,454 | 6 |
| 4 | ldl | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |
| 4 | dense5 | 800 | 3 | 0/0 | 0/0 | 4 | 4,738 | 3 |
| 4 | qsvd480 | 480 | 3 | 0/0 | 2/4 | 12 | 4,738 | 11 |
| 4 | wide | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |
| 4 | dense25 | 800 | 3 | 0/0 | 0/0 | 7 | 4,738 | 6 |
| 4 | single | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |
| 4 | medium | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |
| 4 | repeat2 | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |
| 4 | panels | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |
| 4 | column | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |
| 4 | lu | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |
| 4 | svd2 | 480 | 1.8 | 3/5 | 0/0 | 12 | 4,738 | 11 |
| 4 | dense10 | 800 | 3 | 0/0 | 0/0 | 2 | 9,454 | 1 |
| 4 | repeat3 | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |
| 4 | r1-current | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |
| 4 | r1-medium | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |
| 4 | r1-ldl | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |
| 4 | r1-packed256 | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |
| 4 | r1-wide | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |
| 4 | r1-quarter | 800 | 3 | 0/0 | 2/4 | 12 | 4,738 | 11 |
| 4 | r1-packed768 | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |
| 4 | r1-dense25 | 800 | 3 | 0/0 | 0/0 | 7 | 4,738 | 6 |
| 4 | r2-dense25 | 800 | 3 | 0/0 | 0/0 | 7 | 4,738 | 6 |
| 4 | r2-packed768 | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |
| 4 | r2-quarter | 800 | 3 | 0/0 | 2/4 | 12 | 4,738 | 11 |
| 4 | r2-wide | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |
| 4 | r2-packed256 | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |
| 4 | r2-ldl | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |
| 4 | r2-medium | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |
| 4 | r2-current | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |
| 4 | r3-ldl | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |
| 4 | r3-wide | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |
| 4 | r3-current | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |
| 4 | r3-dense25 | 800 | 3 | 0/0 | 0/0 | 7 | 4,738 | 6 |
| 4 | r3-quarter | 800 | 3 | 0/0 | 2/4 | 12 | 4,738 | 11 |
| 4 | r3-medium | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |
| 4 | r3-packed768 | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |
| 4 | r3-packed256 | 800 | 3 | 0/0 | 0/0 | 12 | 4,738 | 11 |

## Additional factor and kernel trials

Dense25, dense5 and dense10 expand subtrees with at most 2,500, 5,000 and 10,000 currents before recompression and attempt a direct reciprocal factorization. DenseAuto uses the last limit when the sum of the ranks of the original upper strips is at least 0.19 times the node size. LDL lowers the packed factor threshold to 768. LU uses full pivoted storage at all leaves.

Panels, medium and wide use blocked LU width 192 and substitution widths 128, 256 and 768. Single and column set the complex product work limit to 1,280 and 96 million terms per BLAS call. Production uses 320 million for these calls. This is a change to tiling only. Svd2 allows svd3 bands starting at 480 rows and aspect 1.8. Qsvd480 lowers only the minimum stack height of qsvd.

At 4 GHz, 7 unprofiled current runs gave 14.40 to 23.94 s, median 16.83 s. Do not use the fastest individual observation to select a kernel.

## Repeated comparisons

Repeat with separate processes, first in the order below, then in reverse, then in a third order. Use these repeats for the aggregate timings. Packed256 and packed768 combine the smaller LDL threshold with medium and wide, respectively. Show medians for CPU and factor storage, maxima for errors and peak memory. Each of these trials is also in the individual tables above.

| GHz | Method | Passes | Minimum s | Median s | Maximum s | CPU s | Factor MB | MiB | Full residual | Weak worst dB |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | current | 3 | 14.40 | 16.59 | 17.47 | 65.33 | 627.53 | 933.8 | 1.11e-06 | 0 |
| 4 | medium | 3 | 15.25 | 15.80 | 16.45 | 62.87 | 627.53 | 933.7 | 1.1e-06 | 0.001464 |
| 4 | ldl | 3 | 14.27 | 14.77 | 14.91 | 58.55 | 584.58 | 933.9 | 1.11e-06 | 0.001365 |
| 4 | packed256 | 3 | 15.02 | 15.70 | 15.89 | 62.23 | 584.58 | 933.8 | 1.11e-06 | 0.0009088 |
| 4 | wide | 3 | 14.40 | 16.30 | 16.56 | 64.65 | 627.53 | 933.8 | 1.1e-06 | 0.0008369 |
| 4 | quarter | 3 | 14.60 | 15.71 | 16.51 | 62.44 | 628.22 | 935.7 | 1.11e-06 | 0.0003558 |
| 4 | packed768 | 3 | 14.76 | 15.22 | 19.23 | 60.04 | 584.58 | 933.8 | 1.11e-06 | 0.00154 |
| 4 | dense25 | 3 | 15.22 | 16.11 | 16.25 | 64.05 | 576.93 | 933.7 | 1.1e-06 | 0.001435 |

### Which change to keep

Try the 768-current LDLᵀ threshold on independent full sweeps. It reduced the median factor storage and elapsed time for the repeated physical sector test. Its largest weak difference stayed below 0.002 dB. The process peak was essentially unchanged. Neither the wider nor the narrower solve panels improved the LDL median. Expanding early under dense25 saved a little more factor storage at a cost in time. Quarter grouping did not reduce storage. These results do not establish the best setting on a different geometry, material or processor.


## Profile at 4 GHz

Inclusive times overlap for nested calls. Keep the first dozen named solver functions. The profile itself affects run time. The same row above gives its memory and solution checks.

| Module | Function | Calls | Inclusive s | Exclusive s |
|:---|:---|---:|---:|---:|
| hierarchy.py | `factor` | 1 | 16.226 | 0.000 |
| hierarchy.py | `factor` | 23 | 16.225 | 0.001 |
| hierarchy.py | `descendants` | 11 | 11.257 | 0.000 |
| lowrank.py | `__init__` | 11 | 10.261 | 0.002 |
| lowrank.py | `solve` | 34 | 7.032 | 0.021 |
| blocked.py | `product` | 195 | 4.122 | 4.109 |
| blocked.py | `subtract_view` | 450 | 4.009 | 3.995 |
| hierarchy.py | `combine` | 13 | 3.899 | 0.023 |
| lowrank.py | `approximate` | 7 | 3.630 | 0.074 |
| reciprocal.py | `solve` | 9 | 3.438 | 0.007 |
| blocked.py | `subtract` | 652 | 2.891 | 2.888 |
| lowrank.py | `project` | 53 | 2.802 | 2.668 |

## Reproduce from tools/FULL_WAVE

Keep the same ordering within each group to preserve the reference reactions. Omit all but the last command to print the report from the raw data.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
python -m unittest checks.test_tree_data
python -m checks.tree_data scratch/tree4.npz --ghz 4 --kind loaded --leaf 1280 --sector 2 --count 128 >results/tree_build4.jsonl
(
  python -m checks.tree_replay scratch/tree4.npz current --label current --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz current --label profile --batch 96 --shape 3 --minrows 800 --profile || exit
  python -m checks.tree_replay scratch/tree4.npz plain --label plain --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz adaptive --label adaptive --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz tri --label tri --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz svd3 --label svd3 --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz quarter --label quarter --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz qsvd --label qsvd --batch 96 --shape 3 --minrows 800 || exit
) >results/tree4.jsonl
(
  python -m checks.tree_replay scratch/tree4.npz current --label repeat1 --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz denseAuto --label denseAuto --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz ldl --label ldl --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz dense5 --label dense5 --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz qsvd --label qsvd480 --batch 96 --shape 3 --minrows 480 || exit
  python -m checks.tree_replay scratch/tree4.npz wide --label wide --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz dense25 --label dense25 --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz single --label single --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz medium --label medium --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz current --label repeat2 --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz panels --label panels --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz column --label column --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz lu --label lu --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz svd3 --label svd2 --batch 96 --shape 1.8 --minrows 480 || exit
  python -m checks.tree_replay scratch/tree4.npz dense10 --label dense10 --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz current --label repeat3 --batch 96 --shape 3 --minrows 800 || exit
) >results/tree_tune4.jsonl
(
  python -m checks.tree_replay scratch/tree4.npz current --label r1-current --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz medium --label r1-medium --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz ldl --label r1-ldl --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz packed256 --label r1-packed256 --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz wide --label r1-wide --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz quarter --label r1-quarter --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz packed768 --label r1-packed768 --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz dense25 --label r1-dense25 --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz dense25 --label r2-dense25 --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz packed768 --label r2-packed768 --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz quarter --label r2-quarter --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz wide --label r2-wide --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz packed256 --label r2-packed256 --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz ldl --label r2-ldl --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz medium --label r2-medium --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz current --label r2-current --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz ldl --label r3-ldl --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz wide --label r3-wide --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz current --label r3-current --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz dense25 --label r3-dense25 --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz quarter --label r3-quarter --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz medium --label r3-medium --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz packed768 --label r3-packed768 --batch 96 --shape 3 --minrows 800 || exit
  python -m checks.tree_replay scratch/tree4.npz packed256 --label r3-packed256 --batch 96 --shape 3 --minrows 800 || exit
) >results/tree_repeat4.jsonl
python -m checks.tree_report results/tree4.jsonl results/tree_tune4.jsonl results/tree_repeat4.jsonl --build results/tree_build4.jsonl
~~~
