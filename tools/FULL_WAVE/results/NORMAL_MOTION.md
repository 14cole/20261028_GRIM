# First variation of the field with a moving PEC boundary

A separate test from [enriching the currents at fixed geometry](ENRICHMENT.md). Use the 3-D mesh from the ordinary remesher with mirrors, double precision, standard quadrature, dense combined-field factors and direct angles. Turn off cyclic modes, interior diagnostics and incident compression. Recover complete currents from the symmetry solutions. Check that their plane-wave projections reproduce all four original fields before computing any shape correction.

Let h be the desired displacement along the exterior normal. For direction and polarization a let Jₐ = n × η₀Hₐ, and Eₙₐ = j div Jₐ / k. The PEC condition differentiated on a smooth surface gives the incremental tangential field −∇ₛ(h Eₙₐ) − jk h Jₐ. Test the enforcing electric source with the reciprocal receive current Jᵦ. Integrate the gradient by parts on the closed surface. Multiply by −jk/(4π) to radiate. The first-order change in meters is

~~~text
δFᵦₐ = ∫ h (k² Jᵦ·Jₐ − div Jᵦ div Jₐ) dS / (4π).
~~~

Both products are bilinear without conjugation. A sharp ridge invalidates the smoothness assumption. On a panel of area A substitute (x−pᵢ)/(2A) and 1/A for each unit-flux half and its divergence. Integrate a 3 by 3 local correction matrix. Apply it to the incident columns in groups. No second factorization. See [the implementation](../checks/shape_variation.py).

* Base uses the input field prediction on the solver mesh. Sample and surface measure h by projecting the vector from a solver quadrature point to the nearest input triangle onto the solver normal. Use three points for sample and twelve for surface.
* Plane intersects the solver normal with the closest old plane if the normals are within 45 degrees. Else use the surface value.
* Smooth uses extra information, the analytic ball or prescribed meridian. This is a control. A general CAD mesh has no such information.
* All corrections are applied once as F + δF. Preserve the phase at the origin. None corrects errors in the currents on the fixed geometry.

## Translation and dilation

A translation by t has h = n·t and δF = 2jk (r·t) F. Use t = (0.36, −0.48, 0.8) in the folded incident frame. Shift gives maximum absolute discrepancy divided by 2k times the maximum base amplitude. Dilation uses h = n·x. For the ball compare the derivative against a centered difference of the exact series with radius factors 1 ± 1e−5. Scale gives maximum relative discrepancy on both co-polar channels.

Linux x64, AMD EPYC 9V74 80-Core Processor. One low-priority CPU and BLAS worker per solve on a shared four-core quota. Fresh process per case. H is maximum sampled absolute normal displacement. Order counts geometric isometries. Directions count pairs of solved columns. Solve time includes computing currents. Variation time includes both quadratures, validation and array export. Wall and CPU seconds include meshing. Peak process RSS in MiB.

| setting | minimum currents | wavelength step | grade |
|---|---:|---:|---:|
| small | 220 | 0.23 | 0.8 |
| medium | 940 | 0.19 | 0.72 |
| large | 2450 | 0.16 | 0.6 |

| shape-GHz-size | currents | order | directions | H mm | shift | scale | solve s | variation s | wall s | CPU s | MiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ball-1-small | 276 | 8 | 364 | 2.862 | 0.01586 | 0.04675 | 3.55 | 0.33 | 12.69 | 2.69 | 82.7 |
| ball-1.3091-small | 276 | 8 | 364 | 2.862 | 0.02244 | 0.1047 | 3.53 | 0.62 | 10.86 | 2.94 | 82.1 |
| ball-2-small | 468 | 8 | 364 | 0.9562 | 0.03577 | 0.04147 | 0.90 | 2.92 | 5.15 | 2.25 | 93.0 |
| ball-3-small | 984 | 8 | 364 | 0.4847 | 0.02059 | 0.03431 | 9.35 | 1.11 | 18.48 | 3.68 | 122.0 |
| can-0.75-small | 312 | 16 | 361 | 4.329 | 0.1252 | – | 9.50 | 1.40 | 11.50 | 1.73 | 83.4 |
| can-1.5-small | 816 | 16 | 361 | 1.015 | 0.07138 | – | 5.95 | 3.16 | 9.85 | 3.38 | 114.0 |
| can-2-small | 1,560 | 16 | 361 | 2.19 | 0.05526 | – | 13.52 | 5.89 | 20.45 | 6.08 | 157.2 |
| disk-1.5-small | 408 | 16 | 361 | 0.5209 | 0.04433 | – | 3.49 | 0.28 | 6.63 | 1.02 | 88.8 |
| disk-3-small | 1,080 | 16 | 361 | 0.2153 | 0.02513 | – | 9.01 | 6.89 | 18.79 | 3.50 | 128.6 |
| spindle-1-small | 1,200 | 8 | 718 | 3.01 | 0.06878 | – | 14.23 | 3.16 | 18.47 | 4.45 | 233.1 |
| fin-1.7-small | 456 | 16 | 37 | 0.4475 | 0.05252 | – | 1.89 | 0.11 | 2.57 | 0.70 | 68.2 |
| duct-2.4-small | 1,440 | 8 | 73 | 0.6853 | 0.225 | – | 9.74 | 0.54 | 12.55 | 3.64 | 87.5 |
| ball-1-medium | 1,260 | 8 | 364 | 0.4703 | 0.00451 | 0.005975 | 12.42 | 9.31 | 28.93 | 5.47 | 137.9 |
| ball-1.3091-medium | 1,260 | 8 | 364 | 0.4703 | 0.005945 | 0.01493 | 15.09 | 8.16 | 30.58 | 5.17 | 137.8 |
| ball-2-medium | 1,260 | 8 | 364 | 0.4703 | 0.01841 | 0.02217 | 16.94 | 2.78 | 30.08 | 6.12 | 138.0 |
| ball-3-medium | 1,416 | 8 | 364 | 0.5828 | 0.04398 | 0.07251 | 15.08 | 8.65 | 28.61 | 5.84 | 146.6 |
| can-0.75-medium | 1,464 | 16 | 361 | 2.586 | 0.08333 | – | 2.84 | 1.41 | 4.90 | 2.65 | 151.8 |
| can-1.5-medium | 1,464 | 16 | 361 | 2.586 | 0.0532 | – | 8.47 | 3.48 | 13.45 | 3.80 | 151.5 |
| can-2-medium | 2,400 | 16 | 361 | 0.8439 | 0.04303 | – | 12.66 | 5.06 | 23.83 | 6.55 | 206.7 |
| disk-1.5-medium | 1,704 | 16 | 361 | 0.1929 | 0.02623 | – | 9.11 | 1.63 | 11.11 | 3.87 | 166.1 |
| disk-3-medium | 1,752 | 16 | 361 | 0.156 | 0.02157 | – | 10.39 | 6.01 | 22.84 | 5.63 | 169.0 |
| spindle-1-medium | 1,560 | 8 | 718 | 3.49 | 0.05708 | – | 12.00 | 3.91 | 18.40 | 9.17 | 268.9 |
| fin-1.7-medium | 1,680 | 16 | 37 | 0.1134 | 0.04067 | – | 1.54 | 0.35 | 2.45 | 1.89 | 83.8 |
| duct-2.4-medium | 2,160 | 8 | 73 | 1.039 | 0.1694 | – | 21.79 | 0.56 | 23.68 | 7.32 | 102.7 |
| ball-1-large | 3,240 | 8 | 364 | 0.1959 | 0.001881 | 0.003415 | 33.99 | 14.40 | 56.27 | 12.30 | 262.2 |
| ball-1.3091-large | 3,240 | 8 | 364 | 0.1959 | 0.002772 | 0.005592 | 33.45 | 9.28 | 58.05 | 11.71 | 262.0 |
| ball-2-large | 3,240 | 8 | 364 | 0.1959 | 0.007144 | 0.00566 | 15.46 | 7.74 | 27.65 | 10.75 | 262.0 |
| ball-3-large | 3,240 | 8 | 364 | 0.1959 | 0.01315 | 0.01722 | 21.94 | 8.77 | 35.09 | 11.97 | 261.0 |
| can-0.75-large | 4,056 | 16 | 361 | 0.4567 | 0.0589 | – | 28.69 | 10.66 | 40.14 | 9.44 | 325.4 |
| can-1.5-large | 4,056 | 16 | 361 | 0.4567 | 0.03396 | – | 22.92 | 10.33 | 35.00 | 13.85 | 325.2 |
| can-2-large | 4,056 | 16 | 361 | 0.4567 | 0.03133 | – | 18.76 | 10.00 | 34.33 | 15.21 | 325.2 |
| disk-1.5-large | 3,936 | 16 | 361 | 0.1193 | 0.02067 | – | 28.43 | 22.18 | 53.44 | 12.37 | 317.3 |
| disk-3-large | 3,936 | 16 | 361 | 0.1193 | 0.01549 | – | 23.19 | 19.16 | 43.32 | 8.94 | 317.4 |
| spindle-1-large | 4,608 | 8 | 718 | 1.175 | 0.04254 | – | 65.62 | 16.40 | 89.23 | 23.46 | 655.6 |
| fin-1.7-large | 4,176 | 16 | 37 | 0.0008515 | 0.02748 | – | 8.18 | 0.90 | 13.72 | 3.58 | 118.8 |
| duct-2.4-large | 4,464 | 8 | 73 | 0.5455 | 0.09533 | – | 32.71 | 9.00 | 43.74 | 8.89 | 185.8 |


## Gains, new misses and flags

Use the exact sphere or the independent GHOST data for VV and HH. Band begins 40 dB below the joint peak in each run. Count finite responses down to 1e−12 times peak. Saved and new count movements out of or into the set above 3 dB error. Flag the original look if the correction exceeds (1−10^(−1/20)) times its amplitude. Missed counts original errors above 3 dB with no such flag.

| group | body | correction | looks | ≤1 dB | >3 | max dB | saved | new | flags | missed |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| main | pooled | base | 44,169 | 43,660 | 25 | 6.6116 | 0 | 0 | 0 | 25 |
| main | pooled | sample | 44,169 | 43,827 | 18 | 6.8675 | 11 | 4 | 604 | 8 |
| main | pooled | surface | 44,169 | 43,826 | 16 | 6.7823 | 14 | 5 | 655 | 9 |
| main | pooled | plane | 44,169 | 43,826 | 17 | 6.7535 | 13 | 5 | 673 | 9 |
| main | pooled | smooth | 44,169 | 43,850 | 17 | 6.9072 | 13 | 5 | 663 | 9 |
| main | ball | base | 17,376 | 17,376 | 0 | 0.79393 | 0 | 0 | 0 | 0 |
| main | ball | sample | 17,376 | 17,376 | 0 | 0.17499 | 0 | 0 | 6 | 0 |
| main | ball | surface | 17,376 | 17,376 | 0 | 0.18147 | 0 | 0 | 8 | 0 |
| main | ball | plane | 17,376 | 17,376 | 0 | 0.18144 | 0 | 0 | 12 | 0 |
| main | ball | smooth | 17,376 | 17,376 | 0 | 0.14509 | 0 | 0 | 8 | 0 |
| main | can | base | 12,996 | 12,744 | 10 | 4.7611 | 0 | 0 | 0 | 10 |
| main | can | sample | 12,996 | 12,824 | 4 | 5.4422 | 8 | 2 | 378 | 2 |
| main | can | surface | 12,996 | 12,834 | 4 | 5.4825 | 8 | 2 | 402 | 2 |
| main | can | plane | 12,996 | 12,834 | 4 | 5.5847 | 8 | 2 | 410 | 2 |
| main | can | smooth | 12,996 | 12,840 | 4 | 5.2266 | 8 | 2 | 402 | 2 |
| main | disk | base | 8,670 | 8,612 | 0 | 2.1701 | 0 | 0 | 0 | 0 |
| main | disk | sample | 8,670 | 8,608 | 0 | 2.1735 | 0 | 0 | 0 | 0 |
| main | disk | surface | 8,670 | 8,610 | 0 | 2.1334 | 0 | 0 | 0 | 0 |
| main | disk | plane | 8,670 | 8,610 | 0 | 2.1349 | 0 | 0 | 0 | 0 |
| main | disk | smooth | 8,670 | 8,624 | 0 | 1.9694 | 0 | 0 | 0 | 0 |
| main | spindle | base | 4,290 | 4,107 | 12 | 6.6116 | 0 | 0 | 0 | 12 |
| main | spindle | sample | 4,290 | 4,198 | 11 | 6.8675 | 3 | 2 | 217 | 5 |
| main | spindle | surface | 4,290 | 4,185 | 12 | 6.7823 | 3 | 3 | 242 | 6 |
| main | spindle | plane | 4,290 | 4,185 | 13 | 6.7535 | 2 | 3 | 248 | 6 |
| main | spindle | smooth | 4,290 | 4,182 | 12 | 6.9072 | 3 | 3 | 247 | 6 |
| main | fin | base | 399 | 387 | 2 | 3.1315 | 0 | 0 | 0 | 2 |
| main | fin | sample | 399 | 389 | 2 | 3.0782 | 0 | 0 | 2 | 0 |
| main | fin | surface | 399 | 389 | 0 | 2.6469 | 2 | 0 | 2 | 0 |
| main | fin | plane | 399 | 389 | 0 | 2.6394 | 2 | 0 | 2 | 0 |
| main | fin | smooth | 399 | 395 | 0 | 2.0704 | 2 | 0 | 4 | 0 |
| main | duct | base | 438 | 434 | 1 | 3.3579 | 0 | 0 | 0 | 1 |
| main | duct | sample | 438 | 432 | 1 | 3.0808 | 0 | 0 | 1 | 1 |
| main | duct | surface | 438 | 432 | 0 | 2.9892 | 1 | 0 | 1 | 1 |
| main | duct | plane | 438 | 432 | 0 | 2.9686 | 1 | 0 | 1 | 1 |
| main | duct | smooth | 438 | 433 | 1 | 3.1248 | 0 | 0 | 2 | 1 |
| weak | pooled | base | 147 | 71 | 27 | 11.66 | 0 | 0 | 0 | 27 |
| weak | pooled | sample | 147 | 71 | 30 | 11.668 | 4 | 7 | 48 | 9 |
| weak | pooled | surface | 147 | 71 | 30 | 11.097 | 2 | 5 | 46 | 11 |
| weak | pooled | plane | 147 | 71 | 30 | 10.835 | 2 | 5 | 47 | 11 |
| weak | pooled | smooth | 147 | 85 | 29 | 10.523 | 4 | 6 | 57 | 6 |
| weak | can | base | 36 | 10 | 12 | 9.7482 | 0 | 0 | 0 | 12 |
| weak | can | sample | 36 | 6 | 14 | 11.668 | 2 | 4 | 20 | 2 |
| weak | can | surface | 36 | 6 | 14 | 10.672 | 0 | 2 | 16 | 4 |
| weak | can | plane | 36 | 6 | 14 | 10.835 | 0 | 2 | 16 | 4 |
| weak | can | smooth | 36 | 10 | 14 | 9.4231 | 0 | 2 | 16 | 2 |
| weak | disk | base | 18 | 10 | 0 | 2.3678 | 0 | 0 | 0 | 0 |
| weak | disk | sample | 18 | 10 | 0 | 2.1489 | 0 | 0 | 0 | 0 |
| weak | disk | surface | 18 | 10 | 0 | 2.2908 | 0 | 0 | 0 | 0 |
| weak | disk | plane | 18 | 10 | 0 | 2.2917 | 0 | 0 | 0 | 0 |
| weak | disk | smooth | 18 | 14 | 0 | 1.5308 | 0 | 0 | 2 | 0 |
| weak | spindle | base | 54 | 29 | 8 | 11.66 | 0 | 0 | 0 | 8 |
| weak | spindle | sample | 54 | 33 | 11 | 10.404 | 0 | 3 | 26 | 2 |
| weak | spindle | surface | 54 | 33 | 11 | 11.097 | 0 | 3 | 26 | 2 |
| weak | spindle | plane | 54 | 33 | 11 | 10.71 | 0 | 3 | 27 | 2 |
| weak | spindle | smooth | 54 | 34 | 12 | 10.523 | 0 | 4 | 26 | 2 |
| weak | fin | base | 39 | 22 | 7 | 6.1241 | 0 | 0 | 0 | 7 |
| weak | fin | sample | 39 | 22 | 5 | 5.7303 | 2 | 0 | 2 | 5 |
| weak | fin | surface | 39 | 22 | 5 | 5.4629 | 2 | 0 | 4 | 5 |
| weak | fin | plane | 39 | 22 | 5 | 5.4551 | 2 | 0 | 4 | 5 |
| weak | fin | smooth | 39 | 27 | 3 | 4.8694 | 4 | 0 | 13 | 2 |

## All test cases

Cross gives maximum leakage in meters. ΔF gives maximum co-polar complex error over the reference peak. [Original fields and derivatives](normal_motion.npz) and [individual looks above 1 dB on any method](normal_motion_misses.csv).

| case | method | main | % ≤1 dB | >3 | max dB | weak | >3 | max weak dB | cross m | ΔF |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ball-1-small | base | 1448 | 100.000 | 0 | 0.58143 | 0 | 0 | 0 | 0.001132 | 0.07242 |
| ball-1-small | sample | 1448 | 100.000 | 0 | 0.087843 | 0 | 0 | 0 | 4.966e-05 | 0.01016 |
| ball-1-small | surface | 1448 | 100.000 | 0 | 0.074709 | 0 | 0 | 0 | 6.178e-05 | 0.00864 |
| ball-1-small | plane | 1448 | 100.000 | 0 | 0.069063 | 0 | 0 | 0 | 7.633e-05 | 0.007964 |
| ball-1-small | smooth | 1448 | 100.000 | 0 | 0.049163 | 0 | 0 | 0 | 5.952e-05 | 0.005646 |
| ball-1.3091-small | base | 1448 | 100.000 | 0 | 0.79393 | 0 | 0 | 0 | 0.002398 | 0.1069 |
| ball-1.3091-small | sample | 1448 | 100.000 | 0 | 0.17287 | 0 | 0 | 0 | 0.0002337 | 0.0204 |
| ball-1.3091-small | surface | 1448 | 100.000 | 0 | 0.16264 | 0 | 0 | 0 | 0.0003036 | 0.01945 |
| ball-1.3091-small | plane | 1448 | 100.000 | 0 | 0.16348 | 0 | 0 | 0 | 0.0003402 | 0.01951 |
| ball-1.3091-small | smooth | 1448 | 100.000 | 0 | 0.13691 | 0 | 0 | 0 | 0.0002927 | 0.01589 |
| ball-2-small | base | 1448 | 100.000 | 0 | 0.19023 | 0 | 0 | 0 | 0.0003323 | 0.03651 |
| ball-2-small | sample | 1448 | 100.000 | 0 | 0.12504 | 0 | 0 | 0 | 0.0002787 | 0.02711 |
| ball-2-small | surface | 1448 | 100.000 | 0 | 0.1324 | 0 | 0 | 0 | 0.0002928 | 0.02569 |
| ball-2-small | plane | 1448 | 100.000 | 0 | 0.13157 | 0 | 0 | 0 | 0.0002907 | 0.02598 |
| ball-2-small | smooth | 1448 | 100.000 | 0 | 0.13565 | 0 | 0 | 0 | 0.0002775 | 0.01619 |
| ball-3-small | base | 1448 | 100.000 | 0 | 0.14917 | 0 | 0 | 0 | 0.000317 | 0.02154 |
| ball-3-small | sample | 1448 | 100.000 | 0 | 0.13846 | 0 | 0 | 0 | 0.0002862 | 0.02001 |
| ball-3-small | surface | 1448 | 100.000 | 0 | 0.1308 | 0 | 0 | 0 | 0.0002789 | 0.01889 |
| ball-3-small | plane | 1448 | 100.000 | 0 | 0.13102 | 0 | 0 | 0 | 0.0002789 | 0.01895 |
| ball-3-small | smooth | 1448 | 100.000 | 0 | 0.093684 | 0 | 0 | 0 | 0.0002681 | 0.01111 |
| can-0.75-small | base | 1448 | 97.652 | 0 | 1.44 | 0 | 0 | 0 | 0.03034 | 0.06104 |
| can-0.75-small | sample | 1448 | 100.000 | 0 | 0.62389 | 0 | 0 | 0 | 0.03036 | 0.02919 |
| can-0.75-small | surface | 1448 | 100.000 | 0 | 0.7245 | 0 | 0 | 0 | 0.02995 | 0.03009 |
| can-0.75-small | plane | 1448 | 100.000 | 0 | 0.71657 | 0 | 0 | 0 | 0.02994 | 0.03026 |
| can-0.75-small | smooth | 1448 | 100.000 | 0 | 0.71025 | 0 | 0 | 0 | 0.03 | 0.03036 |
| can-1.5-small | base | 1442 | 96.255 | 2 | 3.0543 | 6 | 4 | 9.7482 | 0.03206 | 0.0165 |
| can-1.5-small | sample | 1442 | 95.839 | 2 | 3.1143 | 6 | 4 | 10.013 | 0.032 | 0.01677 |
| can-1.5-small | surface | 1442 | 96.117 | 2 | 3.0665 | 6 | 4 | 10.405 | 0.03204 | 0.01635 |
| can-1.5-small | plane | 1442 | 95.978 | 2 | 3.0602 | 6 | 4 | 10.612 | 0.03204 | 0.01634 |
| can-1.5-small | smooth | 1442 | 96.533 | 2 | 3.1216 | 6 | 4 | 8.527 | 0.03205 | 0.01655 |
| can-2-small | base | 1442 | 93.065 | 4 | 3.9694 | 6 | 4 | 7.3569 | 0.03097 | 0.02258 |
| can-2-small | sample | 1442 | 95.007 | 2 | 5.4422 | 6 | 4 | 5.6522 | 0.03049 | 0.01479 |
| can-2-small | surface | 1442 | 94.868 | 2 | 5.4825 | 6 | 4 | 5.7843 | 0.03054 | 0.01524 |
| can-2-small | plane | 1442 | 94.868 | 2 | 5.5847 | 6 | 4 | 5.8059 | 0.03053 | 0.01537 |
| can-2-small | smooth | 1442 | 95.007 | 2 | 5.2266 | 6 | 4 | 5.5988 | 0.03057 | 0.01515 |
| disk-1.5-small | base | 1446 | 97.372 | 0 | 2.1701 | 2 | 0 | 1.4514 | 0.01672 | 0.008611 |
| disk-1.5-small | sample | 1446 | 97.372 | 0 | 2.1735 | 2 | 0 | 1.4594 | 0.01673 | 0.00848 |
| disk-1.5-small | surface | 1446 | 97.510 | 0 | 2.1334 | 2 | 0 | 1.4131 | 0.01673 | 0.008584 |
| disk-1.5-small | plane | 1446 | 97.510 | 0 | 2.1349 | 2 | 0 | 1.4141 | 0.01673 | 0.008586 |
| disk-1.5-small | smooth | 1446 | 97.787 | 0 | 1.9694 | 2 | 0 | 1.2594 | 0.01675 | 0.008499 |
| disk-3-small | base | 1444 | 99.030 | 0 | 1.8533 | 4 | 0 | 2.3678 | 0.0217 | 0.01137 |
| disk-3-small | sample | 1444 | 98.892 | 0 | 1.8664 | 4 | 0 | 2.1489 | 0.02168 | 0.01133 |
| disk-3-small | surface | 1444 | 98.892 | 0 | 1.9141 | 4 | 0 | 2.2908 | 0.02173 | 0.01124 |
| disk-3-small | plane | 1444 | 98.892 | 0 | 1.9142 | 4 | 0 | 2.2917 | 0.02173 | 0.01124 |
| disk-3-small | smooth | 1444 | 99.307 | 0 | 1.4593 | 4 | 0 | 1.5308 | 0.02174 | 0.01104 |
| spindle-1-small | base | 1430 | 91.259 | 12 | 6.6116 | 18 | 4 | 11.66 | 0.06361 | 0.06315 |
| spindle-1-small | sample | 1430 | 94.476 | 11 | 6.8675 | 18 | 4 | 10.404 | 0.06424 | 0.05411 |
| spindle-1-small | surface | 1430 | 93.566 | 12 | 6.7823 | 18 | 5 | 10.501 | 0.06425 | 0.05424 |
| spindle-1-small | plane | 1430 | 93.706 | 13 | 6.7535 | 18 | 5 | 10.569 | 0.0643 | 0.05449 |
| spindle-1-small | smooth | 1430 | 93.427 | 12 | 6.9072 | 18 | 5 | 10.523 | 0.06419 | 0.05404 |
| fin-1.7-small | base | 133 | 92.481 | 2 | 3.1315 | 13 | 5 | 6.1241 | 4.401e-18 | 0.007241 |
| fin-1.7-small | sample | 133 | 93.985 | 2 | 3.0782 | 13 | 3 | 5.7303 | 1.727e-17 | 0.006055 |
| fin-1.7-small | surface | 133 | 93.985 | 0 | 2.6469 | 13 | 3 | 5.4629 | 1.618e-17 | 0.005969 |
| fin-1.7-small | plane | 133 | 93.985 | 0 | 2.6394 | 13 | 3 | 5.4551 | 1.668e-17 | 0.005976 |
| fin-1.7-small | smooth | 133 | 96.992 | 0 | 2.0704 | 13 | 3 | 4.8694 | 4.836e-18 | 0.005614 |
| duct-2.4-small | base | 146 | 97.945 | 1 | 3.3579 | 0 | 0 | 0 | 2.263e-17 | 0.03644 |
| duct-2.4-small | sample | 146 | 97.945 | 1 | 3.0808 | 0 | 0 | 0 | 5.184e-17 | 0.03808 |
| duct-2.4-small | surface | 146 | 97.945 | 0 | 2.9892 | 0 | 0 | 0 | 2.343e-17 | 0.03749 |
| duct-2.4-small | plane | 146 | 97.945 | 0 | 2.9686 | 0 | 0 | 0 | 1.483e-07 | 0.03712 |
| duct-2.4-small | smooth | 146 | 97.945 | 1 | 3.1248 | 0 | 0 | 0 | 2.179e-17 | 0.04208 |
| ball-1-medium | base | 1448 | 100.000 | 0 | 0.028178 | 0 | 0 | 0 | 6.384e-06 | 0.003639 |
| ball-1-medium | sample | 1448 | 100.000 | 0 | 0.028372 | 0 | 0 | 0 | 4.798e-06 | 0.00354 |
| ball-1-medium | surface | 1448 | 100.000 | 0 | 0.027334 | 0 | 0 | 0 | 5.274e-06 | 0.003421 |
| ball-1-medium | plane | 1448 | 100.000 | 0 | 0.027421 | 0 | 0 | 0 | 5.225e-06 | 0.003431 |
| ball-1-medium | smooth | 1448 | 100.000 | 0 | 0.0022371 | 0 | 0 | 0 | 5.483e-06 | 0.0003338 |
| ball-1.3091-medium | base | 1448 | 100.000 | 0 | 0.042524 | 0 | 0 | 0 | 1.706e-05 | 0.006411 |
| ball-1.3091-medium | sample | 1448 | 100.000 | 0 | 0.040598 | 0 | 0 | 0 | 1.645e-05 | 0.006174 |
| ball-1.3091-medium | surface | 1448 | 100.000 | 0 | 0.040753 | 0 | 0 | 0 | 2.091e-05 | 0.00606 |
| ball-1.3091-medium | plane | 1448 | 100.000 | 0 | 0.040847 | 0 | 0 | 0 | 2.082e-05 | 0.006091 |
| ball-1.3091-medium | smooth | 1448 | 100.000 | 0 | 0.014167 | 0 | 0 | 0 | 1.726e-05 | 0.001685 |
| ball-2-medium | base | 1448 | 100.000 | 0 | 0.030675 | 0 | 0 | 0 | 6.142e-05 | 0.01393 |
| ball-2-medium | sample | 1448 | 100.000 | 0 | 0.049471 | 0 | 0 | 0 | 0.0001036 | 0.01416 |
| ball-2-medium | surface | 1448 | 100.000 | 0 | 0.060002 | 0 | 0 | 0 | 0.0001286 | 0.01387 |
| ball-2-medium | plane | 1448 | 100.000 | 0 | 0.059902 | 0 | 0 | 0 | 0.0001282 | 0.01393 |
| ball-2-medium | smooth | 1448 | 100.000 | 0 | 0.061299 | 0 | 0 | 0 | 0.0001084 | 0.007089 |
| ball-3-medium | base | 1448 | 100.000 | 0 | 0.091158 | 0 | 0 | 0 | 0.0001875 | 0.01575 |
| ball-3-medium | sample | 1448 | 100.000 | 0 | 0.17499 | 0 | 0 | 0 | 0.0002991 | 0.02529 |
| ball-3-medium | surface | 1448 | 100.000 | 0 | 0.18147 | 0 | 0 | 0 | 0.0003019 | 0.0262 |
| ball-3-medium | plane | 1448 | 100.000 | 0 | 0.18144 | 0 | 0 | 0 | 0.0003018 | 0.02624 |
| ball-3-medium | smooth | 1448 | 100.000 | 0 | 0.14509 | 0 | 0 | 0 | 0.0002714 | 0.01777 |
| can-0.75-medium | base | 1448 | 100.000 | 0 | 0.31624 | 0 | 0 | 0 | 0.03047 | 0.01222 |
| can-0.75-medium | sample | 1448 | 100.000 | 0 | 0.16647 | 0 | 0 | 0 | 0.03078 | 0.007962 |
| can-0.75-medium | surface | 1448 | 100.000 | 0 | 0.15282 | 0 | 0 | 0 | 0.03079 | 0.007338 |
| can-0.75-medium | plane | 1448 | 100.000 | 0 | 0.14938 | 0 | 0 | 0 | 0.03079 | 0.007256 |
| can-0.75-medium | smooth | 1448 | 100.000 | 0 | 0.13968 | 0 | 0 | 0 | 0.03083 | 0.006475 |
| can-1.5-medium | base | 1442 | 96.255 | 4 | 4.7611 | 6 | 2 | 5.0162 | 0.03447 | 0.02029 |
| can-1.5-medium | sample | 1442 | 98.474 | 0 | 2.0091 | 6 | 2 | 11.668 | 0.03162 | 0.01299 |
| can-1.5-medium | surface | 1442 | 98.752 | 0 | 1.99 | 6 | 4 | 10.672 | 0.03161 | 0.0132 |
| can-1.5-medium | plane | 1442 | 98.752 | 0 | 2.0223 | 6 | 4 | 10.835 | 0.03157 | 0.01349 |
| can-1.5-medium | smooth | 1442 | 98.752 | 0 | 2.1523 | 6 | 4 | 9.4231 | 0.03161 | 0.0133 |
| can-2-medium | base | 1442 | 99.445 | 0 | 2.1052 | 6 | 2 | 4.6639 | 0.03054 | 0.01049 |
| can-2-medium | sample | 1442 | 99.029 | 0 | 2.5984 | 6 | 4 | 5.5565 | 0.03041 | 0.009053 |
| can-2-medium | surface | 1442 | 99.168 | 0 | 2.432 | 6 | 2 | 5.254 | 0.03045 | 0.008417 |
| can-2-medium | plane | 1442 | 99.307 | 0 | 2.4234 | 6 | 2 | 5.2388 | 0.03045 | 0.008449 |
| can-2-medium | smooth | 1442 | 99.168 | 0 | 2.3569 | 6 | 2 | 5.146 | 0.0305 | 0.008373 |
| disk-1.5-medium | base | 1446 | 100.000 | 0 | 0.96198 | 2 | 0 | 0.80697 | 0.01661 | 0.00538 |
| disk-1.5-medium | sample | 1446 | 100.000 | 0 | 0.9558 | 2 | 0 | 0.77672 | 0.01662 | 0.005318 |
| disk-1.5-medium | surface | 1446 | 100.000 | 0 | 0.95463 | 2 | 0 | 0.77733 | 0.01662 | 0.005309 |
| disk-1.5-medium | plane | 1446 | 100.000 | 0 | 0.95457 | 2 | 0 | 0.7773 | 0.01662 | 0.005308 |
| disk-1.5-medium | smooth | 1446 | 100.000 | 0 | 0.75747 | 2 | 0 | 0.67548 | 0.01663 | 0.004419 |
| disk-3-medium | base | 1444 | 99.584 | 0 | 1.6303 | 4 | 0 | 1.5246 | 0.02211 | 0.008173 |
| disk-3-medium | sample | 1444 | 99.446 | 0 | 1.6062 | 4 | 0 | 1.5364 | 0.02204 | 0.008302 |
| disk-3-medium | surface | 1444 | 99.446 | 0 | 1.6104 | 4 | 0 | 1.5485 | 0.02204 | 0.00831 |
| disk-3-medium | plane | 1444 | 99.446 | 0 | 1.6103 | 4 | 0 | 1.5484 | 0.02204 | 0.00831 |
| disk-3-medium | smooth | 1444 | 99.723 | 0 | 1.2345 | 4 | 0 | 0.8846 | 0.0221 | 0.007882 |
| spindle-1-medium | base | 1430 | 95.944 | 0 | 2.4703 | 18 | 2 | 5.8991 | 0.06346 | 0.02379 |
| spindle-1-medium | sample | 1430 | 99.091 | 0 | 2.0153 | 18 | 5 | 8.6636 | 0.06437 | 0.01553 |
| spindle-1-medium | surface | 1430 | 99.091 | 0 | 2.0592 | 18 | 4 | 11.097 | 0.06441 | 0.01545 |
| spindle-1-medium | plane | 1430 | 98.951 | 0 | 2.0726 | 18 | 4 | 10.71 | 0.06446 | 0.01565 |
| spindle-1-medium | smooth | 1430 | 99.021 | 0 | 2.0617 | 18 | 5 | 8.6415 | 0.06441 | 0.01516 |
| fin-1.7-medium | base | 133 | 98.496 | 0 | 1.1173 | 13 | 2 | 3.9385 | 2.164e-18 | 0.003603 |
| fin-1.7-medium | sample | 133 | 98.496 | 0 | 1.2081 | 13 | 2 | 4.023 | 8.248e-18 | 0.003659 |
| fin-1.7-medium | surface | 133 | 98.496 | 0 | 1.2151 | 13 | 2 | 4.0358 | 1.018e-17 | 0.003674 |
| fin-1.7-medium | plane | 133 | 98.496 | 0 | 1.2151 | 13 | 2 | 4.0355 | 1.01e-17 | 0.003674 |
| fin-1.7-medium | smooth | 133 | 100.000 | 0 | 0.69131 | 13 | 0 | 2.9954 | 2.293e-18 | 0.002642 |
| duct-2.4-medium | base | 146 | 99.315 | 0 | 1.0366 | 0 | 0 | 0 | 1.358e-17 | 0.01819 |
| duct-2.4-medium | sample | 146 | 98.630 | 0 | 2.2808 | 0 | 0 | 0 | 2.031e-17 | 0.02042 |
| duct-2.4-medium | surface | 146 | 98.630 | 0 | 2.2326 | 0 | 0 | 0 | 1.67e-17 | 0.02049 |
| duct-2.4-medium | plane | 146 | 98.630 | 0 | 2.2255 | 0 | 0 | 0 | 1.836e-08 | 0.02028 |
| duct-2.4-medium | smooth | 146 | 99.315 | 0 | 2.3145 | 0 | 0 | 0 | 1.532e-17 | 0.02384 |
| ball-1-large | base | 1448 | 100.000 | 0 | 0.026319 | 0 | 0 | 0 | 6.05e-06 | 0.003312 |
| ball-1-large | sample | 1448 | 100.000 | 0 | 0.026124 | 0 | 0 | 0 | 5.272e-06 | 0.00328 |
| ball-1-large | surface | 1448 | 100.000 | 0 | 0.02603 | 0 | 0 | 0 | 4.63e-06 | 0.003265 |
| ball-1-large | plane | 1448 | 100.000 | 0 | 0.026045 | 0 | 0 | 0 | 4.665e-06 | 0.003267 |
| ball-1-large | smooth | 1448 | 100.000 | 0 | 0.00062402 | 0 | 0 | 0 | 1.537e-06 | 0.0001424 |
| ball-1.3091-large | base | 1448 | 100.000 | 0 | 0.031318 | 0 | 0 | 0 | 1.51e-05 | 0.005539 |
| ball-1.3091-large | sample | 1448 | 100.000 | 0 | 0.030751 | 0 | 0 | 0 | 1.3e-05 | 0.005482 |
| ball-1.3091-large | surface | 1448 | 100.000 | 0 | 0.03121 | 0 | 0 | 0 | 1.359e-05 | 0.005482 |
| ball-1.3091-large | plane | 1448 | 100.000 | 0 | 0.031248 | 0 | 0 | 0 | 1.367e-05 | 0.005486 |
| ball-1.3091-large | smooth | 1448 | 100.000 | 0 | 0.0037308 | 0 | 0 | 0 | 3.936e-06 | 0.000442 |
| ball-2-large | base | 1448 | 100.000 | 0 | 0.018152 | 0 | 0 | 0 | 1.888e-05 | 0.01121 |
| ball-2-large | sample | 1448 | 100.000 | 0 | 0.01664 | 0 | 0 | 0 | 1.459e-05 | 0.0111 |
| ball-2-large | surface | 1448 | 100.000 | 0 | 0.016137 | 0 | 0 | 0 | 1.634e-05 | 0.01123 |
| ball-2-large | plane | 1448 | 100.000 | 0 | 0.01614 | 0 | 0 | 0 | 1.642e-05 | 0.01124 |
| ball-2-large | smooth | 1448 | 100.000 | 0 | 0.0081862 | 0 | 0 | 0 | 9.571e-06 | 0.000984 |
| ball-3-large | base | 1448 | 100.000 | 0 | 0.041987 | 0 | 0 | 0 | 2.968e-05 | 0.01009 |
| ball-3-large | sample | 1448 | 100.000 | 0 | 0.054999 | 0 | 0 | 0 | 5.151e-05 | 0.01118 |
| ball-3-large | surface | 1448 | 100.000 | 0 | 0.057809 | 0 | 0 | 0 | 5.038e-05 | 0.01166 |
| ball-3-large | plane | 1448 | 100.000 | 0 | 0.05782 | 0 | 0 | 0 | 5.026e-05 | 0.01166 |
| ball-3-large | smooth | 1448 | 100.000 | 0 | 0.022786 | 0 | 0 | 0 | 4.885e-05 | 0.002859 |
| can-0.75-large | base | 1448 | 100.000 | 0 | 0.059542 | 0 | 0 | 0 | 0.03096 | 0.004067 |
| can-0.75-large | sample | 1448 | 100.000 | 0 | 0.064175 | 0 | 0 | 0 | 0.03095 | 0.004205 |
| can-0.75-large | surface | 1448 | 100.000 | 0 | 0.064103 | 0 | 0 | 0 | 0.03096 | 0.004056 |
| can-0.75-large | plane | 1448 | 100.000 | 0 | 0.064149 | 0 | 0 | 0 | 0.03096 | 0.004061 |
| can-0.75-large | smooth | 1448 | 100.000 | 0 | 0.048451 | 0 | 0 | 0 | 0.03101 | 0.001585 |
| can-1.5-large | base | 1442 | 100.000 | 0 | 0.51458 | 6 | 0 | 2.3941 | 0.03234 | 0.00517 |
| can-1.5-large | sample | 1442 | 100.000 | 0 | 0.50629 | 6 | 0 | 2.6965 | 0.0323 | 0.00594 |
| can-1.5-large | surface | 1442 | 100.000 | 0 | 0.50204 | 6 | 0 | 2.5107 | 0.0323 | 0.005688 |
| can-1.5-large | plane | 1442 | 100.000 | 0 | 0.50158 | 6 | 0 | 2.5047 | 0.0323 | 0.005689 |
| can-1.5-large | smooth | 1442 | 100.000 | 0 | 0.516 | 6 | 0 | 2.0884 | 0.03233 | 0.00434 |
| can-2-large | base | 1442 | 99.861 | 0 | 1.2247 | 6 | 0 | 2.7405 | 0.03052 | 0.007979 |
| can-2-large | sample | 1442 | 99.723 | 0 | 1.0889 | 6 | 0 | 2.4726 | 0.03056 | 0.008306 |
| can-2-large | surface | 1442 | 99.861 | 0 | 1.1426 | 6 | 0 | 2.6175 | 0.03058 | 0.008005 |
| can-2-large | plane | 1442 | 99.861 | 0 | 1.1428 | 6 | 0 | 2.618 | 0.03058 | 0.008011 |
| can-2-large | smooth | 1442 | 99.723 | 0 | 1.0965 | 6 | 0 | 2.5149 | 0.03064 | 0.004782 |
| disk-1.5-large | base | 1446 | 100.000 | 0 | 0.30859 | 2 | 0 | 0.15087 | 0.01637 | 0.002733 |
| disk-1.5-large | sample | 1446 | 100.000 | 0 | 0.29931 | 2 | 0 | 0.15017 | 0.01638 | 0.002728 |
| disk-1.5-large | surface | 1446 | 100.000 | 0 | 0.29737 | 2 | 0 | 0.14931 | 0.01638 | 0.002719 |
| disk-1.5-large | plane | 1446 | 100.000 | 0 | 0.2973 | 2 | 0 | 0.14927 | 0.01638 | 0.002719 |
| disk-1.5-large | smooth | 1446 | 100.000 | 0 | 0.12131 | 2 | 0 | 0.049612 | 0.01639 | 0.00165 |
| disk-3-large | base | 1444 | 100.000 | 0 | 0.95227 | 4 | 0 | 1.2018 | 0.02242 | 0.003834 |
| disk-3-large | sample | 1444 | 100.000 | 0 | 0.96339 | 4 | 0 | 1.1789 | 0.02239 | 0.003864 |
| disk-3-large | surface | 1444 | 100.000 | 0 | 0.95993 | 4 | 0 | 1.1757 | 0.02239 | 0.003864 |
| disk-3-large | plane | 1444 | 100.000 | 0 | 0.95982 | 4 | 0 | 1.1755 | 0.02239 | 0.003864 |
| disk-3-large | smooth | 1444 | 100.000 | 0 | 0.53171 | 4 | 0 | 0.46092 | 0.02241 | 0.003306 |
| spindle-1-large | base | 1430 | 100.000 | 0 | 0.75896 | 18 | 2 | 4.3366 | 0.0643 | 0.005621 |
| spindle-1-large | sample | 1430 | 100.000 | 0 | 0.84832 | 18 | 2 | 5.5767 | 0.06416 | 0.006632 |
| spindle-1-large | surface | 1430 | 100.000 | 0 | 0.83126 | 18 | 2 | 6.6318 | 0.06419 | 0.006686 |
| spindle-1-large | plane | 1430 | 100.000 | 0 | 0.80306 | 18 | 2 | 6.1511 | 0.06423 | 0.006477 |
| spindle-1-large | smooth | 1430 | 100.000 | 0 | 0.84929 | 18 | 2 | 6.5754 | 0.06417 | 0.006568 |
| fin-1.7-large | base | 133 | 100.000 | 0 | 0.74604 | 13 | 0 | 2.9812 | 1.365e-18 | 0.002535 |
| fin-1.7-large | sample | 133 | 100.000 | 0 | 0.74597 | 13 | 0 | 2.9811 | 8.387e-18 | 0.002535 |
| fin-1.7-large | surface | 133 | 100.000 | 0 | 0.74597 | 13 | 0 | 2.9811 | 7.605e-18 | 0.002535 |
| fin-1.7-large | plane | 133 | 100.000 | 0 | 0.74597 | 13 | 0 | 2.9811 | 7.604e-18 | 0.002535 |
| fin-1.7-large | smooth | 133 | 100.000 | 0 | 0.32644 | 13 | 0 | 1.874 | 1.534e-18 | 0.001605 |
| duct-2.4-large | base | 146 | 100.000 | 0 | 0.85977 | 0 | 0 | 0 | 1.408e-17 | 0.01055 |
| duct-2.4-large | sample | 146 | 99.315 | 0 | 1.0627 | 0 | 0 | 0 | 1.972e-17 | 0.01056 |
| duct-2.4-large | surface | 146 | 99.315 | 0 | 1.0053 | 0 | 0 | 0 | 1.826e-17 | 0.01056 |
| duct-2.4-large | plane | 146 | 99.315 | 0 | 1.0043 | 0 | 0 | 0 | 3.129e-08 | 0.01059 |
| duct-2.4-large | smooth | 146 | 99.315 | 0 | 1.0739 | 0 | 0 | 0 | 1.593e-17 | 0.0118 |

## Repeat from tools/FULL_WAVE

Use the reference checkout and GHOST to generate the control fields.

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python orchestration/checks/full_wave/bodies.py ../.. scratch/fixtures
for q in fin duct; do python -m checks.ghost_compare "$q" --prepare || exit; done
(
  nice -n 19 python -m checks.shape_cases ball 1 small || exit
  nice -n 19 python -m checks.shape_cases ball 1.3091 small || exit
  nice -n 19 python -m checks.shape_cases ball 2 small || exit
  nice -n 19 python -m checks.shape_cases ball 3 small || exit
  nice -n 19 python -m checks.shape_cases can 0.75 small || exit
  nice -n 19 python -m checks.shape_cases can 1.5 small || exit
  nice -n 19 python -m checks.shape_cases can 2 small || exit
  nice -n 19 python -m checks.shape_cases disk 1.5 small || exit
  nice -n 19 python -m checks.shape_cases disk 3 small || exit
  nice -n 19 python -m checks.shape_cases spindle 1 small || exit
  nice -n 19 python -m checks.shape_cases fin 1.7 small || exit
  nice -n 19 python -m checks.shape_cases duct 2.4 small || exit
) >results/shape_small.jsonl
(
  nice -n 19 python -m checks.shape_cases ball 1 medium || exit
  nice -n 19 python -m checks.shape_cases ball 1.3091 medium || exit
  nice -n 19 python -m checks.shape_cases ball 2 medium || exit
  nice -n 19 python -m checks.shape_cases ball 3 medium || exit
  nice -n 19 python -m checks.shape_cases can 0.75 medium || exit
  nice -n 19 python -m checks.shape_cases can 1.5 medium || exit
  nice -n 19 python -m checks.shape_cases can 2 medium || exit
  nice -n 19 python -m checks.shape_cases disk 1.5 medium || exit
  nice -n 19 python -m checks.shape_cases disk 3 medium || exit
  nice -n 19 python -m checks.shape_cases spindle 1 medium || exit
  nice -n 19 python -m checks.shape_cases fin 1.7 medium || exit
  nice -n 19 python -m checks.shape_cases duct 2.4 medium || exit
) >results/shape_medium.jsonl
(
  nice -n 19 python -m checks.shape_cases ball 1 large || exit
  nice -n 19 python -m checks.shape_cases ball 1.3091 large || exit
  nice -n 19 python -m checks.shape_cases ball 2 large || exit
  nice -n 19 python -m checks.shape_cases ball 3 large || exit
  nice -n 19 python -m checks.shape_cases can 0.75 large || exit
  nice -n 19 python -m checks.shape_cases can 1.5 large || exit
  nice -n 19 python -m checks.shape_cases can 2 large || exit
  nice -n 19 python -m checks.shape_cases disk 1.5 large || exit
  nice -n 19 python -m checks.shape_cases disk 3 large || exit
  nice -n 19 python -m checks.shape_cases spindle 1 large || exit
  nice -n 19 python -m checks.shape_cases fin 1.7 large || exit
  nice -n 19 python -m checks.shape_cases duct 2.4 large || exit
) >results/shape_large.jsonl
python -m checks.shape_report --collect results/shape_small.jsonl results/shape_medium.jsonl results/shape_large.jsonl
~~~
