# Low-frequency surface currents

Use an off-center sphere of radius 0.1 m with incident azimuth 23° and elevation 17°. Compare four channels at 168 directions with independent spherical Bessel series truncated after order eight. The analytical shape is smooth. The solver mesh has flat facets. The dB target covers responses through −40 dB of the reference peak. Give the percentage within 1 dB, worst dB error in band and below and counts over 3 dB in each group. Treat values at most 10⁻¹² of peak as analytical nulls. Weak error is zero if there are no weaker finite samples. ΔF is the maximum absolute complex difference over the reference peak. Null is the largest leakage over that peak. See [every difference over 1 dB](loop_misses.csv), including failed numerical trials. The JSON lines contain all computed phasors.

Linux x64, AMD EPYC 9V74 80-Core Processor, one thread for native operators and BLAS, low-priority jobs running with other tasks on a four-core quota. Report process CPU and wall seconds. Peak resident memory includes Python and the independent reference. The fixed-mesh process is reused for all methods and sizes at one subdivision. Its RSS is cumulative.

## Public solver near the original lower limit

One fresh process per calculation. Include mesh generation, a requested minimum of 300 and no angular interpolation or incident compression. PEC uses a 3% magnetic share. EFIE sets it to zero. Loaded uses 100 + 15j Ω. The dielectric has εᵣ = 2.25 − 0.08j and μᵣ = 1.18 − 0.035j. The original electrical-size check stopped below k₀D = 0.001 for longest extent D.

| k₀a | Model | Unknowns | Wall s | CPU s | MiB | Residual | Within 1 dB % | Worst dB | Weak dB | Over 3 dB | ΔF | Null |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.3 | pec | 456 | 1.721 | 0.972 | 76.2 | 3.22e-14 | 100.000 | 0.23646 | 0.4247 | 0/0 | 0.01599 | 0.000397 |
| 0.3 | efie | 456 | 1.003 | 0.852 | 76.5 | 3.49e-14 | 100.000 | 0.23974 | 0.53053 | 0/0 | 0.01594 | 0.000398 |
| 0.3 | loaded | 912 | 1.860 | 1.383 | 80.0 | 3.83e-15 | 100.000 | 0.19901 | 0 | 0/0 | 0.01393 | 0.000439 |
| 0.3 | dielectric | 912 | 5.721 | 1.316 | 79.5 | 4.74e-15 | 100.000 | 0.15833 | 0 | 0/0 | 0.01611 | 0.000125 |
| 0.03 | pec | 456 | 0.833 | 0.710 | 76.5 | 1.1e-12 | 100.000 | 0.7124 | 2.4994 | 0/0 | 0.01714 | 0.00034 |
| 0.03 | efie | 456 | 7.644 | 1.514 | 76.4 | 3.25e-12 | 100.000 | 0.29366 | 1.053 | 0/0 | 0.01609 | 0.000337 |
| 0.03 | loaded | 912 | 0.765 | 0.751 | 79.9 | 6.28e-15 | 100.000 | 0.24692 | 0.26991 | 0/0 | 0.0149 | 0.000312 |
| 0.03 | dielectric | 912 | 2.057 | 1.714 | 80.1 | 5.72e-14 | 100.000 | 0.15871 | 0 | 0/0 | 0.01582 | 0.000116 |
| 0.003 | pec | 456 | 0.821 | 0.666 | 76.3 | 1.14e-11 | 100.000 | 0.84668 | 2.8143 | 0/0 | 0.01737 | 0.00034 |
| 0.003 | efie | 456 | 2.560 | 0.728 | 76.3 | 2.65e-10 | 100.000 | 0.29759 | 1.0269 | 0/0 | 0.01609 | 0.000337 |
| 0.003 | loaded | 912 | 2.097 | 1.350 | 80.1 | 6.2e-15 | 100.000 | 0.79809 | 0.78388 | 0/0 | 0.01502 | 0.000309 |
| 0.003 | dielectric | 912 | 3.815 | 1.505 | 79.8 | 6.39e-13 | 100.000 | 0.15704 | 0 | 0/0 | 0.01583 | 0.000113 |
| 0.00051 | pec | 456 | 0.956 | 0.958 | 76.4 | 7.44e-11 | 100.000 | 0.84826 | 2.8184 | 0/0 | 0.01737 | 0.00034 |
| 0.00051 | efie | 456 | 17.868 | 1.081 | 76.2 | 1.11e-08 | 100.000 | 0.29763 | 1.0266 | 0/0 | 0.01609 | 0.000337 |
| 0.00051 | loaded | 912 | 2.073 | 1.017 | 79.8 | 7.75e-15 | 100.000 | 0.93612 | 6.8882 | 0/8 | 0.01502 | 0.000309 |
| 0.00051 | dielectric | 912 | 2.735 | 1.773 | 80.0 | 3.72e-12 | 100.000 | 0.16199 | 0 | 0/0 | 0.0161 | 0.00011 |

## Fixed approximating polyhedra

Take the same electric current fluxes in each method. Keep one subdivision fixed for each table. The tests here deliberately bypass the ordinary electrical-size and residual refusals. The timing covers assembly, excitation, double precision LU and radiation. It excludes preparation of the common mesh and the separate LAPACK reciprocal condition estimate RCOND. Residual is the largest Euclidean column error divided by the corresponding right-hand side norm in the system solved.

* EFIE assembles the ordinary electric equation. CFIE mixes in 3% magnetic testing.
* Project builds the original electric operator, then projects it into scaled loop and tree coordinates.
* Split assembles two balanced combinations using the same Helmholtz kernel. Separate scalar and vector potentials before multiplying by the electrical scales. Keep the charge contribution only on the tree block. Both projected variants remove the constant plane-wave term analytically on loops.

### Subdivision 1

| k₀a | Method | Unknowns | Wall s | CPU s | MiB | RCOND | Residual | Within 1 dB % | Worst dB | Weak dB | Over 3 dB | ΔF | Null |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.2 | efie | 120 | 4.735 | 0.299 | 70.2 | 0.000301 | 3.69e-15 | 0.000 | 1.4489 | 3.1717 | 0/2 | 0.1261 | 6.75e-08 |
| 0.2 | cfie | 120 | 3.914 | 0.234 | 70.2 | 0.000413 | 3.86e-15 | 0.000 | 1.2576 | 0.097129 | 0/0 | 0.1264 | 6.68e-08 |
| 0.2 | project | 120 | 0.337 | 0.244 | 72.0 | 0.000163 | 1e-15 | 0.000 | 1.4489 | 3.1717 | 0/2 | 0.1261 | 6.75e-08 |
| 0.2 | split | 120 | 0.760 | 0.483 | 72.0 | 0.000163 | 9.68e-16 | 0.000 | 1.4489 | 3.1717 | 0/2 | 0.1261 | 6.75e-08 |
| 0.02 | efie | 120 | 0.232 | 0.187 | 72.1 | 3.01e-06 | 3.83e-14 | 0.000 | 1.1795 | 1.2486 | 0/0 | 0.1264 | 6.78e-12 |
| 0.02 | cfie | 120 | 0.150 | 0.115 | 72.0 | 2.39e-05 | 3.53e-14 | 7.788 | 1.5476 | 6.814 | 0/2 | 0.1296 | 5.87e-12 |
| 0.02 | project | 120 | 0.161 | 0.140 | 72.1 | 0.000171 | 1.2e-15 | 0.000 | 1.1795 | 1.2486 | 0/0 | 0.1264 | 6.81e-12 |
| 0.02 | split | 120 | 0.327 | 0.241 | 72.1 | 0.000171 | 1.01e-15 | 0.000 | 1.1795 | 1.2486 | 0/0 | 0.1264 | 6.73e-12 |
| 0.002 | efie | 120 | 0.214 | 0.160 | 72.1 | 3.01e-08 | 4.2e-13 | 0.000 | 1.1803 | 1.2574 | 0/0 | 0.1264 | 3.33e-12 |
| 0.002 | cfie | 120 | 0.270 | 0.189 | 72.1 | 2.35e-06 | 3.89e-13 | 8.100 | 1.5826 | 7.8562 | 0/2 | 0.1299 | 1.83e-13 |
| 0.002 | project | 120 | 0.278 | 0.171 | 72.1 | 0.000172 | 9.26e-16 | 0.000 | 1.1803 | 1.2574 | 0/0 | 0.1264 | 4.03e-12 |
| 0.002 | split | 120 | 0.345 | 0.254 | 72.1 | 0.000172 | 1.01e-15 | 0.000 | 1.1803 | 1.2574 | 0/0 | 0.1264 | 5.87e-16 |
| 0.0002 | efie | 120 | 0.123 | 0.082 | 72.1 | 3.01e-10 | 3.73e-12 | 0.000 | 1.1803 | 1.2575 | 0/0 | 0.1264 | 8.54e-10 |
| 0.0002 | cfie | 120 | 0.048 | 0.048 | 72.1 | 2.35e-07 | 3.45e-12 | 8.100 | 1.583 | 7.869 | 0/2 | 0.1299 | 1.88e-12 |
| 0.0002 | project | 120 | 0.798 | 0.157 | 72.1 | 0.000172 | 7.8e-16 | 0.000 | 1.1803 | 1.2575 | 0/0 | 0.1264 | 3.17e-10 |
| 0.0002 | split | 120 | 1.075 | 0.381 | 72.1 | 0.000172 | 8.78e-16 | 0.000 | 1.1803 | 1.2575 | 0/0 | 0.1264 | 3.05e-16 |
| 2e-06 | efie | 120 | 0.336 | 0.123 | 72.1 | 3.01e-14 | 3.25e-10 | 0.000 | 1.1843 | 1.3129 | 0/0 | 0.1264 | 8.42e-06 |
| 2e-06 | cfie | 120 | 0.269 | 0.107 | 72.1 | 2.35e-09 | 3.97e-10 | 8.100 | 1.583 | 7.8691 | 0/2 | 0.1299 | 1.49e-10 |
| 2e-06 | project | 120 | 1.218 | 0.183 | 72.1 | 0.000172 | 8.25e-16 | 0.000 | 1.1833 | 1.2977 | 0/0 | 0.1264 | 2.24e-06 |
| 2e-06 | split | 120 | 1.115 | 0.502 | 72.1 | 0.000172 | 8.4e-16 | 0.000 | 1.1803 | 1.2575 | 0/0 | 0.1264 | 2.79e-16 |
| 2e-08 | efie | 120 | 0.353 | 0.288 | 72.1 | 1.51e-19 | 8.81e-05 | 1.558 | 67.41 | 58.632 | 610/2 | 37.39 | 37.2 |
| 2e-08 | cfie | 120 | 0.199 | 0.132 | 72.1 | 2.35e-11 | 3.53e-08 | 8.100 | 1.583 | 7.8691 | 0/2 | 0.1299 | 2.45e-08 |
| 2e-08 | project | 120 | 0.302 | 0.240 | 72.1 | 0.000225 | 1.19e-14 | 7.632 | 49.771 | 45.334 | 524/2 | 1.511 | 0.862 |
| 2e-08 | split | 120 | 0.490 | 0.364 | 72.1 | 0.000172 | 6.3e-16 | 0.000 | 1.1803 | 1.2575 | 0/0 | 0.1264 | 2.68e-16 |
| 2e-10 | efie | 120 | 0.290 | 0.218 | 72.1 | 1.02e-43 | 1.7e+15 | 0.000 | 417.16 | 416.84 | 642/2 | 1.682e+19 | 9.42e+18 |
| 2e-10 | cfie | 120 | 0.241 | 0.195 | 72.1 | 2.35e-13 | 3.08e-06 | 8.100 | 1.583 | 7.8691 | 0/2 | 0.1299 | 1.51e-06 |
| 2e-10 | project | 120 | 0.242 | 0.196 | 72.1 | 1.53e-08 | 7.01e-15 | 6.698 | 99.145 | 31.403 | 468/2 | 0.4176 | 8.36e-05 |
| 2e-10 | split | 120 | 0.333 | 0.252 | 72.1 | 0.000172 | 7.32e-16 | 0.000 | 1.1803 | 1.2575 | 0/0 | 0.1264 | 7.39e-17 |

### Subdivision 2

| k₀a | Method | Unknowns | Wall s | CPU s | MiB | RCOND | Residual | Within 1 dB % | Worst dB | Weak dB | Over 3 dB | ΔF | Null |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.2 | efie | 480 | 0.990 | 0.442 | 81.5 | 7.38e-05 | 9.03e-15 | 100.000 | 0.37506 | 0.81889 | 0/0 | 0.03374 | 1.66e-08 |
| 0.2 | cfie | 480 | 1.079 | 0.750 | 81.5 | 0.000131 | 9.2e-15 | 100.000 | 0.33245 | 0.088191 | 0/0 | 0.03382 | 1.66e-08 |
| 0.2 | project | 480 | 0.832 | 0.725 | 87.7 | 7.69e-06 | 1.81e-15 | 100.000 | 0.37506 | 0.81889 | 0/0 | 0.03374 | 1.66e-08 |
| 0.2 | split | 480 | 0.723 | 0.716 | 87.7 | 7.69e-06 | 1.66e-15 | 100.000 | 0.37506 | 0.81889 | 0/0 | 0.03374 | 1.66e-08 |
| 0.02 | efie | 480 | 0.943 | 0.732 | 87.9 | 7.39e-07 | 8.92e-14 | 100.000 | 0.29938 | 0.30554 | 0/0 | 0.03382 | 1.67e-12 |
| 0.02 | cfie | 480 | 7.290 | 0.594 | 87.7 | 8.55e-06 | 9.2e-14 | 100.000 | 0.38846 | 1.4131 | 0/0 | 0.0347 | 1.63e-12 |
| 0.02 | project | 480 | 10.447 | 0.793 | 87.9 | 7.89e-06 | 1.82e-15 | 100.000 | 0.29938 | 0.30554 | 0/0 | 0.03382 | 1.67e-12 |
| 0.02 | split | 480 | 4.365 | 0.913 | 87.9 | 7.89e-06 | 2.04e-15 | 100.000 | 0.29938 | 0.30554 | 0/0 | 0.03382 | 1.66e-12 |
| 0.002 | efie | 480 | 0.610 | 0.519 | 87.9 | 7.39e-09 | 8.68e-13 | 100.000 | 0.29958 | 0.30801 | 0/0 | 0.03382 | 3.32e-12 |
| 0.002 | cfie | 480 | 0.648 | 0.644 | 87.9 | 8.44e-07 | 9.38e-13 | 100.000 | 0.39757 | 1.5266 | 0/0 | 0.03479 | 2.81e-13 |
| 0.002 | project | 480 | 1.365 | 1.076 | 87.9 | 7.9e-06 | 1.76e-15 | 100.000 | 0.29958 | 0.30801 | 0/0 | 0.03382 | 8.93e-12 |
| 0.002 | split | 480 | 2.037 | 1.672 | 87.9 | 7.9e-06 | 1.7e-15 | 100.000 | 0.29958 | 0.30801 | 0/0 | 0.03382 | 5.21e-16 |
| 0.0002 | efie | 480 | 0.433 | 0.431 | 87.9 | 7.39e-11 | 7.95e-12 | 100.000 | 0.29958 | 0.30803 | 0/0 | 0.03382 | 4.03e-10 |
| 0.0002 | cfie | 480 | 0.643 | 0.585 | 87.9 | 8.44e-08 | 9.29e-12 | 100.000 | 0.39767 | 1.5278 | 0/0 | 0.03479 | 2.04e-12 |
| 0.0002 | project | 480 | 0.602 | 0.517 | 87.9 | 7.9e-06 | 1.74e-15 | 100.000 | 0.29958 | 0.30804 | 0/0 | 0.03382 | 5.41e-10 |
| 0.0002 | split | 480 | 0.831 | 0.805 | 87.9 | 7.9e-06 | 1.36e-15 | 100.000 | 0.29958 | 0.30804 | 0/0 | 0.03382 | 7.26e-16 |
| 2e-06 | efie | 480 | 0.473 | 0.396 | 87.9 | 7.4e-15 | 7.52e-10 | 100.000 | 0.31529 | 0.28364 | 0/0 | 0.03379 | 7.87e-06 |
| 2e-06 | cfie | 480 | 0.713 | 0.573 | 87.9 | 8.44e-10 | 9.42e-10 | 100.000 | 0.39768 | 1.5278 | 0/0 | 0.03479 | 1.66e-10 |
| 2e-06 | project | 480 | 0.652 | 0.531 | 87.9 | 7.91e-06 | 1.14e-15 | 100.000 | 0.3186 | 0.2683 | 0/0 | 0.03378 | 6.98e-06 |
| 2e-06 | split | 480 | 5.467 | 0.682 | 87.9 | 7.9e-06 | 1.24e-15 | 100.000 | 0.29958 | 0.30804 | 0/0 | 0.03382 | 4.32e-16 |
| 2e-08 | efie | 480 | 0.715 | 0.564 | 88.0 | 4.67e-21 | 6.7e-05 | 0.623 | 67.54 | 54.468 | 631/2 | 36.62 | 35.2 |
| 2e-08 | cfie | 480 | 3.234 | 0.833 | 87.9 | 8.44e-12 | 7.92e-08 | 100.000 | 0.39768 | 1.5278 | 0/0 | 0.03479 | 1.7e-08 |
| 2e-08 | project | 480 | 0.657 | 0.658 | 88.0 | 3.26e-06 | 2.85e-14 | 5.919 | 31.685 | 32.655 | 475/2 | 0.4403 | 0.078 |
| 2e-08 | split | 480 | 1.633 | 1.293 | 88.0 | 7.9e-06 | 1.28e-15 | 100.000 | 0.29958 | 0.30804 | 0/0 | 0.03382 | 7.97e-16 |
| 2e-10 | efie | 480 | 0.782 | 0.531 | 88.1 | 8.02e-43 | 1.51e+16 | 0.000 | 423.01 | 429.44 | 642/2 | 2.193e+19 | 2.08e+19 |
| 2e-10 | cfie | 480 | 0.788 | 0.616 | 88.1 | 8.44e-14 | 7.69e-06 | 100.000 | 0.39768 | 1.5278 | 0/0 | 0.03479 | 9.63e-07 |
| 2e-10 | project | 480 | 1.237 | 0.959 | 88.1 | 3.63e-10 | 4.26e-14 | 7.009 | 88.241 | 32.276 | 462/2 | 0.3559 | 3.63e-05 |
| 2e-10 | split | 480 | 1.396 | 1.085 | 88.1 | 7.9e-06 | 1.37e-15 | 100.000 | 0.29958 | 0.30804 | 0/0 | 0.03382 | 4.29e-16 |

## Production loop and tree basis

Same translated sphere as the first table with the stabilized solver explicitly selected. The residual is in scaled coordinates.

| k₀a | Model | Unknowns | Wall s | CPU s | MiB | Residual | Within 1 dB % | Worst dB | Weak dB | Over 3 dB | ΔF | Null |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.2 | release | 456 | 2.295 | 1.805 | 85.3 | 1.28e-15 | 100.000 | 0.23344 | 1.166 | 0/0 | 0.01603 | 0.000363 |
| 0.03 | release | 456 | 3.477 | 2.511 | 85.8 | 1.24e-15 | 100.000 | 0.29366 | 1.053 | 0/0 | 0.01609 | 0.000337 |
| 0.003 | release | 456 | 3.010 | 2.280 | 87.0 | 1.35e-15 | 100.000 | 0.29759 | 1.0269 | 0/0 | 0.01609 | 0.000337 |
| 0.00051 | release | 456 | 3.325 | 2.659 | 85.2 | 1.71e-15 | 100.000 | 0.29763 | 1.0266 | 0/0 | 0.01609 | 0.000337 |
| 2e-06 | release | 456 | 3.297 | 2.527 | 85.7 | 9.09e-16 | 100.000 | 0.29763 | 1.0266 | 0/0 | 0.01609 | 0.000337 |
| 2e-08 | release | 456 | 2.630 | 1.977 | 85.3 | 9.25e-16 | 100.000 | 0.29763 | 1.0266 | 0/0 | 0.01609 | 0.000337 |
| 2e-10 | release | 456 | 2.841 | 2.233 | 87.1 | 8.03e-16 | 100.000 | 0.29763 | 1.0266 | 0/0 | 0.01609 | 0.000337 |
| 0.003 | release | 2,856 | 26.325 | 20.255 | 465.8 | 1.83e-15 | 100.000 | 0.073503 | 0.076171 | 0/0 | 0.008401 | 2.09e-11 |
| 2e-08 | release | 2,856 | 24.184 | 18.794 | 465.4 | 1.55e-15 | 100.000 | 0.073504 | 0.076185 | 0/0 | 0.008401 | 5.38e-15 |

Each calculation also requests lossless power balance. Power is the relative violation of the optical theorem on the two incident polarizations. Dipoles measures the spectral norm difference between the integrated radiation matrix and the one reconstructed from current moments, relative to the larger norm. The moment calculation omits higher multipoles and retardation. It tests the radiation calculation only. It cannot certify extinction, correct induced currents or an individual look. Keep the original optical test visible even when cancellation destroys its precision. E is the maximum interior field divided by incident amplitude. Plan gives the time and memory forecast. The last two rows use automatic resolution.

| k₀a | k₀D | k₀h | Loops | Tree | Plan s | Plan MiB | E | Power | Dipoles | Alerts |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.2 | 0.4 | 0.05736 | 153 | 303 | 6.50 | 186.4 | 0.000136 | 2.651e-06 | 0.03571 | 2 |
| 0.03 | 0.06 | 0.008603 | 153 | 303 | 6.50 | 186.4 | 0.000127 | 2.852e-06 | 0.0008326 | 2 |
| 0.003 | 0.006 | 0.0008603 | 153 | 303 | 6.50 | 186.4 | 0.000126 | 6.648e-06 | 8.572e-06 | 2 |
| 0.00051 | 0.00102 | 0.0001463 | 153 | 303 | 6.50 | 186.4 | 0.000126 | 2.827e-05 | 3.238e-07 | 1 |
| 2e-06 | 4e-06 | 5.736e-07 | 153 | 303 | 6.50 | 186.4 | 0.000126 | 0.9777 | 3.879e-10 | 3 |
| 2e-08 | 4e-08 | 5.736e-09 | 153 | 303 | 6.50 | 186.4 | 0.000126 | 1 | 3.845e-12 | 3 |
| 2e-10 | 4e-10 | 5.736e-11 | 153 | 303 | 6.50 | 186.4 | 0.000126 | 1 | 3.858e-14 | 3 |
| 0.003 | 0.006 | 0.0003439 | 953 | 1,903 | 34.04 | 1088.2 | 0.000101 | 2.005e-07 | 1.633e-05 | 0 |
| 2e-08 | 4e-08 | 2.292e-09 | 953 | 1,903 | 34.04 | 1088.2 | 0.000101 | 1 | 5.909e-11 | 2 |

## Reproduce from tools/FULL_WAVE

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for x in .3 .03 .003 .00051; do
  for k in pec efie loaded dielectric; do
    nice -n 19 python -m checks.long_wave "$k" "$x" 300 || exit
  done
done >results/long_wave.jsonl
for n in 1 2; do nice -n 19 python -m checks.loop_trial "$n" || exit; done >results/loop_trial.jsonl
(
  nice -n 19 python -m checks.long_wave pec 0.2 300 --loop-tree --power || exit
  nice -n 19 python -m checks.long_wave pec 0.03 300 --loop-tree --power || exit
  nice -n 19 python -m checks.long_wave pec 0.003 300 --loop-tree --power || exit
  nice -n 19 python -m checks.long_wave pec 0.00051 300 --loop-tree --power || exit
  nice -n 19 python -m checks.long_wave pec 2e-06 300 --loop-tree --power || exit
  nice -n 19 python -m checks.long_wave pec 2e-08 300 --loop-tree --power || exit
  nice -n 19 python -m checks.long_wave pec 2e-10 300 --loop-tree --power || exit
  nice -n 19 python -m checks.long_wave pec 0.003 0 --loop-tree --power || exit
  nice -n 19 python -m checks.long_wave pec 2e-08 0 --loop-tree --power || exit
) >results/loop_public.jsonl
python -m checks.loop_report --release
~~~
