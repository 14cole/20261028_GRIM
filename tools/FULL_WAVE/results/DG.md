# Two nonmatching halves of a circular sheet

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota. GHOST uses one thread. The 3-D process uses 4 native and BLAS workers. Some runs shared the host with brief, low-priority comparator meshing and report generation. Consider a 96 mm radius disk in the xy plane at 1.7 GHz. The electric surface resistance is zero for PEC and the sheet impedance is 85 + 15j ohms for sheet. Use 91 polar angles from the positive z axis, 0° to 90° inclusive. Compare each co-polar return at azimuths 0°, 31° and 90° to GHOST 48. Independently compare GHOST 24 against GHOST 48. The round-body control is independent of the 3-D discretization.

Generate separate graded radial meshes with n and n+1 subdivisions. They cover the same straight seam with different intervals. Only conform splits them at the union of the endpoints and uses ordinary shared fluxes. Slit suppresses current through the seam. Broken adds two outward trace spaces with a real jump penalty. Central also lifts the mean numerical flux into both scalar-potential divergences. The last number after n in a nonmatching label is the dimensionless penalty in the impedance-normalized matrix. See the [trial functions and integrals](../checks/discontinuous.py).

## Common accuracy

Band requires at least 99% of samples through −40 dB from the joint control peak within 1 dB and all of them within 3 dB. All also limits weaker samples to 3 dB, excluding control magnitudes at or below 10⁻¹² times peak. The third threshold requires only the 3 dB limit through the floor. Search every sampled level and penalty. A dash means none passed.

| Law | Closure | Band | All | 3 dB |
|:---|:---|:---|:---|:---|
| pec | conform | pec-conform-10 (3.141 s, 169.8 MiB) | pec-conform-10 (3.141 s, 169.8 MiB) | pec-conform-6 (1.317 s, 92.6 MiB) |
| pec | slit | – | – | – |
| pec | broken | – | – | – |
| pec | central | pec-central-10-1 (2.950 s, 209.7 MiB) | pec-central-10-1 (2.950 s, 209.7 MiB) | pec-central-6-0.3 (1.261 s, 103.1 MiB) |
| sheet | conform | sheet-conform-10 (2.817 s, 169.8 MiB) | sheet-conform-10 (2.817 s, 169.8 MiB) | sheet-conform-6 (1.171 s, 92.6 MiB) |
| sheet | slit | – | – | – |
| sheet | broken | – | – | sheet-broken-16-20 (8.127 s, 713.3 MiB) |
| sheet | central | sheet-central-6-0.05 (1.285 s, 99.1 MiB) | sheet-central-6-0.05 (1.285 s, 99.1 MiB) | sheet-central-6-1 (1.247 s, 103.2 MiB) |

## All runs

Use one process per mesh and closure. Assemble once per group of penalties. Time is mesh plus shared assembly plus the individual solve including condition estimation and far field. GHOST time includes both resolutions. MiB is process peak resident memory through that row and may include earlier penalties. ΔF is maximum complex co-polar difference divided by peak. Zero m gives maximum absolute co-polar leakage at the excluded zeros. The cross channels vanish by symmetry of the physical disk. See [all differences over 1 dB](dg_misses.csv) outside zeros and [per-stage metrics](dg_details.csv).

| Run | Currents | s | MiB | Through | ≤1 dB | >3 | Worst dB | Weak | Weak >3 | Weak dB | ΔF / peak | Zero m | Cross m |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| pec-G24 | – | 2.137 | 102.2 | 170 | 100.00% | 0 | 0.1028 | 11 | 0 | 0.01737 | 0.0005424 | 1.63e-34 | – |
| pec-central-3-0.05 | 137 | 0.491 | 71.9 | 510 | 59.61% | 113 | 23.66 | 33 | 0 | 2.882 | 0.08492 | 0 | 0.00446 |
| pec-central-3-0.3 | 137 | 0.468 | 73.1 | 510 | 72.35% | 76 | 8.593 | 33 | 0 | 1.44 | 0.04594 | 0 | 0.0013 |
| pec-central-3-1 | 137 | 0.536 | 73.2 | 510 | 71.57% | 69 | 7.306 | 33 | 0 | 2.227 | 0.06155 | 0 | 0.00187 |
| pec-central-3-20 | 137 | 0.482 | 73.2 | 510 | 50.98% | 116 | 15.62 | 33 | 0 | 2.717 | 0.1911 | 0 | 0.0121 |
| pec-central-3-1000 | 137 | 0.478 | 73.2 | 510 | 54.51% | 121 | 17.61 | 33 | 11 | 3.106 | 0.233 | 0 | 0.0161 |
| pec-conform-3 | 145 | 0.411 | 70.6 | 510 | 77.45% | 67 | 4.92 | 33 | 0 | 0.4934 | 0.03827 | 0 | 0.000974 |
| pec-broken-3-0.05 | 137 | 0.479 | 72.0 | 510 | 18.82% | 337 | 23.24 | 33 | 22 | 10.61 | 0.746 | 0 | 0.0459 |
| pec-broken-3-0.3 | 137 | 0.438 | 73.3 | 510 | 19.41% | 233 | 17.62 | 33 | 20 | 6.041 | 0.4229 | 0 | 0.0225 |
| pec-broken-3-1 | 137 | 0.440 | 73.3 | 510 | 28.04% | 233 | 13.66 | 33 | 33 | 10.71 | 0.2043 | 0 | 0.00943 |
| pec-broken-3-20 | 137 | 0.435 | 73.3 | 510 | 51.96% | 114 | 15.46 | 33 | 0 | 2.425 | 0.1879 | 0 | 0.0119 |
| pec-broken-3-1000 | 137 | 0.438 | 73.3 | 510 | 54.51% | 120 | 17.6 | 33 | 11 | 3.101 | 0.2329 | 0 | 0.0161 |
| pec-slit-3 | 123 | 0.371 | 70.1 | 510 | 42.55% | 213 | 17.57 | 33 | 22 | 6.905 | 0.3123 | 0 | 0.0233 |
| pec-central-6-0.05 | 486 | 1.306 | 98.9 | 510 | 84.12% | 7 | 3.345 | 33 | 0 | 0.6763 | 0.01729 | 0 | 0.000956 |
| pec-central-6-0.3 | 486 | 1.261 | 103.1 | 510 | 84.71% | 0 | 1.695 | 33 | 0 | 0.1401 | 0.01225 | 0 | 0.000203 |
| pec-central-6-1 | 486 | 1.303 | 103.2 | 510 | 84.31% | 0 | 2.376 | 33 | 0 | 0.3128 | 0.01534 | 0 | 0.000299 |
| pec-central-6-20 | 486 | 1.253 | 103.2 | 510 | 61.76% | 72 | 10.12 | 33 | 0 | 1.411 | 0.08822 | 0 | 0.00371 |
| pec-central-6-1000 | 486 | 1.291 | 103.2 | 510 | 50.78% | 109 | 16.68 | 33 | 22 | 3.157 | 0.1975 | 0 | 0.0123 |
| pec-conform-6 | 506 | 1.317 | 92.6 | 510 | 85.88% | 0 | 1.702 | 33 | 0 | 0.1201 | 0.01162 | 0 | 0.000102 |
| pec-broken-6-0.05 | 486 | 1.237 | 99.1 | 510 | 17.45% | 320 | 23.66 | 33 | 22 | 11.25 | 0.7692 | 0 | 0.0484 |
| pec-broken-6-0.3 | 486 | 1.210 | 103.2 | 510 | 20.39% | 277 | 20.2 | 33 | 22 | 9.643 | 0.5432 | 0 | 0.0315 |
| pec-broken-6-1 | 486 | 1.235 | 103.2 | 510 | 27.45% | 183 | 35.7 | 33 | 0 | 1.937 | 0.2927 | 0 | 0.0157 |
| pec-broken-6-20 | 486 | 1.301 | 103.2 | 510 | 67.06% | 67 | 12.13 | 33 | 0 | 1.336 | 0.08683 | 0 | 0.00386 |
| pec-broken-6-1000 | 486 | 1.236 | 103.2 | 510 | 50.78% | 108 | 16.68 | 33 | 22 | 3.144 | 0.1974 | 0 | 0.0123 |
| pec-slit-6 | 460 | 1.503 | 89.7 | 510 | 42.75% | 205 | 14.48 | 33 | 22 | 6.521 | 0.2651 | 0 | 0.0202 |
| pec-central-10-0.05 | 1272 | 2.993 | 198.8 | 510 | 100.00% | 0 | 0.9969 | 33 | 0 | 0.2215 | 0.00604 | 0 | 0.000354 |
| pec-central-10-0.3 | 1272 | 2.994 | 209.7 | 510 | 100.00% | 0 | 0.7643 | 33 | 0 | 0.04158 | 0.005209 | 0 | 6.87e-05 |
| pec-central-10-1 | 1272 | 2.950 | 209.7 | 510 | 100.00% | 0 | 0.8859 | 33 | 0 | 0.07668 | 0.005998 | 0 | 5.12e-05 |
| pec-central-10-20 | 1272 | 2.934 | 209.7 | 510 | 82.35% | 29 | 3.607 | 33 | 0 | 1.14 | 0.02632 | 0 | 0.00135 |
| pec-central-10-1000 | 1272 | 2.971 | 209.7 | 510 | 54.31% | 98 | 15.61 | 33 | 2 | 3.027 | 0.1717 | 0 | 0.0104 |
| pec-conform-10 | 1308 | 3.141 | 169.8 | 510 | 100.00% | 0 | 0.7733 | 33 | 0 | 0.03767 | 0.005005 | 0 | 4.32e-05 |
| pec-broken-10-0.05 | 1272 | 2.828 | 199.1 | 510 | 20.98% | 324 | 23.9 | 33 | 22 | 11.36 | 0.7872 | 0 | 0.0499 |
| pec-broken-10-0.3 | 1272 | 2.877 | 209.7 | 510 | 26.08% | 290 | 21.59 | 33 | 22 | 10.69 | 0.6253 | 0 | 0.0376 |
| pec-broken-10-1 | 1272 | 2.889 | 209.7 | 510 | 27.84% | 204 | 17 | 33 | 11 | 6.207 | 0.386 | 0 | 0.0214 |
| pec-broken-10-20 | 1272 | 2.847 | 209.7 | 510 | 66.08% | 35 | 12.41 | 33 | 0 | 2.318 | 0.04061 | 0 | 0.00213 |
| pec-broken-10-1000 | 1272 | 2.809 | 209.7 | 510 | 54.31% | 97 | 15.6 | 33 | 1 | 3.004 | 0.1716 | 0 | 0.0104 |
| pec-slit-10 | 1230 | 2.604 | 159.9 | 510 | 43.14% | 200 | 12.97 | 33 | 22 | 6.234 | 0.2397 | 0 | 0.0183 |
| pec-central-16-0.05 | 3145 | 8.013 | 686.8 | 510 | 100.00% | 0 | 0.3671 | 33 | 0 | 0.07911 | 0.002623 | 0 | 0.000137 |
| pec-central-16-0.3 | 3145 | 7.884 | 713.2 | 510 | 100.00% | 0 | 0.3831 | 33 | 0 | 0.01321 | 0.002487 | 0 | 2.54e-05 |
| pec-central-16-1 | 3145 | 7.874 | 713.3 | 510 | 100.00% | 0 | 0.4199 | 33 | 0 | 0.02459 | 0.002721 | 0 | 1.78e-05 |
| pec-central-16-20 | 3145 | 7.849 | 713.3 | 510 | 95.10% | 0 | 1.485 | 33 | 0 | 0.388 | 0.008122 | 0 | 0.000368 |
| pec-central-16-1000 | 3145 | 7.920 | 713.3 | 510 | 57.65% | 79 | 13.55 | 33 | 0 | 2.329 | 0.1345 | 0 | 0.00764 |
| pec-conform-16 | 3205 | 8.233 | 552.0 | 510 | 100.00% | 0 | 0.3829 | 33 | 0 | 0.01152 | 0.002418 | 0 | 1.6e-05 |
| pec-broken-16-0.05 | 3145 | 7.794 | 686.3 | 510 | 20.78% | 326 | 24.07 | 33 | 22 | 11.4 | 0.7997 | 0 | 0.0509 |
| pec-broken-16-0.3 | 3145 | 7.853 | 712.9 | 510 | 26.27% | 313 | 22.51 | 33 | 22 | 11.1 | 0.6853 | 0 | 0.0421 |
| pec-broken-16-1 | 3145 | 7.922 | 713.0 | 510 | 24.90% | 273 | 19.14 | 33 | 22 | 8.856 | 0.4837 | 0 | 0.0277 |
| pec-broken-16-20 | 3145 | 8.026 | 713.0 | 510 | 55.29% | 51 | 27.7 | 33 | 11 | 3.853 | 0.05869 | 0 | 0.00304 |
| pec-broken-16-1000 | 3145 | 7.835 | 713.0 | 510 | 58.24% | 79 | 13.54 | 33 | 0 | 2.301 | 0.1343 | 0 | 0.00765 |
| pec-slit-16 | 3079 | 7.441 | 517.6 | 510 | 43.92% | 195 | 11.44 | 33 | 22 | 5.996 | 0.2197 | 0 | 0.0167 |
| sheet-G24 | – | 1.844 | 102.4 | 169 | 100.00% | 0 | 0.04859 | 12 | 0 | 0.004389 | 0.0003402 | 8.32e-35 | – |
| sheet-central-3-0.05 | 137 | 0.423 | 71.7 | 507 | 65.48% | 35 | 4.094 | 36 | 12 | 3.317 | 0.04155 | 0 | 0.000722 |
| sheet-central-3-0.3 | 137 | 0.405 | 73.1 | 507 | 68.84% | 58 | 4.82 | 36 | 0 | 1.461 | 0.02946 | 0 | 0.000556 |
| sheet-central-3-1 | 137 | 0.402 | 73.2 | 507 | 75.15% | 72 | 9.313 | 36 | 0 | 0.6765 | 0.04524 | 0 | 0.000765 |
| sheet-central-3-20 | 137 | 0.399 | 73.2 | 507 | 65.88% | 83 | 24.6 | 36 | 0 | 1.6 | 0.0984 | 0 | 0.00175 |
| sheet-central-3-1000 | 137 | 0.400 | 73.2 | 507 | 62.33% | 83 | 15.8 | 36 | 0 | 1.994 | 0.1064 | 0 | 0.00195 |
| sheet-conform-3 | 145 | 0.376 | 70.8 | 507 | 77.91% | 22 | 3.69 | 36 | 0 | 0.7217 | 0.02553 | 0 | 0.000582 |
| sheet-broken-3-0.05 | 137 | 0.430 | 71.9 | 507 | 27.61% | 292 | 15.08 | 36 | 36 | 10.09 | 0.3943 | 0 | 0.00966 |
| sheet-broken-3-0.3 | 137 | 0.396 | 73.1 | 507 | 29.59% | 247 | 36.58 | 36 | 31 | 13.17 | 0.2646 | 0 | 0.00697 |
| sheet-broken-3-1 | 137 | 0.399 | 73.2 | 507 | 36.88% | 171 | 10.86 | 36 | 36 | 10.72 | 0.1163 | 0 | 0.00333 |
| sheet-broken-3-20 | 137 | 0.440 | 73.2 | 507 | 65.29% | 81 | 26.9 | 36 | 0 | 1.352 | 0.09793 | 0 | 0.0016 |
| sheet-broken-3-1000 | 137 | 0.395 | 73.2 | 507 | 62.33% | 83 | 15.83 | 36 | 0 | 1.989 | 0.1064 | 0 | 0.00195 |
| sheet-slit-3 | 123 | 0.322 | 70.4 | 507 | 57.20% | 114 | 27.31 | 36 | 12 | 6.732 | 0.1853 | 0 | 0.0093 |
| sheet-central-6-0.05 | 486 | 1.285 | 99.1 | 507 | 99.01% | 0 | 1.056 | 36 | 0 | 0.4255 | 0.009238 | 0 | 0.000304 |
| sheet-central-6-0.3 | 486 | 1.261 | 103.1 | 507 | 97.44% | 0 | 1.213 | 36 | 0 | 0.2166 | 0.007924 | 0 | 7.97e-05 |
| sheet-central-6-1 | 486 | 1.247 | 103.2 | 507 | 93.49% | 0 | 1.699 | 36 | 0 | 0.1079 | 0.01096 | 0 | 9.12e-05 |
| sheet-central-6-20 | 486 | 1.232 | 103.2 | 507 | 76.53% | 43 | 20.23 | 36 | 0 | 1.276 | 0.05246 | 0 | 0.000748 |
| sheet-central-6-1000 | 486 | 1.311 | 103.2 | 507 | 69.63% | 72 | 13.58 | 36 | 0 | 2.465 | 0.07784 | 0 | 0.00118 |
| sheet-conform-6 | 506 | 1.171 | 92.6 | 507 | 98.82% | 0 | 1.082 | 36 | 0 | 0.166 | 0.007147 | 0 | 6.72e-05 |
| sheet-broken-6-0.05 | 486 | 1.133 | 98.9 | 507 | 31.95% | 277 | 13.17 | 36 | 24 | 10.99 | 0.4061 | 0 | 0.00914 |
| sheet-broken-6-0.3 | 486 | 1.131 | 103.0 | 507 | 24.46% | 259 | 34.55 | 36 | 36 | 10.85 | 0.3558 | 0 | 0.00816 |
| sheet-broken-6-1 | 486 | 1.075 | 103.1 | 507 | 35.50% | 201 | 11.98 | 36 | 31 | 11.14 | 0.1768 | 0 | 0.00511 |
| sheet-broken-6-20 | 486 | 1.145 | 103.1 | 507 | 78.30% | 47 | 19.54 | 36 | 0 | 0.7169 | 0.05202 | 0 | 0.00102 |
| sheet-broken-6-1000 | 486 | 1.074 | 103.1 | 507 | 69.43% | 72 | 13.52 | 36 | 0 | 2.454 | 0.07782 | 0 | 0.00119 |
| sheet-slit-6 | 460 | 1.021 | 89.5 | 507 | 49.51% | 86 | 21.64 | 36 | 12 | 6.121 | 0.1571 | 0 | 0.00791 |
| sheet-central-10-0.05 | 1272 | 2.876 | 199.1 | 507 | 100.00% | 0 | 0.4307 | 36 | 0 | 0.1209 | 0.003319 | 0 | 0.000118 |
| sheet-central-10-0.3 | 1272 | 2.898 | 209.7 | 507 | 100.00% | 0 | 0.4626 | 36 | 0 | 0.06954 | 0.003057 | 0 | 2.94e-05 |
| sheet-central-10-1 | 1272 | 2.861 | 209.8 | 507 | 100.00% | 0 | 0.5588 | 36 | 0 | 0.04179 | 0.003626 | 0 | 2.37e-05 |
| sheet-central-10-20 | 1272 | 2.886 | 209.8 | 507 | 87.38% | 11 | 3.752 | 36 | 0 | 0.4138 | 0.02063 | 0 | 0.000287 |
| sheet-central-10-1000 | 1272 | 2.866 | 209.8 | 507 | 71.60% | 64 | 11.39 | 36 | 0 | 2.284 | 0.06302 | 0 | 0.000975 |
| sheet-conform-10 | 1308 | 2.817 | 169.8 | 507 | 100.00% | 0 | 0.4364 | 36 | 0 | 0.0559 | 0.003068 | 0 | 2.76e-05 |
| sheet-broken-10-0.05 | 1272 | 2.633 | 198.9 | 507 | 31.16% | 274 | 13.37 | 36 | 24 | 11.17 | 0.4073 | 0 | 0.00903 |
| sheet-broken-10-0.3 | 1272 | 2.700 | 209.7 | 507 | 27.61% | 275 | 21.08 | 36 | 36 | 10.03 | 0.3901 | 0 | 0.00863 |
| sheet-broken-10-1 | 1272 | 2.772 | 209.7 | 507 | 34.12% | 214 | 21.53 | 36 | 33 | 13.65 | 0.2545 | 0 | 0.00654 |
| sheet-broken-10-20 | 1272 | 2.703 | 209.7 | 507 | 81.07% | 10 | 3.721 | 36 | 0 | 1.127 | 0.02097 | 0 | 0.000765 |
| sheet-broken-10-1000 | 1272 | 2.652 | 209.7 | 507 | 71.60% | 64 | 11.41 | 36 | 0 | 2.266 | 0.06301 | 0 | 0.000984 |
| sheet-slit-10 | 1230 | 2.583 | 160.0 | 507 | 52.86% | 77 | 29.86 | 36 | 12 | 5.71 | 0.1427 | 0 | 0.00716 |
| sheet-central-16-0.05 | 3145 | 7.891 | 686.8 | 507 | 100.00% | 0 | 0.2049 | 36 | 0 | 0.04519 | 0.001454 | 0 | 4.62e-05 |
| sheet-central-16-0.3 | 3145 | 7.907 | 713.1 | 507 | 100.00% | 0 | 0.2126 | 36 | 0 | 0.02906 | 0.001419 | 0 | 1.09e-05 |
| sheet-central-16-1 | 3145 | 7.987 | 713.1 | 507 | 100.00% | 0 | 0.2348 | 36 | 0 | 0.0211 | 0.001517 | 0 | 5.19e-06 |
| sheet-central-16-20 | 3145 | 7.993 | 713.1 | 507 | 100.00% | 0 | 0.9591 | 36 | 0 | 0.09279 | 0.006323 | 0 | 7.9e-05 |
| sheet-central-16-1000 | 3145 | 8.154 | 713.2 | 507 | 71.99% | 45 | 24.43 | 36 | 0 | 1.94 | 0.05076 | 0 | 0.000797 |
| sheet-conform-16 | 3205 | 8.039 | 551.6 | 507 | 100.00% | 0 | 0.206 | 36 | 0 | 0.02444 | 0.001424 | 0 | 5.66e-06 |
| sheet-broken-16-0.05 | 3145 | 7.755 | 686.6 | 507 | 30.97% | 272 | 13.49 | 36 | 24 | 11.24 | 0.4074 | 0 | 0.00899 |
| sheet-broken-16-0.3 | 3145 | 7.719 | 713.3 | 507 | 28.60% | 277 | 16.3 | 36 | 27 | 10.69 | 0.4032 | 0 | 0.00882 |
| sheet-broken-16-1 | 3145 | 7.748 | 713.3 | 507 | 27.81% | 248 | 20.18 | 36 | 36 | 11.88 | 0.325 | 0 | 0.00762 |
| sheet-broken-16-20 | 3145 | 8.127 | 713.3 | 507 | 78.70% | 0 | 1.835 | 36 | 0 | 1.9 | 0.02982 | 0 | 0.000948 |
| sheet-broken-16-1000 | 3145 | 8.362 | 713.3 | 507 | 72.19% | 44 | 24.41 | 36 | 0 | 1.911 | 0.05074 | 0 | 0.000811 |
| sheet-slit-16 | 3079 | 9.282 | 518.3 | 507 | 54.44% | 70 | 18.77 | 36 | 12 | 5.356 | 0.1309 | 0 | 0.00655 |

## Seam diagnostics

Use the L² norm of the outward jump over the combined norm of the two traces, summing squared norms over all excitations. Charge is the norm of global integrated divergence divided by the norm of the individual element integrals before lifting. For central use the lifted divergence in the numerator. Report an estimate of the matrix 1-norm condition number, the maximum relative residual for active columns and absolute cross-channel reciprocity error. A physically insulating slit and an exact common refinement have no broken degrees of freedom.

| Run | Seam unknowns | Jump | Charge | Condition | Residual | Reciprocity m |
|:---|---:|---:|---:|---:|---:|---:|
| pec-central-3-0.05 | 14 | 0.8002 | 4.219e-16 | 134.9 | 3.739e-15 | 1.02e-16 |
| pec-central-3-0.3 | 14 | 0.2799 | 5.015e-16 | 109.1 | 4.039e-15 | 1.02e-16 |
| pec-central-3-1 | 14 | 0.1859 | 4.82e-16 | 122.1 | 3.343e-15 | 9.35e-17 |
| pec-central-3-20 | 14 | 0.03971 | 3.971e-16 | 3741 | 1.305e-14 | 1.24e-16 |
| pec-central-3-1000 | 14 | 0.000858 | 3.552e-16 | 1.946e+05 | 6.018e-13 | 1.12e-16 |
| pec-broken-3-0.05 | 14 | 1.053 | 1.156 | 151.6 | 5.053e-15 | 2.4e-16 |
| pec-broken-3-0.3 | 14 | 0.8074 | 1.196 | 144.7 | 3.896e-15 | 1.44e-16 |
| pec-broken-3-1 | 14 | 0.4426 | 0.4888 | 188.2 | 5.032e-15 | 1.95e-16 |
| pec-broken-3-20 | 14 | 0.0474 | 0.01688 | 3840 | 4.455e-14 | 1.64e-15 |
| pec-broken-3-1000 | 14 | 0.0009964 | 0.0003048 | 1.948e+05 | 2.546e-12 | 7.45e-14 |
| pec-central-6-0.05 | 26 | 0.584 | 1.507e-15 | 418.4 | 3.295e-15 | 6.87e-17 |
| pec-central-6-0.3 | 26 | 0.1711 | 1.63e-15 | 412 | 3.355e-15 | 5.89e-17 |
| pec-central-6-1 | 26 | 0.1198 | 1.711e-15 | 409 | 3.399e-15 | 8.29e-17 |
| pec-central-6-20 | 26 | 0.06632 | 1.424e-15 | 3135 | 1.216e-14 | 6.82e-17 |
| pec-central-6-1000 | 26 | 0.002163 | 1.173e-15 | 1.694e+05 | 8.435e-13 | 1.07e-16 |
| pec-broken-6-0.05 | 26 | 1.091 | 2.348 | 891.8 | 9.478e-15 | 1.69e-16 |
| pec-broken-6-0.3 | 26 | 0.9438 | 2.763 | 656 | 1.069e-14 | 1.39e-16 |
| pec-broken-6-1 | 26 | 0.6346 | 1.692 | 710.6 | 1.09e-14 | 1.66e-16 |
| pec-broken-6-20 | 26 | 0.08333 | 0.07304 | 3476 | 5.325e-14 | 7.43e-16 |
| pec-broken-6-1000 | 26 | 0.002365 | 0.001119 | 1.697e+05 | 3.07e-12 | 4.55e-14 |
| pec-central-10-0.05 | 42 | 0.4048 | 4.075e-15 | 1401 | 4.716e-15 | 7.03e-17 |
| pec-central-10-0.3 | 42 | 0.1193 | 4.027e-15 | 1384 | 4.876e-15 | 9.36e-17 |
| pec-central-10-1 | 42 | 0.08664 | 4.742e-15 | 1354 | 4.932e-15 | 6.35e-17 |
| pec-central-10-20 | 42 | 0.05749 | 4.237e-15 | 6013 | 1.186e-14 | 6.51e-17 |
| pec-central-10-1000 | 42 | 0.004797 | 3.366e-15 | 2.827e+05 | 5.685e-13 | 1.62e-16 |
| pec-broken-10-0.05 | 42 | 1.111 | 3.772 | 2716 | 2.207e-14 | 2.98e-16 |
| pec-broken-10-0.3 | 42 | 0.999 | 4.461 | 2304 | 1.778e-14 | 2.72e-16 |
| pec-broken-10-1 | 42 | 0.7851 | 3.778 | 2338 | 1.854e-14 | 2.46e-16 |
| pec-broken-10-20 | 42 | 0.09976 | 0.2101 | 7277 | 5.883e-14 | 6.15e-16 |
| pec-broken-10-1000 | 42 | 0.005053 | 0.002813 | 2.839e+05 | 3.252e-12 | 2.62e-14 |
| pec-central-16-0.05 | 66 | 0.2763 | 9.2e-15 | 3924 | 7.505e-15 | 1e-16 |
| pec-central-16-0.3 | 66 | 0.08539 | 9.944e-15 | 3925 | 7.518e-15 | 1.12e-16 |
| pec-central-16-1 | 66 | 0.06409 | 1.004e-14 | 3925 | 7.591e-15 | 1.64e-16 |
| pec-central-16-20 | 66 | 0.04239 | 1.027e-14 | 1.075e+04 | 1.168e-14 | 1.32e-16 |
| pec-central-16-1000 | 66 | 0.009877 | 7.409e-15 | 4.71e+05 | 5.369e-13 | 2.99e-16 |
| pec-broken-16-0.05 | 66 | 1.127 | 5.864 | 8011 | 3.951e-14 | 3.29e-16 |
| pec-broken-16-0.3 | 66 | 1.032 | 6.725 | 6538 | 4.227e-14 | 3.2e-16 |
| pec-broken-16-1 | 66 | 0.8894 | 6.955 | 6532 | 4.054e-14 | 3.28e-16 |
| pec-broken-16-20 | 66 | 0.1299 | 0.5297 | 1.475e+04 | 6.575e-14 | 3.94e-16 |
| pec-broken-16-1000 | 66 | 0.0102 | 0.006864 | 4.749e+05 | 2.707e-12 | 2.08e-14 |
| sheet-central-3-0.05 | 14 | 0.55 | 4.966e-16 | 93.03 | 9.864e-16 | 1.67e-17 |
| sheet-central-3-0.3 | 14 | 0.2466 | 4.805e-16 | 67.42 | 1.003e-15 | 1.99e-17 |
| sheet-central-3-1 | 14 | 0.1584 | 5.286e-16 | 74.64 | 1.046e-15 | 1.81e-17 |
| sheet-central-3-20 | 14 | 0.02529 | 4.621e-16 | 1000 | 1.19e-14 | 1.98e-17 |
| sheet-central-3-1000 | 14 | 0.0005673 | 4.465e-16 | 4.981e+04 | 5.451e-13 | 1.95e-17 |
| sheet-broken-3-0.05 | 14 | 0.9792 | 1.502 | 115.8 | 1.625e-15 | 3.05e-17 |
| sheet-broken-3-0.3 | 14 | 0.7735 | 1.052 | 92.61 | 1.542e-15 | 2.79e-17 |
| sheet-broken-3-1 | 14 | 0.4198 | 0.3941 | 115.6 | 1.779e-15 | 2.69e-17 |
| sheet-broken-3-20 | 14 | 0.03723 | 0.01822 | 1040 | 1.218e-14 | 2.29e-17 |
| sheet-broken-3-1000 | 14 | 0.0007977 | 0.0003557 | 4.985e+04 | 4.86e-13 | 2.39e-17 |
| sheet-central-6-0.05 | 26 | 0.3883 | 1.657e-15 | 222 | 1.586e-15 | 2.49e-17 |
| sheet-central-6-0.3 | 26 | 0.1497 | 1.675e-15 | 190.4 | 1.53e-15 | 1.78e-17 |
| sheet-central-6-1 | 26 | 0.106 | 1.643e-15 | 151.8 | 1.607e-15 | 1.86e-17 |
| sheet-central-6-20 | 26 | 0.0466 | 1.606e-15 | 1243 | 7.875e-15 | 1.64e-17 |
| sheet-central-6-1000 | 26 | 0.001533 | 1.565e-15 | 6.094e+04 | 3.696e-13 | 2.18e-17 |
| sheet-broken-6-0.05 | 26 | 1.013 | 2.965 | 297.6 | 2.175e-15 | 3.81e-17 |
| sheet-broken-6-0.3 | 26 | 0.9058 | 2.668 | 312.7 | 2.043e-15 | 3.35e-17 |
| sheet-broken-6-1 | 26 | 0.6065 | 1.373 | 294.8 | 1.912e-15 | 2.26e-17 |
| sheet-broken-6-20 | 26 | 0.06895 | 0.06912 | 1375 | 9.702e-15 | 2.41e-17 |
| sheet-broken-6-1000 | 26 | 0.001879 | 0.001273 | 6.107e+04 | 3.641e-13 | 2.28e-17 |
| sheet-central-10-0.05 | 42 | 0.2767 | 3.905e-15 | 451.5 | 2.17e-15 | 2.71e-17 |
| sheet-central-10-0.3 | 42 | 0.09882 | 4.374e-15 | 393.4 | 2.182e-15 | 2.11e-17 |
| sheet-central-10-1 | 42 | 0.07046 | 4.526e-15 | 366.1 | 2.241e-15 | 2.09e-17 |
| sheet-central-10-20 | 42 | 0.04884 | 4.106e-15 | 1449 | 6.717e-15 | 2.26e-17 |
| sheet-central-10-1000 | 42 | 0.003398 | 3.883e-15 | 6.623e+04 | 3.254e-13 | 3.54e-17 |
| sheet-broken-10-0.05 | 42 | 1.031 | 4.8 | 771.4 | 2.888e-15 | 4.86e-17 |
| sheet-broken-10-0.3 | 42 | 0.9648 | 4.669 | 665.9 | 2.723e-15 | 4.08e-17 |
| sheet-broken-10-1 | 42 | 0.7563 | 3.162 | 631.7 | 2.365e-15 | 4.95e-17 |
| sheet-broken-10-20 | 42 | 0.0921 | 0.1878 | 1749 | 7e-15 | 2.47e-17 |
| sheet-broken-10-1000 | 42 | 0.003839 | 0.003224 | 6.652e+04 | 3.91e-13 | 2.64e-17 |
| sheet-central-16-0.05 | 66 | 0.1995 | 1.075e-14 | 880 | 3.76e-15 | 3.42e-17 |
| sheet-central-16-0.3 | 66 | 0.0666 | 1.031e-14 | 780 | 3.721e-15 | 3.18e-17 |
| sheet-central-16-1 | 66 | 0.04632 | 1.137e-14 | 741.2 | 3.806e-15 | 4.04e-17 |
| sheet-central-16-20 | 66 | 0.03809 | 1.12e-14 | 1809 | 7.898e-15 | 3.22e-17 |
| sheet-central-16-1000 | 66 | 0.006914 | 9.206e-15 | 7.783e+04 | 3.736e-13 | 6.18e-17 |
| sheet-broken-16-0.05 | 66 | 1.042 | 7.521 | 1628 | 4.258e-15 | 4.5e-17 |
| sheet-broken-16-0.3 | 66 | 0.9989 | 7.512 | 1532 | 4.004e-15 | 6.98e-17 |
| sheet-broken-16-1 | 66 | 0.8682 | 6.224 | 1332 | 3.766e-15 | 6.62e-17 |
| sheet-broken-16-20 | 66 | 0.1231 | 0.4693 | 2471 | 7.423e-15 | 5.22e-17 |
| sheet-broken-16-1000 | 66 | 0.007463 | 0.007776 | 7.848e+04 | 3.387e-13 | 3.87e-17 |

## Repeat in tools/FULL_WAVE

Run in the GRIM checkout. Omit `--collect` to use retained error records.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
(
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m checks.dg_cases pec ghost --threads 1 || exit
  python -m checks.dg_cases pec central --n 3 --penalties 0.05 0.3 1.0 20.0 1000.0 || exit
  python -m checks.dg_cases pec conform --n 3 --penalties 0.0 || exit
  python -m checks.dg_cases pec broken --n 3 --penalties 0.05 0.3 1.0 20.0 1000.0 || exit
  python -m checks.dg_cases pec slit --n 3 --penalties 0.0 || exit
  python -m checks.dg_cases pec central --n 6 --penalties 0.05 0.3 1.0 20.0 1000.0 || exit
  python -m checks.dg_cases pec conform --n 6 --penalties 0.0 || exit
  python -m checks.dg_cases pec broken --n 6 --penalties 0.05 0.3 1.0 20.0 1000.0 || exit
  python -m checks.dg_cases pec slit --n 6 --penalties 0.0 || exit
  python -m checks.dg_cases pec central --n 10 --penalties 0.05 0.3 1.0 20.0 1000.0 || exit
  python -m checks.dg_cases pec conform --n 10 --penalties 0.0 || exit
  python -m checks.dg_cases pec broken --n 10 --penalties 0.05 0.3 1.0 20.0 1000.0 || exit
  python -m checks.dg_cases pec slit --n 10 --penalties 0.0 || exit
  python -m checks.dg_cases pec central --n 16 --penalties 0.05 0.3 1.0 20.0 1000.0 || exit
  python -m checks.dg_cases pec conform --n 16 --penalties 0.0 || exit
  python -m checks.dg_cases pec broken --n 16 --penalties 0.05 0.3 1.0 20.0 1000.0 || exit
  python -m checks.dg_cases pec slit --n 16 --penalties 0.0 || exit
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m checks.dg_cases sheet ghost --threads 1 || exit
  python -m checks.dg_cases sheet central --n 3 --penalties 0.05 0.3 1.0 20.0 1000.0 || exit
  python -m checks.dg_cases sheet conform --n 3 --penalties 0.0 || exit
  python -m checks.dg_cases sheet broken --n 3 --penalties 0.05 0.3 1.0 20.0 1000.0 || exit
  python -m checks.dg_cases sheet slit --n 3 --penalties 0.0 || exit
  python -m checks.dg_cases sheet central --n 6 --penalties 0.05 0.3 1.0 20.0 1000.0 || exit
  python -m checks.dg_cases sheet conform --n 6 --penalties 0.0 || exit
  python -m checks.dg_cases sheet broken --n 6 --penalties 0.05 0.3 1.0 20.0 1000.0 || exit
  python -m checks.dg_cases sheet slit --n 6 --penalties 0.0 || exit
  python -m checks.dg_cases sheet central --n 10 --penalties 0.05 0.3 1.0 20.0 1000.0 || exit
  python -m checks.dg_cases sheet conform --n 10 --penalties 0.0 || exit
  python -m checks.dg_cases sheet broken --n 10 --penalties 0.05 0.3 1.0 20.0 1000.0 || exit
  python -m checks.dg_cases sheet slit --n 10 --penalties 0.0 || exit
  python -m checks.dg_cases sheet central --n 16 --penalties 0.05 0.3 1.0 20.0 1000.0 || exit
  python -m checks.dg_cases sheet conform --n 16 --penalties 0.0 || exit
  python -m checks.dg_cases sheet broken --n 16 --penalties 0.05 0.3 1.0 20.0 1000.0 || exit
  python -m checks.dg_cases sheet slit --n 16 --penalties 0.0 || exit
) >results/dg_disk.jsonl
python -m checks.dg_report --collect
~~~
