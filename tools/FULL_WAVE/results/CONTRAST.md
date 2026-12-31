# Nearly transparent bodies

Linux x64 on AMD EPYC 9V74 80-Core Processor under a four-core quota. Each row starts a fresh process. One-thread runs had lower priority alongside the Austin plate calculations. Compare CPU and wall time separately. Times exclude reference generation, scoring and archiving. Peak RSS includes those steps. All four complex channels use meters, with VV and HH first. Each run ID identifies its command below.

## Reference and grid

Ball uses an icosahedral refinement. Rings uses a surface of revolution represented by polygons. Both are centered at (0.037, −0.083, 0.024) m with a nominal radius of 0.1 m. Include the shape error relative to the smooth sphere. Evaluate the analytic [electric and magnetic multipoles](../checks/tensor_reference.py) up to order 26 at the specified size and material. For box use a rotated solid measuring 0.21 by 0.145 by 0.1 m at the same center. Joined and pair use two 0.1 m cubes with centers 0.1 m and 0.156 m apart respectively, before the same rotation. Only the left cube uses the named law. The right cube has e = −0.43 − 0.15j and m = 0.28 − 0.03j. Their control is the exact derivative of the field at zero contrast multiplied by the contrast, using the [Fourier transform of a cuboid](../checks/contrast.py). **The box comparison includes physical terms of second order and higher. It is only a limiting check.** Use the radius of the sphere as the length in ka for both.

Set εr = 1 + s e and μr = 1 + s m. Negative refers to the real increment in εr. The total real permittivity remains positive.

| Law | e | m |
|:---|:---|:---|
| dielectric | 1.0 | 0.0 |
| lossy | (1-0.17j) | (0.18-0.08j) |
| magnetic | (0.12-0.02j) | (0.99-0.05j) |
| matched | (1-0.01j) | (0.946-0.01j) |
| negative | (-0.75-0.22j) | (0.13-0.01j) |

M uses four monostatic directions at 11° elevation. B uses a transmitter at azimuth 23° and elevation 17° with the [168 receive directions](../checks/tensor_cases.py). Divide at 40 dB below each control peak. Report leakage in meters for mathematical zeros and reference amplitudes smaller than 1e−12 of peak. Complex error divided by peak includes those samples. The [exception list](contrast_misses.csv) gives signed magnitude changes over 1 dB, even below the floor.

## Timing and inputs

The flux experiment shares matrix setup and factors among five tests. Give wall and CPU time for the complete group. Its residual is the largest relative residual of the direct difference equation over its excitation columns. Individual field runs include the public mesh preparation, factors and observers. Record currents or volume unknowns and the requested minimum or default.

| ID | Shape | Cut | ka | Law | s | Method | Minimum | Unknowns | Threads | Wall s | CPU s | MiB |
|---:|:---|:---|---:|:---|---:|:---|---:|---:|---:|---:|---:|---:|
| 1 | box | M | 1.4 | lossy | 1e-05 | pilot | 40 | 294 | 1 | 0.770 | 0.772 | 77.5 |
| 2 | ball | B | 1.4 | lossy | 0.0001 | pilot | 96 | 192 | 1 | 0.644 | 0.646 | 75.4 |
| 3 | ball | M | 0.75 | dielectric | 1e-05 | pilot | 96 | 192 | 1 | 0.630 | 0.624 | 73.5 |
| 4 | ball | B | 1.7 | magnetic | 0.03 | pilot | 96 | 222 | 1 | 1.051 | 0.885 | 77.3 |
| 5 | ball | M | 2.17 | matched | 0.01 | pilot | 96 | 342 | 1 | 1.248 | 0.953 | 81.6 |
| 6 | ball | M | 1.4 | lossy | 1e-08 | pilot | 96 | 192 | 1 | 0.504 | 0.476 | 72.8 |
| 7 | box | B | 1.4 | lossy | 0.0001 | pilot | 96 | 408 | 1 | 1.454 | 1.110 | 90.0 |
| 8 | box | M | 0.75 | dielectric | 1e-05 | pilot | 96 | 408 | 1 | 1.590 | 1.264 | 85.1 |
| 9 | box | B | 1.7 | magnetic | 0.03 | pilot | 96 | 408 | 1 | 1.296 | 1.124 | 89.9 |
| 10 | box | M | 2.17 | matched | 0.01 | pilot | 96 | 636 | 1 | 2.613 | 2.071 | 107.6 |
| 11 | box | M | 1.4 | lossy | 1e-08 | pilot | 96 | 408 | 1 | 1.316 | 1.193 | 85.4 |
| 12 | ball | B | 1.4 | lossy | 0.0001 | raw | 420 | 1,200 | 1 | 1.785 | 1.422 | 82.3 |
| 13 | ball | B | 1.4 | lossy | 0.0001 | subtract | 420 | 1,200 | 1 | 2.864 | 2.419 | 82.3 |
| 14 | ball | B | 1.4 | lossy | 0.0001 | volume12 | 420 | 7,056 | 1 | 0.471 | 0.416 | 78.7 |
| 15 | ball | B | 1.4 | lossy | 0.0001 | volume20 | 420 | 29,424 | 1 | 0.819 | 0.726 | 113.8 |
| 16 | box | B | 1.4 | lossy | 1e-06 | raw | 420 | 1,680 | 1 | 1.518 | 1.210 | 87.6 |
| 17 | box | B | 1.4 | lossy | 1e-06 | subtract | 420 | 1,680 | 1 | 2.559 | 2.204 | 90.4 |
| 18 | box | B | 1.4 | lossy | 1e-06 | volume12 | 420 | 2,880 | 1 | 0.126 | 0.107 | 74.0 |
| 19 | box | B | 1.4 | lossy | 1e-06 | volume20 | 420 | 10,680 | 1 | 0.442 | 0.337 | 96.6 |
| 20 | ball | B | 1.7 | magnetic | 0.03 | raw | 420 | 1,200 | 1 | 0.953 | 0.739 | 82.3 |
| 21 | ball | B | 1.7 | magnetic | 0.03 | subtract | 420 | 1,200 | 1 | 2.189 | 1.711 | 82.5 |
| 22 | ball | B | 1.7 | magnetic | 0.03 | volume12 | 420 | 7,056 | 1 | 0.435 | 0.338 | 79.1 |
| 23 | ball | B | 1.7 | magnetic | 0.03 | volume20 | 420 | 29,424 | 1 | 1.004 | 0.803 | 113.9 |
| 24 | ball | M | 2.17 | matched | 0.01 | raw | 420 | 1,200 | 1 | 1.218 | 0.985 | 79.0 |
| 25 | ball | M | 2.17 | matched | 0.01 | subtract | 420 | 1,200 | 1 | 3.022 | 2.392 | 82.1 |
| 26 | ball | M | 2.17 | matched | 0.01 | volume12 | 420 | 7,056 | 1 | 0.670 | 0.582 | 78.7 |
| 27 | ball | M | 2.17 | matched | 0.01 | volume20 | 420 | 29,424 | 1 | 1.715 | 1.409 | 113.9 |
| 28 | ball | M | 1.4 | lossy | 1e-08 | raw | 420 | 1,200 | 1 | 1.154 | 0.924 | 78.9 |
| 29 | ball | M | 1.4 | lossy | 1e-08 | subtract | 420 | 1,200 | 1 | 2.318 | 1.816 | 81.8 |
| 30 | ball | M | 1.4 | lossy | 1e-08 | volume12 | 420 | 7,056 | 1 | 0.636 | 0.517 | 78.6 |
| 31 | ball | M | 1.4 | lossy | 1e-08 | volume20 | 420 | 29,424 | 1 | 1.173 | 0.928 | 112.9 |
| 32 | box | M | 0.75 | dielectric | 1e-05 | raw | 420 | 1,680 | 1 | 1.712 | 1.337 | 84.8 |
| 33 | box | M | 0.75 | dielectric | 1e-05 | subtract | 420 | 1,680 | 1 | 1.918 | 1.933 | 90.2 |
| 34 | box | M | 0.75 | dielectric | 1e-05 | volume12 | 420 | 1,440 | 1 | 0.085 | 0.085 | 73.7 |
| 35 | box | M | 0.75 | dielectric | 1e-05 | volume20 | 420 | 5,340 | 1 | 0.357 | 0.357 | 93.9 |
| 36 | ball | B | 1.4 | negative | 0.05 | raw | 420 | 1,200 | 1 | 1.131 | 1.064 | 82.0 |
| 37 | ball | B | 1.4 | negative | 0.05 | subtract | 420 | 1,200 | 1 | 2.158 | 1.898 | 82.9 |
| 38 | ball | B | 1.4 | negative | 0.05 | volume12 | 420 | 7,056 | 1 | 0.451 | 0.399 | 78.6 |
| 39 | ball | B | 1.4 | negative | 0.05 | volume20 | 420 | 29,424 | 1 | 1.585 | 1.262 | 113.9 |
| 40 | ball | M | 2.17 | matched | 0.01 | raw | default | 5,712 | 1 | 4.914 | 4.142 | 218.3 |
| 41 | ball | M | 2.17 | matched | 0.01 | subtract | default | 5,712 | 1 | 9.381 | 8.018 | 225.0 |
| 42 | ball | M | 2.17 | matched | 0.01 | volume32 | default | 114,528 | 1 | 7.093 | 6.004 | 196.0 |
| 43 | rings | M | 2.17 | matched | 0.01 | raw | default | 27,216 | 1 | 10.959 | 9.153 | 468.0 |
| 44 | rings | M | 2.17 | matched | 0.01 | subtract | default | 27,216 | 1 | 24.693 | 20.820 | 470.3 |
| 45 | rings | M | 2.17 | matched | 0.01 | volume32 | default | 115,488 | 1 | 10.526 | 9.007 | 203.0 |
| 46 | ball | M | 1.4 | lossy | 1e-08 | raw | default | 5,712 | 1 | 5.644 | 4.753 | 218.4 |
| 47 | ball | M | 1.4 | lossy | 1e-08 | subtract | default | 5,712 | 1 | 11.702 | 9.522 | 225.4 |
| 48 | ball | M | 1.4 | lossy | 1e-08 | volume32 | default | 114,528 | 1 | 5.833 | 4.572 | 189.7 |
| 49 | ball | B | 1.4 | lossy | 0.0001 | public | 420 | 1,200 | 1 | 1.666 | 1.284 | 81.9 |
| 50 | box | B | 1.4 | lossy | 1e-06 | public | 420 | 1,680 | 1 | 2.032 | 1.579 | 90.6 |
| 51 | ball | B | 1.7 | magnetic | 0.03 | public | 420 | 1,200 | 1 | 1.440 | 1.160 | 82.1 |
| 52 | ball | M | 2.17 | matched | 0.01 | public | default | 5,712 | 1 | 7.498 | 5.979 | 224.5 |
| 53 | rings | M | 2.17 | matched | 0.01 | public | default | 27,216 | 1 | 19.053 | 15.146 | 469.5 |
| 54 | ball | M | 1.4 | lossy | 1e-08 | public | default | 5,712 | 1 | 12.850 | 7.901 | 224.1 |
| 55 | joined | B | 1.19 | dielectric | 1e-05 | public | 320 | 1,280 | 1 | 2.206 | 1.701 | 84.6 |
| 56 | joined | B | 1.19 | dielectric | 1e-05 | volume20 | 320 | 10,224 | 1 | 0.349 | 0.329 | 94.7 |
| 57 | pair | B | 0.92 | magnetic | 0.0001 | public | 320 | 1,440 | 1 | 2.931 | 2.579 | 86.6 |
| 58 | pair | B | 0.92 | magnetic | 0.0001 | volume20 | 320 | 6,720 | 1 | 0.324 | 0.287 | 91.0 |
| 59 | ball | B | 1.91 | negative | 0.02 | public | default | 5,712 | 1 | 7.735 | 6.749 | 223.8 |
| 60 | ball | B | 1.91 | negative | 0.02 | volume20 | default | 29,424 | 1 | 0.867 | 0.740 | 114.1 |
| 61 | ball | M | 2.38 | lossy | 0.012 | public | default | 5,712 | 1 | 7.458 | 6.366 | 224.1 |
| 62 | ball | M | 2.38 | lossy | 0.012 | volume20 | default | 29,424 | 1 | 1.700 | 1.603 | 113.6 |

## What was subtracted

Let A be the transmission matrix, A₀ the matrix on the same basis with air inside and outside, and b the incident tests. Total and raw use x = A⁻¹ b. Transparent and subtract use x − x₀ with x₀ = A₀⁻¹ b. Difference solves A Δx = (A₀ − A) x₀ directly. The exact exterior radiation of x₀ should be zero. The raw discrete solution can have an error nearly independent of the contrast. The difference of the numerical fields removes the shared error.

Flux uses incident edge integrals instead of x₀. Both applies that substitution to the adjoint receiving field too. [Pilot source](../checks/contrast_flux.py). The small pilot uses double precision, the original orientation and no symmetry reduction. The subtract prototype creates two full solves and forces the reference transmission equation even at zero contrast. Volume suffixes give the requested resolution across the longest span. Public calls use the delivered selection rules.

| ID | Method | Peak m | Main n | Within 1 dB | >3 | Worst dB | Weak n | Weak >3 | Weak worst dB | ΔF / peak | Zero leakage m |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | total | 1.751e-07 | 8 | 0.000% | 8 | 61.249 | 0 | 0 | 0 | 1301 | 0.0002277 |
| 1 | flux | 1.751e-07 | 8 | 100.000% | 0 | 0.45894 | 0 | 0 | 0 | 0.01914 | 2.023e-09 |
| 1 | both | 1.751e-07 | 8 | 100.000% | 0 | 0.82687 | 0 | 0 | 0 | 0.03817 | 2.835e-09 |
| 1 | transparent | 1.751e-07 | 8 | 100.000% | 0 | 0.07355 | 0 | 0 | 0 | 0.008847 | 1.242e-09 |
| 1 | difference | 1.751e-07 | 8 | 100.000% | 0 | 0.07355 | 0 | 0 | 0 | 0.008847 | 1.242e-09 |
| 2 | total | 7.88e-06 | 642 | 0.312% | 638 | 60.51 | 2 | 2 | 60.74 | 33.21 | 2.537e-05 |
| 2 | flux | 7.88e-06 | 642 | 83.333% | 0 | 1.5686 | 2 | 0 | 0.5623 | 0.116 | 8.064e-09 |
| 2 | both | 7.88e-06 | 642 | 71.184% | 0 | 2.3916 | 2 | 0 | 1.861 | 0.1294 | 1.664e-08 |
| 2 | transparent | 7.88e-06 | 642 | 100.000% | 0 | 0.97477 | 2 | 0 | 0.4402 | 0.1042 | 2.476e-09 |
| 2 | difference | 7.88e-06 | 642 | 100.000% | 0 | 0.97477 | 2 | 0 | 0.4402 | 0.1042 | 2.476e-09 |
| 3 | total | 1.486e-07 | 8 | 0.000% | 8 | 27.726 | 0 | 0 | 0 | 23.52 | 3.386e-06 |
| 3 | flux | 1.486e-07 | 8 | 100.000% | 0 | 0.80139 | 0 | 0 | 0 | 0.08834 | 1.087e-10 |
| 3 | both | 1.486e-07 | 8 | 100.000% | 0 | 0.80555 | 0 | 0 | 0 | 0.08924 | 8.607e-11 |
| 3 | transparent | 1.486e-07 | 8 | 100.000% | 0 | 0.7969 | 0 | 0 | 0 | 0.08777 | 1.125e-11 |
| 3 | difference | 1.486e-07 | 8 | 100.000% | 0 | 0.7969 | 0 | 0 | 0 | 0.08777 | 1.125e-11 |
| 4 | total | 0.003215 | 636 | 32.547% | 166 | 21.389 | 8 | 6 | 19.32 | 0.1225 | 5.483e-05 |
| 4 | flux | 0.003215 | 636 | 95.597% | 0 | 1.7753 | 8 | 2 | 5.441 | 0.1006 | 6.007e-06 |
| 4 | both | 0.003215 | 636 | 81.289% | 1 | 3.3975 | 8 | 3 | 8.489 | 0.1176 | 1.207e-05 |
| 4 | transparent | 0.003215 | 636 | 100.000% | 0 | 0.79013 | 8 | 0 | 1.851 | 0.08286 | 1.749e-06 |
| 4 | difference | 0.003215 | 636 | 100.000% | 0 | 0.79013 | 8 | 0 | 1.851 | 0.08286 | 1.749e-06 |
| 5 | total | 1.638e-06 | 8 | 0.000% | 8 | 32.107 | 0 | 0 | 0 | 59.35 | 9.719e-05 |
| 5 | flux | 1.638e-06 | 8 | 12.500% | 7 | 15.227 | 0 | 0 | 0 | 5.119 | 5.432e-06 |
| 5 | both | 1.638e-06 | 8 | 0.000% | 7 | 19.525 | 0 | 0 | 0 | 8.813 | 9.253e-06 |
| 5 | transparent | 1.638e-06 | 8 | 12.500% | 6 | 6.4056 | 0 | 0 | 0 | 1.304 | 1.375e-06 |
| 5 | difference | 1.638e-06 | 8 | 12.500% | 6 | 6.4056 | 0 | 0 | 0 | 1.304 | 1.375e-06 |
| 6 | total | 2.19e-10 | 8 | 0.000% | 8 | 107.02 | 0 | 0 | 0 | 2.243e+05 | 3.063e-05 |
| 6 | flux | 2.19e-10 | 8 | 100.000% | 0 | 0.45669 | 0 | 0 | 0 | 0.06071 | 7.979e-13 |
| 6 | both | 2.19e-10 | 8 | 100.000% | 0 | 0.50205 | 0 | 0 | 0 | 0.06766 | 1.234e-12 |
| 6 | transparent | 2.19e-10 | 8 | 100.000% | 0 | 0.43557 | 0 | 0 | 0 | 0.05379 | 1.842e-13 |
| 6 | difference | 2.19e-10 | 8 | 100.000% | 0 | 0.43557 | 0 | 0 | 0 | 0.05379 | 1.842e-13 |
| 7 | total | 5.729e-06 | 627 | 0.159% | 620 | 63.868 | 17 | 17 | 78 | 23.63 | 0.0001002 |
| 7 | flux | 5.729e-06 | 627 | 96.970% | 1 | 3.5961 | 17 | 11 | 7.225 | 0.02054 | 1.956e-08 |
| 7 | both | 5.729e-06 | 627 | 93.142% | 7 | 6.599 | 17 | 15 | 11.5 | 0.03692 | 3.334e-08 |
| 7 | transparent | 5.729e-06 | 627 | 100.000% | 0 | 0.39244 | 17 | 0 | 1.152 | 0.004304 | 3.674e-09 |
| 7 | difference | 5.729e-06 | 627 | 100.000% | 0 | 0.39244 | 17 | 0 | 1.152 | 0.004304 | 3.674e-09 |
| 8 | total | 1.095e-07 | 8 | 0.000% | 8 | 37.208 | 0 | 0 | 0 | 137.2 | 1.503e-05 |
| 8 | flux | 1.095e-07 | 8 | 100.000% | 0 | 0.034871 | 0 | 0 | 0 | 0.003306 | 1.957e-10 |
| 8 | both | 1.095e-07 | 8 | 100.000% | 0 | 0.070213 | 0 | 0 | 0 | 0.006632 | 2.554e-10 |
| 8 | transparent | 1.095e-07 | 8 | 100.000% | 0 | 0.010924 | 0 | 0 | 0 | 0.00126 | 4.895e-11 |
| 8 | difference | 1.095e-07 | 8 | 100.000% | 0 | 0.010924 | 0 | 0 | 0 | 0.00126 | 4.895e-11 |
| 9 | total | 0.002337 | 580 | 39.828% | 143 | 16.534 | 64 | 58 | 40.96 | 0.07364 | 5.409e-05 |
| 9 | flux | 0.002337 | 580 | 89.828% | 7 | 5.5855 | 64 | 37 | 25.85 | 0.02502 | 9.813e-06 |
| 9 | both | 0.002337 | 580 | 87.069% | 10 | 8.0586 | 64 | 42 | 33.32 | 0.04239 | 1.504e-05 |
| 9 | transparent | 0.002337 | 580 | 95.345% | 0 | 2.4728 | 64 | 21 | 19.04 | 0.009941 | 5.945e-06 |
| 9 | difference | 0.002337 | 580 | 95.345% | 0 | 2.4728 | 64 | 21 | 19.04 | 0.009941 | 5.945e-06 |
| 10 | total | 1.176e-05 | 8 | 0.000% | 8 | 27.204 | 0 | 0 | 0 | 14.97 | 0.000176 |
| 10 | flux | 1.176e-05 | 8 | 37.500% | 3 | 10.404 | 0 | 0 | 0 | 0.9101 | 8.622e-06 |
| 10 | both | 1.176e-05 | 8 | 12.500% | 4 | 11.792 | 0 | 0 | 0 | 1.663 | 1.562e-05 |
| 10 | transparent | 1.176e-05 | 8 | 50.000% | 0 | 1.651 | 0 | 0 | 0 | 0.243 | 2.857e-06 |
| 10 | difference | 1.176e-05 | 8 | 50.000% | 0 | 1.651 | 0 | 0 | 0 | 0.243 | 2.857e-06 |
| 11 | total | 1.751e-10 | 8 | 0.000% | 8 | 117.68 | 0 | 0 | 0 | 7.332e+05 | 0.0001284 |
| 11 | flux | 1.751e-10 | 8 | 100.000% | 0 | 0.52245 | 0 | 0 | 0 | 0.01932 | 1.844e-12 |
| 11 | both | 1.751e-10 | 8 | 100.000% | 0 | 0.97137 | 0 | 0 | 0 | 0.03572 | 2.883e-12 |
| 11 | transparent | 1.751e-10 | 8 | 100.000% | 0 | 0.058481 | 0 | 0 | 0 | 0.00566 | 7.037e-13 |
| 11 | difference | 1.751e-10 | 8 | 100.000% | 0 | 0.058486 | 0 | 0 | 0 | 0.00566 | 7.037e-13 |
| 12 | raw | 7.88e-06 | 642 | 3.271% | 560 | 37.48 | 2 | 2 | 38.05 | 2.395 | 5.462e-06 |
| 13 | subtract | 7.88e-06 | 642 | 100.000% | 0 | 0.11564 | 2 | 0 | 0.02573 | 0.01267 | 2.785e-10 |
| 14 | volume12 | 7.88e-06 | 642 | 100.000% | 0 | 0.13823 | 2 | 0 | 0.137 | 0.01331 | 6.619e-13 |
| 15 | volume20 | 7.88e-06 | 642 | 100.000% | 0 | 0.08665 | 2 | 0 | 0.06597 | 0.009926 | 5.39e-13 |
| 16 | raw | 5.729e-08 | 627 | 0.319% | 625 | 76.09 | 17 | 17 | 80.84 | 215.5 | 2.853e-06 |
| 17 | subtract | 5.729e-08 | 627 | 100.000% | 0 | 0.039984 | 17 | 0 | 0.1606 | 0.0004411 | 4.342e-12 |
| 18 | volume12 | 5.729e-08 | 627 | 100.000% | 0 | 0.2057 | 17 | 0 | 0.2044 | 0.009319 | 2.84e-15 |
| 19 | volume20 | 5.729e-08 | 627 | 100.000% | 0 | 0.074557 | 17 | 0 | 0.07414 | 0.003351 | 2.893e-15 |
| 20 | raw | 0.003215 | 636 | 93.868% | 0 | 2.9228 | 8 | 2 | 10.59 | 0.01419 | 1.276e-05 |
| 21 | subtract | 0.003215 | 636 | 100.000% | 0 | 0.11986 | 8 | 0 | 0.1299 | 0.01283 | 1.967e-07 |
| 22 | volume12 | 0.003215 | 636 | 100.000% | 0 | 0.18463 | 8 | 0 | 0.187 | 0.01573 | 1.033e-07 |
| 23 | volume20 | 0.003215 | 636 | 100.000% | 0 | 0.10419 | 8 | 0 | 0.1047 | 0.01081 | 8.454e-08 |
| 24 | raw | 1.638e-06 | 8 | 0.000% | 7 | 24.724 | 0 | 0 | 0 | 16.24 | 2.348e-05 |
| 25 | subtract | 1.638e-06 | 8 | 12.500% | 1 | 3.8443 | 0 | 0 | 0 | 0.558 | 1.637e-07 |
| 26 | volume12 | 1.638e-06 | 8 | 100.000% | 0 | 0.74324 | 0 | 0 | 0 | 0.0908 | 6.439e-09 |
| 27 | volume20 | 1.638e-06 | 8 | 100.000% | 0 | 0.77183 | 0 | 0 | 0 | 0.09398 | 6.832e-09 |
| 28 | raw | 2.19e-10 | 8 | 0.000% | 8 | 88.65 | 0 | 0 | 0 | 2.707e+04 | 3.608e-06 |
| 29 | subtract | 2.19e-10 | 8 | 100.000% | 0 | 0.040375 | 0 | 0 | 0 | 0.004644 | 8.969e-15 |
| 30 | volume12 | 2.19e-10 | 8 | 100.000% | 0 | 0.13832 | 0 | 0 | 0 | 0.0158 | 3.191e-22 |
| 31 | volume20 | 2.19e-10 | 8 | 100.000% | 0 | 0.064763 | 0 | 0 | 0 | 0.007428 | 1.674e-22 |
| 32 | raw | 1.095e-07 | 8 | 0.000% | 8 | 18.43 | 0 | 0 | 0 | 16.37 | 1.792e-06 |
| 33 | subtract | 1.095e-07 | 8 | 100.000% | 0 | 0.00089293 | 0 | 0 | 0 | 0.0001028 | 4.081e-12 |
| 34 | volume12 | 1.095e-07 | 8 | 100.000% | 0 | 0.059625 | 0 | 0 | 0 | 0.006692 | 1.34e-13 |
| 35 | volume20 | 1.095e-07 | 8 | 100.000% | 0 | 0.021242 | 0 | 0 | 0 | 0.002426 | 1.37e-13 |
| 36 | raw | 0.002172 | 642 | 99.688% | 0 | 1.0904 | 2 | 0 | 2.424 | 0.02104 | 5.403e-06 |
| 37 | subtract | 0.002172 | 642 | 100.000% | 0 | 0.12897 | 2 | 0 | 0.03185 | 0.01265 | 1.064e-07 |
| 38 | volume12 | 0.002172 | 642 | 100.000% | 0 | 0.14617 | 2 | 0 | 0.1451 | 0.01312 | 1.007e-07 |
| 39 | volume20 | 0.002172 | 642 | 100.000% | 0 | 0.090763 | 2 | 0 | 0.07208 | 0.009841 | 8.204e-08 |
| 40 | raw | 1.638e-06 | 8 | 12.500% | 5 | 10.843 | 0 | 0 | 0 | 0.9292 | 9.372e-07 |
| 41 | subtract | 1.638e-06 | 8 | 100.000% | 0 | 0.90011 | 0 | 0 | 0 | 0.1095 | 8.693e-09 |
| 42 | volume32 | 1.638e-06 | 8 | 100.000% | 0 | 0.87863 | 0 | 0 | 0 | 0.1075 | 3.558e-09 |
| 43 | raw | 1.638e-06 | 8 | 25.000% | 5 | 4.5102 | 0 | 0 | 0 | 0.4696 | 1.297e-07 |
| 44 | subtract | 1.638e-06 | 8 | 100.000% | 0 | 0.30973 | 0 | 0 | 0 | 0.03635 | 6.141e-09 |
| 45 | volume32 | 1.638e-06 | 8 | 100.000% | 0 | 0.22536 | 0 | 0 | 0 | 0.02653 | 3.783e-09 |
| 46 | raw | 2.19e-10 | 8 | 0.000% | 8 | 61.575 | 0 | 0 | 0 | 1198 | 1.066e-07 |
| 47 | subtract | 2.19e-10 | 8 | 100.000% | 0 | 0.021837 | 0 | 0 | 0 | 0.002511 | 3.019e-16 |
| 48 | volume32 | 2.19e-10 | 8 | 100.000% | 0 | 0.038683 | 0 | 0 | 0 | 0.004444 | 2.953e-23 |
| 49 | public | 7.88e-06 | 642 | 100.000% | 0 | 0.11564 | 2 | 0 | 0.02573 | 0.01267 | 2.785e-10 |
| 50 | public | 5.729e-08 | 627 | 100.000% | 0 | 0.039984 | 17 | 0 | 0.1606 | 0.0004411 | 4.342e-12 |
| 51 | public | 0.003215 | 636 | 100.000% | 0 | 0.11986 | 8 | 0 | 0.1299 | 0.01283 | 1.967e-07 |
| 52 | public | 1.638e-06 | 8 | 100.000% | 0 | 0.90011 | 0 | 0 | 0 | 0.1095 | 8.693e-09 |
| 53 | public | 1.638e-06 | 8 | 100.000% | 0 | 0.30973 | 0 | 0 | 0 | 0.03635 | 6.141e-09 |
| 54 | public | 2.19e-10 | 8 | 100.000% | 0 | 0.021837 | 0 | 0 | 0 | 0.002511 | 3.019e-16 |
| 55 | public | 1.441e-07 | 644 | 100.000% | 0 | 0.031813 | 0 | 0 | 0 | 0.0004818 | 1.56e-11 |
| 56 | volume20 | 1.441e-07 | 644 | 100.000% | 0 | 0.041993 | 0 | 0 | 0 | 0.004823 | 1.294e-14 |
| 57 | public | 7.651e-07 | 644 | 100.000% | 0 | 0.030431 | 0 | 0 | 0 | 0.0003185 | 6.598e-11 |
| 58 | volume20 | 7.651e-07 | 644 | 100.000% | 0 | 0.038728 | 0 | 0 | 0 | 0.002624 | 3.061e-13 |
| 59 | public | 0.001611 | 638 | 100.000% | 0 | 0.091409 | 6 | 0 | 0.07686 | 0.008456 | 5.172e-09 |
| 60 | volume20 | 0.001611 | 638 | 100.000% | 0 | 0.10174 | 6 | 0 | 0.05004 | 0.01127 | 3.314e-08 |
| 61 | public | 7.053e-05 | 8 | 100.000% | 0 | 0.42573 | 0 | 0 | 0 | 0.04785 | 1.171e-08 |
| 62 | volume20 | 7.053e-05 | 8 | 100.000% | 0 | 0.56706 | 0 | 0 | 0 | 0.06321 | 5.275e-09 |

## Diagnostics

| Pilot | Relative edge interpolation error | Difference residual |
|---:|---:|---:|
| 1 | 0.04811 | 2.033e-15 |
| 2 | 0.02953 | 1.828e-15 |
| 3 | 0.01304 | 1.469e-15 |
| 4 | 0.03426 | 2.037e-15 |
| 5 | 0.04052 | 3.139e-15 |
| 6 | 0.02931 | 2.055e-15 |
| 7 | 0.03202 | 1.66e-15 |
| 8 | 0.01908 | 2.285e-15 |
| 9 | 0.03473 | 2.352e-15 |
| 10 | 0.04984 | 3.815e-15 |
| 11 | 0.0377 | 2.09e-15 |

### Corrected public solves

Divide the peak field to remove by the corrected peak. The residuals are independent matrix checks. Public flows use one mesh and two solves. The last joined, separated and two sphere examples in the holdout file were selected after fixing the method. Both volume and surface rows are included for those cases.

| ID | Material regions | Air peak / final peak | Reference residual | Physical residual |
|---:|---:|---:|---:|---:|
| 49 | 1 | 2.4384 | 4.638e-15 | 6.822e-15 |
| 50 | 1 | 215.62 | 4.001e-15 | 6.201e-15 |
| 51 | 1 | 0.01301 | 3.096e-15 | 3.607e-15 |
| 52 | 1 | 0.73922 | 5.374e-15 | 5.33e-15 |
| 53 | 1 | 0.41882 | 8.067e-15 | 8.572e-15 |
| 54 | 1 | 1200.9 | 5.086e-15 | 5.533e-15 |
| 55 | 2 | 48.071 | 3.228e-15 | 3.16e-15 |
| 57 | 2 | 3.7985 | 3.731e-15 | 3.288e-15 |
| 59 | 1 | 0.0032591 | 4.964e-15 | 4.84e-15 |
| 61 | 1 | 0.026641 | 3.899e-15 | 4.159e-15 |

* Runs 12, 13, 16, 17, 20, 21, 24, 25, 28, 29, 32, 33, 36, 37, 40, 41, 43, 44, 46, 47 — Weak material contrast. Subtraction of large currents may obscure the scattered field
* Runs 12, 13, 16, 17, 20, 21, 24, 25, 28, 29, 32, 33, 36, 37, 49, 50, 51, 55, 57 — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* Runs 14, 15, 18, 19, 22, 23, 26, 27, 30, 31, 34, 35, 38, 39, 42, 45, 48, 56, 58, 60, 62 — Experimental volume discretization. Check by increasing volume_cells
* Runs 49, 50, 52, 53, 54, 55, 57 — The transparent discretization radiated over 10% of the corrected peak. Verify the corrected field and compare with a volume calculation
* Runs 52, 53 — Similar electric and magnetic contrasts can cancel in backscatter. Check a finer mesh and the volume solution
* Runs 54 — Very small material contrast. Check the subtracted field with volume_cells
* Runs 56 — Mixed cells near material junctions have approximate interface normals

## Repeat from tools/FULL_WAVE

Use the last command to regenerate the report and exception list from committed measurements. For an isolated timing comparison, schedule the jobs without other CPU load and use normal process priority.

~~~bash
(
  export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
  python -m checks.contrast_flux box --mono --minimum 40 --threads 1 --material lossy --scale 1e-05 --ka 1.4 || exit  # 1
  python -m checks.contrast_flux ball --minimum 96 --threads 1 --material lossy --scale 0.0001 --ka 1.4 || exit  # 2
  python -m checks.contrast_flux ball --mono --minimum 96 --threads 1 --material dielectric --scale 1e-05 --ka 0.75 || exit  # 3
  python -m checks.contrast_flux ball --minimum 96 --threads 1 --material magnetic --scale 0.03 --ka 1.7 || exit  # 4
  python -m checks.contrast_flux ball --mono --minimum 96 --threads 1 --material matched --scale 0.01 --ka 2.17 || exit  # 5
  python -m checks.contrast_flux ball --mono --minimum 96 --threads 1 --material lossy --scale 1e-08 --ka 1.4 || exit  # 6
  python -m checks.contrast_flux box --minimum 96 --threads 1 --material lossy --scale 0.0001 --ka 1.4 || exit  # 7
  python -m checks.contrast_flux box --mono --minimum 96 --threads 1 --material dielectric --scale 1e-05 --ka 0.75 || exit  # 8
  python -m checks.contrast_flux box --minimum 96 --threads 1 --material magnetic --scale 0.03 --ka 1.7 || exit  # 9
  python -m checks.contrast_flux box --mono --minimum 96 --threads 1 --material matched --scale 0.01 --ka 2.17 || exit  # 10
  python -m checks.contrast_flux box --mono --minimum 96 --threads 1 --material lossy --scale 1e-08 --ka 1.4 || exit  # 11
) >results/contrast_pilot.jsonl
(
  export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
  python -m checks.contrast ball raw --quality standard --minimum 420 --threads 1 --material lossy --scale 0.0001 --ka 1.4 || exit  # 12
  python -m checks.contrast ball subtract --quality standard --minimum 420 --threads 1 --material lossy --scale 0.0001 --ka 1.4 || exit  # 13
  python -m checks.contrast ball volume12 --quality standard --minimum 420 --threads 1 --material lossy --scale 0.0001 --ka 1.4 || exit  # 14
  python -m checks.contrast ball volume20 --quality standard --minimum 420 --threads 1 --material lossy --scale 0.0001 --ka 1.4 || exit  # 15
  python -m checks.contrast box raw --quality standard --minimum 420 --threads 1 --material lossy --scale 1e-06 --ka 1.4 || exit  # 16
  python -m checks.contrast box subtract --quality standard --minimum 420 --threads 1 --material lossy --scale 1e-06 --ka 1.4 || exit  # 17
  python -m checks.contrast box volume12 --quality standard --minimum 420 --threads 1 --material lossy --scale 1e-06 --ka 1.4 || exit  # 18
  python -m checks.contrast box volume20 --quality standard --minimum 420 --threads 1 --material lossy --scale 1e-06 --ka 1.4 || exit  # 19
  python -m checks.contrast ball raw --quality standard --minimum 420 --threads 1 --material magnetic --scale 0.03 --ka 1.7 || exit  # 20
  python -m checks.contrast ball subtract --quality standard --minimum 420 --threads 1 --material magnetic --scale 0.03 --ka 1.7 || exit  # 21
  python -m checks.contrast ball volume12 --quality standard --minimum 420 --threads 1 --material magnetic --scale 0.03 --ka 1.7 || exit  # 22
  python -m checks.contrast ball volume20 --quality standard --minimum 420 --threads 1 --material magnetic --scale 0.03 --ka 1.7 || exit  # 23
  python -m checks.contrast ball raw --quality standard --mono --minimum 420 --threads 1 --material matched --scale 0.01 --ka 2.17 || exit  # 24
  python -m checks.contrast ball subtract --quality standard --mono --minimum 420 --threads 1 --material matched --scale 0.01 --ka 2.17 || exit  # 25
  python -m checks.contrast ball volume12 --quality standard --mono --minimum 420 --threads 1 --material matched --scale 0.01 --ka 2.17 || exit  # 26
  python -m checks.contrast ball volume20 --quality standard --mono --minimum 420 --threads 1 --material matched --scale 0.01 --ka 2.17 || exit  # 27
  python -m checks.contrast ball raw --quality standard --mono --minimum 420 --threads 1 --material lossy --scale 1e-08 --ka 1.4 || exit  # 28
  python -m checks.contrast ball subtract --quality standard --mono --minimum 420 --threads 1 --material lossy --scale 1e-08 --ka 1.4 || exit  # 29
  python -m checks.contrast ball volume12 --quality standard --mono --minimum 420 --threads 1 --material lossy --scale 1e-08 --ka 1.4 || exit  # 30
  python -m checks.contrast ball volume20 --quality standard --mono --minimum 420 --threads 1 --material lossy --scale 1e-08 --ka 1.4 || exit  # 31
  python -m checks.contrast box raw --quality standard --mono --minimum 420 --threads 1 --material dielectric --scale 1e-05 --ka 0.75 || exit  # 32
  python -m checks.contrast box subtract --quality standard --mono --minimum 420 --threads 1 --material dielectric --scale 1e-05 --ka 0.75 || exit  # 33
  python -m checks.contrast box volume12 --quality standard --mono --minimum 420 --threads 1 --material dielectric --scale 1e-05 --ka 0.75 || exit  # 34
  python -m checks.contrast box volume20 --quality standard --mono --minimum 420 --threads 1 --material dielectric --scale 1e-05 --ka 0.75 || exit  # 35
  python -m checks.contrast ball raw --quality standard --minimum 420 --threads 1 --material negative --scale 0.05 --ka 1.4 || exit  # 36
  python -m checks.contrast ball subtract --quality standard --minimum 420 --threads 1 --material negative --scale 0.05 --ka 1.4 || exit  # 37
  python -m checks.contrast ball volume12 --quality standard --minimum 420 --threads 1 --material negative --scale 0.05 --ka 1.4 || exit  # 38
  python -m checks.contrast ball volume20 --quality standard --minimum 420 --threads 1 --material negative --scale 0.05 --ka 1.4 || exit  # 39
) >results/contrast_small.jsonl
(
  export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
  python -m checks.contrast ball raw --quality standard --mono --threads 1 --material matched --scale 0.01 --ka 2.17 || exit  # 40
  python -m checks.contrast ball subtract --quality standard --mono --threads 1 --material matched --scale 0.01 --ka 2.17 || exit  # 41
  python -m checks.contrast ball volume32 --quality standard --mono --threads 1 --material matched --scale 0.01 --ka 2.17 || exit  # 42
  python -m checks.contrast rings raw --quality standard --mono --threads 1 --material matched --scale 0.01 --ka 2.17 || exit  # 43
  python -m checks.contrast rings subtract --quality standard --mono --threads 1 --material matched --scale 0.01 --ka 2.17 || exit  # 44
  python -m checks.contrast rings volume32 --quality standard --mono --threads 1 --material matched --scale 0.01 --ka 2.17 || exit  # 45
  python -m checks.contrast ball raw --quality standard --mono --threads 1 --material lossy --scale 1e-08 --ka 1.4 || exit  # 46
  python -m checks.contrast ball subtract --quality standard --mono --threads 1 --material lossy --scale 1e-08 --ka 1.4 || exit  # 47
  python -m checks.contrast ball volume32 --quality standard --mono --threads 1 --material lossy --scale 1e-08 --ka 1.4 || exit  # 48
) >results/contrast_deep.jsonl
(
  export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
  python -m checks.contrast ball public --quality standard --minimum 420 --threads 1 --material lossy --scale 0.0001 --ka 1.4 || exit  # 49
  python -m checks.contrast box public --quality standard --minimum 420 --threads 1 --material lossy --scale 1e-06 --ka 1.4 || exit  # 50
  python -m checks.contrast ball public --quality standard --minimum 420 --threads 1 --material magnetic --scale 0.03 --ka 1.7 || exit  # 51
  python -m checks.contrast ball public --quality standard --mono --threads 1 --material matched --scale 0.01 --ka 2.17 || exit  # 52
  python -m checks.contrast rings public --quality standard --mono --threads 1 --material matched --scale 0.01 --ka 2.17 || exit  # 53
  python -m checks.contrast ball public --quality standard --mono --threads 1 --material lossy --scale 1e-08 --ka 1.4 || exit  # 54
) >results/contrast_api.jsonl
(
  export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
  python -m checks.contrast joined public --quality standard --minimum 320 --threads 1 --material dielectric --scale 1e-05 --ka 1.19 || exit  # 55
  python -m checks.contrast joined volume20 --quality standard --minimum 320 --threads 1 --material dielectric --scale 1e-05 --ka 1.19 || exit  # 56
  python -m checks.contrast pair public --quality standard --minimum 320 --threads 1 --material magnetic --scale 0.0001 --ka 0.92 || exit  # 57
  python -m checks.contrast pair volume20 --quality standard --minimum 320 --threads 1 --material magnetic --scale 0.0001 --ka 0.92 || exit  # 58
  python -m checks.contrast ball public --quality standard --threads 1 --material negative --scale 0.02 --ka 1.91 || exit  # 59
  python -m checks.contrast ball volume20 --quality standard --threads 1 --material negative --scale 0.02 --ka 1.91 || exit  # 60
  python -m checks.contrast ball public --quality standard --mono --threads 1 --material lossy --scale 0.012 --ka 2.38 || exit  # 61
  python -m checks.contrast ball volume20 --quality standard --mono --threads 1 --material lossy --scale 0.012 --ka 2.38 || exit  # 62
) >results/contrast_hold.jsonl
python -m checks.contrast_report results/contrast_pilot.jsonl results/contrast_small.jsonl results/contrast_deep.jsonl results/contrast_api.jsonl results/contrast_hold.jsonl
~~~
