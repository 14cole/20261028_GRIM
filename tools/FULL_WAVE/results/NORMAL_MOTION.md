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


## Gains, new misses and flags

Use the exact sphere or the independent GHOST data for VV and HH. Band begins 40 dB below the joint peak in each run. Count finite responses down to 1e−12 times peak. Saved and new count movements out of or into the set above 3 dB error. Flag the original look if the correction exceeds (1−10^(−1/20)) times its amplitude. Missed counts original errors above 3 dB with no such flag.

| group | body | correction | looks | ≤1 dB | >3 | max dB | saved | new | flags | missed |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| main | pooled | base | 14,723 | 14,345 | 21 | 6.6116 | 0 | 0 | 0 | 21 |
| main | pooled | sample | 14,723 | 14,447 | 18 | 6.8675 | 7 | 4 | 319 | 8 |
| main | pooled | surface | 14,723 | 14,438 | 16 | 6.7823 | 10 | 5 | 344 | 9 |
| main | pooled | plane | 14,723 | 14,438 | 17 | 6.7535 | 9 | 5 | 350 | 9 |
| main | pooled | smooth | 14,723 | 14,458 | 17 | 6.9072 | 9 | 5 | 337 | 9 |
| main | ball | base | 5,792 | 5,792 | 0 | 0.79393 | 0 | 0 | 0 | 0 |
| main | ball | sample | 5,792 | 5,792 | 0 | 0.17287 | 0 | 0 | 6 | 0 |
| main | ball | surface | 5,792 | 5,792 | 0 | 0.16264 | 0 | 0 | 8 | 0 |
| main | ball | plane | 5,792 | 5,792 | 0 | 0.16348 | 0 | 0 | 12 | 0 |
| main | ball | smooth | 5,792 | 5,792 | 0 | 0.13691 | 0 | 0 | 8 | 0 |
| main | can | base | 4,332 | 4,144 | 6 | 3.9694 | 0 | 0 | 0 | 6 |
| main | can | sample | 4,332 | 4,200 | 4 | 5.4422 | 4 | 2 | 242 | 2 |
| main | can | surface | 4,332 | 4,202 | 4 | 5.4825 | 4 | 2 | 264 | 2 |
| main | can | plane | 4,332 | 4,200 | 4 | 5.5847 | 4 | 2 | 266 | 2 |
| main | can | smooth | 4,332 | 4,210 | 4 | 5.2266 | 4 | 2 | 254 | 2 |
| main | disk | base | 2,890 | 2,838 | 0 | 2.1701 | 0 | 0 | 0 | 0 |
| main | disk | sample | 2,890 | 2,836 | 0 | 2.1735 | 0 | 0 | 0 | 0 |
| main | disk | surface | 2,890 | 2,838 | 0 | 2.1334 | 0 | 0 | 0 | 0 |
| main | disk | plane | 2,890 | 2,838 | 0 | 2.1349 | 0 | 0 | 0 | 0 |
| main | disk | smooth | 2,890 | 2,848 | 0 | 1.9694 | 0 | 0 | 0 | 0 |
| main | spindle | base | 1,430 | 1,305 | 12 | 6.6116 | 0 | 0 | 0 | 12 |
| main | spindle | sample | 1,430 | 1,351 | 11 | 6.8675 | 3 | 2 | 69 | 5 |
| main | spindle | surface | 1,430 | 1,338 | 12 | 6.7823 | 3 | 3 | 70 | 6 |
| main | spindle | plane | 1,430 | 1,340 | 13 | 6.7535 | 2 | 3 | 70 | 6 |
| main | spindle | smooth | 1,430 | 1,336 | 12 | 6.9072 | 3 | 3 | 71 | 6 |
| main | fin | base | 133 | 123 | 2 | 3.1315 | 0 | 0 | 0 | 2 |
| main | fin | sample | 133 | 125 | 2 | 3.0782 | 0 | 0 | 2 | 0 |
| main | fin | surface | 133 | 125 | 0 | 2.6469 | 2 | 0 | 2 | 0 |
| main | fin | plane | 133 | 125 | 0 | 2.6394 | 2 | 0 | 2 | 0 |
| main | fin | smooth | 133 | 129 | 0 | 2.0704 | 2 | 0 | 4 | 0 |
| main | duct | base | 146 | 143 | 1 | 3.3579 | 0 | 0 | 0 | 1 |
| main | duct | sample | 146 | 143 | 1 | 3.0808 | 0 | 0 | 0 | 1 |
| main | duct | surface | 146 | 143 | 0 | 2.9892 | 1 | 0 | 0 | 1 |
| main | duct | plane | 146 | 143 | 0 | 2.9686 | 1 | 0 | 0 | 1 |
| main | duct | smooth | 146 | 143 | 1 | 3.1248 | 0 | 0 | 0 | 1 |
| weak | pooled | base | 49 | 17 | 17 | 11.66 | 0 | 0 | 0 | 17 |
| weak | pooled | sample | 49 | 18 | 15 | 10.404 | 2 | 0 | 20 | 6 |
| weak | pooled | surface | 49 | 16 | 16 | 10.501 | 2 | 1 | 20 | 6 |
| weak | pooled | plane | 49 | 16 | 16 | 10.612 | 2 | 1 | 21 | 6 |
| weak | pooled | smooth | 49 | 16 | 16 | 10.523 | 2 | 1 | 27 | 1 |
| weak | can | base | 12 | 0 | 8 | 9.7482 | 0 | 0 | 0 | 8 |
| weak | can | sample | 12 | 0 | 8 | 10.013 | 0 | 0 | 8 | 2 |
| weak | can | surface | 12 | 0 | 8 | 10.405 | 0 | 0 | 8 | 2 |
| weak | can | plane | 12 | 0 | 8 | 10.612 | 0 | 0 | 8 | 2 |
| weak | can | smooth | 12 | 0 | 8 | 8.527 | 0 | 0 | 10 | 0 |
| weak | disk | base | 6 | 2 | 0 | 2.3678 | 0 | 0 | 0 | 0 |
| weak | disk | sample | 6 | 2 | 0 | 2.1489 | 0 | 0 | 0 | 0 |
| weak | disk | surface | 6 | 2 | 0 | 2.2908 | 0 | 0 | 0 | 0 |
| weak | disk | plane | 6 | 2 | 0 | 2.2917 | 0 | 0 | 0 | 0 |
| weak | disk | smooth | 6 | 2 | 0 | 1.5308 | 0 | 0 | 2 | 0 |
| weak | spindle | base | 18 | 9 | 4 | 11.66 | 0 | 0 | 0 | 4 |
| weak | spindle | sample | 18 | 10 | 4 | 10.404 | 0 | 0 | 10 | 1 |
| weak | spindle | surface | 18 | 8 | 5 | 10.501 | 0 | 1 | 8 | 1 |
| weak | spindle | plane | 18 | 8 | 5 | 10.569 | 0 | 1 | 9 | 1 |
| weak | spindle | smooth | 18 | 8 | 5 | 10.523 | 0 | 1 | 8 | 1 |
| weak | fin | base | 13 | 6 | 5 | 6.1241 | 0 | 0 | 0 | 5 |
| weak | fin | sample | 13 | 6 | 3 | 5.7303 | 2 | 0 | 2 | 3 |
| weak | fin | surface | 13 | 6 | 3 | 5.4629 | 2 | 0 | 4 | 3 |
| weak | fin | plane | 13 | 6 | 3 | 5.4551 | 2 | 0 | 4 | 3 |
| weak | fin | smooth | 13 | 6 | 3 | 4.8694 | 2 | 0 | 7 | 0 |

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

## Repeat from tools/FULL_WAVE

Use the reference checkout and GHOST for data generation, then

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
python -m checks.shape_report --collect results/shape_small.jsonl
~~~
