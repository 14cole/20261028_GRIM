# How often shipping Compressed actually multiplies the complete operator

The two measured jobs contain too little eligible work to repay the shared-factor conversion. We instrumented the actual production operator and solved 180 monostatic directions, both polarizations, from fresh inputs. The archived 180-column kernel benchmark measures a real operation. Counting its use bounds its effect on the complete job.

| Fixed Compressed job | Measured wall | Full forward calls and RHS widths, by polarization operator | Sum of eligible low-rank far-row time | Per-job upper limit at zero cost |
|---|---:|---|---:|---:|
| 2 GHz stock airfoil, 1,966 unknowns | 9.750 s | Both operators 6 × 2, 3 × 44, 1 × 180 | 0.0787 s | 0.81% |
| 10 GHz unequal coated conductors, 4,416 unknowns | 29.004 s | Operator 0 had 6 × 2 and 3 × 180. Operator 1 had 18 × 2 and 3 × 180. | 0.4496 s | 1.55% |

On the airfoil the sums correspond to **1.80 and 1.80** full 180-column applications. The coated bodies gave **3.07 and 3.20** equivalents. This is a count of columns. Narrow or wide matrix products can have different per-column costs. The first-operator microbenchmark would need about **21.0 and 23.3 repetitions** respectively of its full-width wall-time saving simply to recover its conversion cost. Comparing *measured* costs removes the need to assume linear per-column scaling. On operator 0 the complete eligible far rows took **0.0350 s** on the airfoil, below **0.0976 s** for shared-basis construction and verification alone. On the coated fixture the corresponding figures were **0.193 s** and **0.643 s**. Even a zero-cost operator-0 kernel would fail to repay that conversion on these jobs.

The inverse builder separately applied **296 and 631 restricted submatrices**, totaling 0.155 and 0.953 s. Every request covered a proper subset of rows or columns. These include forward and adjoint range products at widths 8–64. Full original-operator adjoints were all two-column operations. The implemented shared forward kernel accelerates none of these as written. Inverse-factor application, fresh near and far coefficient construction, exact validation rows, ordinary/dense-far rows, order conversion and field projection are distinct operations. Charging only forward low-rank rows gives a tighter limit than charging every call to the complete `matmul` routine.

This trace used CPU 0, one numerical thread and fixed production settings matching the capture study. Individual time counters surround the existing low-rank far-row callbacks in real full forward products; row gathering, kernel arithmetic and accumulation are all included. All full forward and adjoint applications and restricted products were timed and tagged with the caller. Both new quality gates passed. Against the corresponding shipping capture, the 360 complex channel samples on each fixture were bit-identical. The percentages use elapsed time from geometry read through return from numeric solve, including diagnostic instrumentation. Each trace is a single run. Actual desktop worker launch, Automatic mesh search, wider frequency/angle ranges, and general reuse of bases without conversion were outside this check.

Run from this directory with the sibling shared fixtures and their reference output NPZs present. Select an available, unoccupied core in place of 0 where needed.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
taskset -c 0 python run.py "$GRIM_ROOT" airfoil
taskset -c 0 python run.py "$GRIM_ROOT" two_shells
python score.py
```

The raw call logs in results/ include operator size, input and output span sizes, right-hand-side width, transpose mode, caller and elapsed time for every recorded product. The summary groups those records by operator and operation. [Shipping H-matrix products](https://github.com/14cole/20261028_GRIM/blob/394f7826bd80e69c71cd0d749424bcf45331c0be/tools/GHOST/ghost_backend/compressed/hmatrix.py)
