# Multipole iteration on complete current systems

Linux x64, AMD EPYC 9V74 80-Core Processor, one thread per worker on a shared four-core host. Some rows overlap one another, other tests or a large sweep. Each method uses a fresh process. Times start after preparing the common mesh and cover the incident fields, matrix or multipole operators, factors, solves and radiation. CPU s is the process time for those stages. MiB is process peak RSS, including imports, mesh preparation and error checks. The geometry and the criterion for a successful solve are held fixed for each timing comparison.

The order is the largest Legendre degree. Planes uses a single level of the fast multipole method with direct near interactions. Direct uses the same block GMRES iteration with the entire integrated matrix. Both precondition on the right with independent pivoted LU solves on the diagonal groups, except for the near factor experiment below. Dense is the full LU control. No run uses a symmetry reduction. Block size counts incident columns, with two per direction. Iterations are the maximum needed by any batch. Each solve uses a relative column residual of 1e−7 and a limit of 32 block steps. A failure retains the final iterate only for scoring in the experiment. It cannot be used as a production field.

Split samples at 40 dB below the reference peak and compare all four polarized fields. ΔA is the largest relative error of the translated matrix on four independent random right sides, compared with the dense matrix. The two dB columns compare to the direct LU fields. Residual uses the actual operator used by GMRES and can therefore miss translation errors. Time and memory comparisons at equal accuracy require the solver to have converged and the dB target to have passed.

## Independent spheres

0.56 GHz, 1920 currents, 4 groups. Each of four offset metal spheres is its own group.

| Solver | Order | Looks | Block | Iter. | Success | Near | s | CPU s | MiB | Residual | ΔA | Worst dB | Weaker dB | Max ΔF / peak |
|:---|---:|---:|---:|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| dense | – | 64 | – | 0 | yes | 100.0% | 9.298 | 9.312 | 190.2 | 2.79e-15 | 0 | 0 | 0 | 0 |
| direct | – | 64 | 8 | 5 | yes | 100.0% | 16.516 | 16.450 | 147.7 | 6.1e-08 | 0 | 2.428e-06 | 3.651e-05 | 7.486e-09 |
| planes | 4 | 64 | 8 | 5 | yes | 25.0% | 7.936 | 7.944 | 105.5 | 6.39e-08 | 0.00013 | 0.000956 | 0.02325 | 9.395e-06 |
| planes | 7 | 64 | 8 | 5 | yes | 25.0% | 9.294 | 9.319 | 116.7 | 6.1e-08 | 3.68e-06 | 4.035e-06 | 0.0001063 | 1.566e-08 |
| planes | 10 | 64 | 8 | 5 | yes | 25.0% | 10.951 | 10.980 | 129.0 | 6.1e-08 | 1.94e-07 | 2.436e-06 | 3.609e-05 | 7.499e-09 |
| dense | – | 1 | – | 0 | yes | 100.0% | 10.826 | 10.901 | 170.7 | 3.12e-15 | 0 | 0 | 0 | 0 |
| direct | – | 1 | 2 | 8 | yes | 100.0% | 11.256 | 11.359 | 139.8 | 2.32e-08 | 0 | 1.693e-07 | 0 | 1.041e-08 |
| planes | 4 | 1 | 2 | 8 | yes | 25.0% | 7.240 | 7.279 | 91.6 | 2.32e-08 | 0.00013 | 0.0001885 | 0 | 2.091e-05 |
| planes | 7 | 1 | 2 | 8 | yes | 25.0% | 7.781 | 7.925 | 104.3 | 2.32e-08 | 3.68e-06 | 4.846e-07 | 0 | 6.13e-08 |
| planes | 10 | 1 | 2 | 8 | yes | 25.0% | 8.779 | 8.791 | 115.5 | 2.32e-08 | 1.94e-07 | 1.671e-07 | 0 | 1.053e-08 |
| planes | 10 | 64 | 2 | 8 | yes | 25.0% | 15.814 | 15.831 | 126.9 | 9.9e-08 | 1.94e-07 | 4.429e-06 | 0.0002858 | 3.221e-08 |
| planes | 10 | 64 | 16 | 4 | yes | 25.0% | 8.885 | 8.900 | 133.5 | 3.47e-08 | 1.94e-07 | 1.171e-06 | 6.079e-05 | 4.384e-09 |

### Independent series check

Raising the vector spherical harmonic degree from 7 to 9 changed the peak-normalized complex field by at most 1.17e-12. Both controls together used 3.38 s and 121.4 MiB. The finer one supplies the following reference, independently of triangle meshes.

| Solver | Order | Looks | Block | Within 1 dB | Worst dB | Weaker dB | Max ΔF / peak |
|:---|---:|---:|---:|---:|---:|---:|---:|
| dense | – | 64 | – | 100.0% | 0.9541 | 0.7965 | 0.02389 |
| direct | – | 64 | 8 | 100.0% | 0.9541 | 0.7965 | 0.02389 |
| planes | 4 | 64 | 8 | 100.0% | 0.9532 | 0.8197 | 0.02389 |
| planes | 7 | 64 | 8 | 100.0% | 0.9541 | 0.7966 | 0.02389 |
| planes | 10 | 64 | 8 | 100.0% | 0.9541 | 0.7965 | 0.02389 |
| dense | – | 1 | – | 100.0% | 0.5348 | 0 | 0.06149 |
| direct | – | 1 | 2 | 100.0% | 0.5348 | 0 | 0.06149 |
| planes | 4 | 1 | 2 | 100.0% | 0.5346 | 0 | 0.06147 |
| planes | 7 | 1 | 2 | 100.0% | 0.5348 | 0 | 0.06149 |
| planes | 10 | 1 | 2 | 100.0% | 0.5348 | 0 | 0.06149 |
| planes | 10 | 64 | 2 | 100.0% | 0.9541 | 0.7968 | 0.02389 |
| planes | 10 | 64 | 16 | 100.0% | 0.9541 | 0.7965 | 0.02389 |

## Connected finned body

1 GHz, 2892 currents, 12 groups. The 100 inch assembly rocket is cut into axial bins. The group bound includes both supporting triangles of every edge assigned to that bin.

| Solver | Order | Looks | Block | Iter. | Success | Near | s | CPU s | MiB | Residual | ΔA | Worst dB | Weaker dB | Max ΔF / peak |
|:---|---:|---:|---:|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| dense | – | 64 | – | 0 | yes | 100.0% | 10.098 | 10.111 | 350.4 | 3.48e-15 | 0 | 0 | 0 | 0 |
| direct | – | 64 | 8 | 32 | no | 100.0% | 38.958 | 38.878 | 259.4 | 0.0673 | 0 | 6.206 | 253.2 | 0.03205 |
| planes | 10 | 64 | 8 | 32 | no | 56.9% | 50.173 | 44.539 | 247.6 | 0.0672 | 0.00168 | 6.144 | 252.6 | 0.03232 |
| planes | 16 | 64 | 8 | 32 | no | 56.9% | 98.619 | 77.376 | 310.4 | 0.0673 | 0.000151 | 6.222 | 253.2 | 0.03204 |
| planes | 22 | 64 | 8 | 32 | no | 56.9% | 136.347 | 106.895 | 398.1 | 0.0673 | 0.00015 | 6.223 | 253.2 | 0.03204 |
| dense | – | 1 | – | 0 | yes | 100.0% | 15.296 | 11.822 | 325.5 | 2.67e-15 | 0 | 0 | 0 | 0 |
| direct | – | 1 | 2 | 32 | no | 100.0% | 12.851 | 10.915 | 221.7 | 0.0924 | 0 | 2.359 | 0 | 0.14 |
| planes | 10 | 1 | 2 | 32 | no | 56.9% | 14.460 | 11.826 | 201.9 | 0.0925 | 0.00168 | 2.421 | 0 | 0.139 |
| planes | 16 | 1 | 2 | 32 | no | 56.9% | 16.395 | 13.812 | 263.5 | 0.0924 | 0.000151 | 2.362 | 0 | 0.1399 |
| planes | 22 | 1 | 2 | 32 | no | 56.9% | 21.416 | 18.351 | 350.0 | 0.0924 | 0.00015 | 2.362 | 0 | 0.1399 |

The connected comparison has no independent truth. The relative solver error alone cannot establish overall accuracy. The long cut includes an equatorial incidence at 283.27936°. Symmetry forces both cross channels to zero there. Ratios in the weaker column include those numerical nulls. Check the complex column too.

## Connected body with near factor

Here the right preconditioner includes every directly interacting group pair in the plane-wave decomposition. Apply block Gaussian elimination, pivot in each diagonal block and retain fill. The Direct control applies the same preconditioner to the full operator. Near is the fraction of entries integrated directly, including the preconditioner blocks.

1 GHz, 2892 currents, 12 groups. The 100 inch assembly rocket is cut into axial bins. The group bound includes both supporting triangles of every edge assigned to that bin.

| Solver | Order | Looks | Block | Iter. | Success | Near | s | CPU s | MiB | Residual | ΔA | Worst dB | Weaker dB | Max ΔF / peak |
|:---|---:|---:|---:|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| direct | – | 1 | 2 | 9 | yes | 100.0% | 11.739 | 9.760 | 325.8 | 2.81e-08 | 0 | 5.491e-07 | 0 | 6.118e-08 |
| planes | 10 | 1 | 2 | 9 | yes | 56.9% | 14.569 | 10.101 | 241.6 | 2.46e-08 | 0.00168 | 0.03687 | 0 | 0.004652 |
| planes | 16 | 1 | 2 | 9 | yes | 56.9% | 22.049 | 15.645 | 301.0 | 2.81e-08 | 0.000151 | 0.005786 | 0 | 0.0003285 |
| planes | 22 | 1 | 2 | 9 | yes | 56.9% | 20.389 | 15.186 | 387.9 | 2.81e-08 | 0.00015 | 0.005625 | 0 | 0.0003257 |
| direct | – | 64 | 8 | 8 | yes | 100.0% | 29.881 | 23.927 | 337.8 | 8.64e-08 | 0 | 9.544e-06 | 143 | 1.859e-08 |
| planes | 10 | 64 | 8 | 7 | yes | 56.9% | 25.471 | 20.249 | 267.4 | 9.37e-08 | 0.00168 | 1.618 | 139.6 | 0.01139 |
| planes | 16 | 64 | 8 | 8 | yes | 56.9% | 18.309 | 18.023 | 330.5 | 8.56e-08 | 0.000151 | 0.08414 | 142.7 | 0.000383 |
| planes | 22 | 64 | 8 | 8 | yes | 56.9% | 29.877 | 27.614 | 416.2 | 8.56e-08 | 0.00015 | 0.08436 | 142.7 | 0.0003747 |

The connected comparison has no independent truth. The relative solver error alone cannot establish overall accuracy. The long cut includes an equatorial incidence at 283.27936°. Symmetry forces both cross channels to zero there. Ratios in the weaker column include those numerical nulls. Check the complex column too.

## Repeat

    python -m checks.fmm_suite
    python -m checks.fmm_report
