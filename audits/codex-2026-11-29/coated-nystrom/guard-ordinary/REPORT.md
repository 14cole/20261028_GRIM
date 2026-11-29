# Cost of applying the resonance guard to ordinary lossy coatings

The 27 added field equations preserved the 1e−3 complex-field target on both previously selected moderate meshes. With the same independent physical and boundary checks charged to both methods, augmentation increased final-mesh compute-and-write time from 1.405 to 1.705 seconds on the asymmetric shape and from 2.634 to 3.259 seconds on the 0.8 mm-gap shape. Peak process RSS rose by 16.7 and 37.2 MiB, respectively. The raw fields include both polarizations at all 180 angles.

| Shape and route | Unknowns / channel | Through solves and far fields | Including independent Green checks | Including shifted boundary checks and field write | Whole process wall | Peak process RSS |
|---|---:|---:|---:|---:|---:|---:|
| Asymmetric, ordinary LU | 672 | 0.568 s | 0.915 s | 1.405 s | 2.452 s | 113.4 MiB |
| Asymmetric, augmented QR | 672 | 0.831 s | 1.191 s | 1.705 s | 2.680 s | 130.2 MiB |
| 0.8 mm gap, ordinary LU | 1,008 | 1.166 s | 1.694 s | 2.634 s | 3.554 s | 147.8 MiB |
| 0.8 mm gap, augmented QR | 1,008 | 1.739 s | 2.257 s | 3.259 s | 4.171 s | 185.0 MiB |

Each entry is a median of two fresh, single-threaded processes. On each shape, execution order was LU, QR, QR, LU. Whole-process wall was measured by the parent around launch and exit, including Python and SciPy startup. The cumulative kernel timers start at input load. Both routes include field projection, the ordinary equation residual and a condition estimate. Ordinary uses LU on the original matrix and LAPACK's one-norm estimate. QR normalizes the columns of the rectangular matrix, pivots them, estimates the triangular factor's condition, and applies its Householder reflectors to all right-hand sides. The condition estimates describe different matrices. BLAS threading and CPU affinity were identical for all runs.

We used the two actual shapes and the final Gauss order 6 meshes selected by the frozen 1e−3 prototype at 2.5 GHz. Corner grading depth was 2 for the asymmetric shape and 3 for the gap. Source geometry, material, incidence directions, boundary operator quadrature and angle count were held fixed. Each repetition read the fixture and the frozen mesh choice. The two-channel results from the ordinary solves agreed with those from the original mesh selector to 1.7e−15 of peak. The full mesh search, rejected levels and production .geo/.grim file adapters are outside these fixed-mesh measurements. These times cannot establish the cost or competitiveness of an entire guarded automatic job.

## Fields and physical checks

Both routes used the same holdouts. The added equations used eight core probes, six annular probes and five external probes, producing 27 independent air/shell equations. The physical check used the different seed and disjoint 17/13/11 points from the resonance study. A second check applied all boundary integral equations between collocation nodes on every literal panel. All sets fit on both fixtures. Both shapes require 2.337 mm clearance from each interface under this probe policy. Consequently the annular points fit in the broader coating and cannot lie inside the 0.8 mm constriction. The displaced-boundary check still includes both nearby edges. The experiment does not establish the sufficiency of this placement for arbitrarily thin or entirely narrow shells.

The numbers below are the larger complex-field discrepancies against the two independent GHOST references, P1 at subdivision 128 and P2 at subdivision 32. The metric is the maximum angular complex discrepancy divided by the reference channel's peak magnitude.

| Shape | Ordinary TE / TM | Augmented TE / TM | Largest augmentation-induced field change from original selector |
|---|---:|---:|---:|
| Asymmetric | 7.91e−5 / 1.29e−4 | 7.88e−5 / 1.29e−4 | 1.78e−6 |
| 0.8 mm gap | 2.36e−5 / 2.37e−5 | 2.35e−5 / 2.37e−5 | 4.39e−7 |

The maximum withheld Green-identity discrepancy after augmentation was 6.42e−6 on the asymmetric geometry and 2.24e−6 on the gap geometry, in units of incident amplitude. Maximum shifted-boundary discrepancies were 0.00208 and 0.00113. The largest original square-system relative residual of the augmented solutions was 9.63e−7 and 1.75e−7, respectively. The unmodified selector's 1e−10 collocation residual threshold would reject these approximations despite their independently verified far fields. A release acceptance criterion still needs qualification.

## Reproduction

From this directory, use a fresh destination in the shared experiment tree.

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  taskset -c 2 python collect.py rerun
OPENBLAS_NUM_THREADS=1 python verify.py rerun
```

The eight fresh-process records, stage peak RSS and complete angle arrays are in runs/. Its summary.json adds whole-process time, both independent reference comparisons and the comparison to the frozen selector. The two repeats of each case/route produced bit-identical complex fields. All 32 saved reference comparisons were verified, and the explicit pivoted QR solve agreed with SciPy GELSY to 7.9e−16 on an independent complex multiple-RHS control. No production code or selector was changed.
