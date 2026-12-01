# What the unused exact condition estimate costs

Claude's research solver forms a dense condition number separately for TE and TM after solving at each mesh level. The three-material junction at 3 GHz reaches levels (6,6) and (8,10) at the 0.1% target, so it pays for four exact 1-norm estimates, on systems of size 1,764 twice and 3,760 twice. The decision uses its exterior resonance guard and the complex-field change. It never reads these four estimates. The output metadata records only the last channel's estimate at each level.

## Controlled fresh comparison

The experiment invokes the original job.py on the original input, with the same 180 angles, guard SVD, quadrature, dense equations, decision rule, intermediate fields and export. In the diagnostic-omission variant the wrapper substitutes an explicit sentinel only when Problem.solve requests cond(A,1). Every publication, selected level, panel count, unknown count, guard value, per-channel change and every complex sample at each level matched the current original process bit for bit. The matched candidate had **6.49e-09 TE / 1.32e-08 TM** discrepancy from the archived fixed P3 reference. The fresh Automatic field had 3.24e-05 / 2.01e-05 discrepancy. The fixed P3 and Automatic controls use the shipping solver at main 394f782 and the exact same geometry.

| Complete fresh workflow | Two wall times (s) | Median wall (s) | Median peak tree RSS (MiB) |
|---|---:|---:|---:|
| Original two-level ladder with its exact condition numbers | 48.13, 38.14 | 43.14 | 1087 |
| Same two-level ladder omitting only the condition diagnostic | 15.94, 15.16 | 15.55 | 666 |
| Native Automatic with six 1e−3 research limits | 2.46, 2.00 | 2.23 | 118 |
| Native fixed P3 on rule mesh (8 PPW, 12 layers) | 5.76, 6.91 | 6.34 | 299 |

The median of the sums of the four exact-condition call times was **26.08 s**. Omitting those calls reduced complete-job wall time by 64.0% and lowered process-tree peak by about 421 MiB. The ratio after omission was still **6.96×** the wall time of shipping Automatic. The prototype still took **2.45×** the time of a single native fixed P3 solve on the geometry-rule mesh, at comparable observed accuracy. Fixed P3 does not pay for a second mesh or public field-change certificate. The prototype still pays for its guard, assembly and its two field solves at each level.

This corrects how to interpret the original 13–28× wall-time interval. It measures Claude's diagnostic-heavy implementation. A sizable part of that interval can be eliminated on this fixture without affecting numerical decisions. This one-fixture sensitivity still favors native GHOST at both stated levels of work and does not quantify the entire range of geometries or better future formulations. Laid-open research instrumentation can be removed for timing or replaced with a cheaper factor-based estimate if the value is useful. No production code is altered in this test.

## Reproduce

Two fresh processes per method, with the solver trials in exact–omit–omit–exact order and with native controls on either end. Every worker runs on the same Linux CPU at one numerical thread. The outer process samples its child process tree every 10 ms. Launch-to-exit wall time includes imports, adaptive levels, checks and writing the fields. Other experiments on adjacent CPUs can affect the timings. Use a clean results directory for a new series.

```sh
export GRIM_ROOT=/path/to/main-at-394f782
export SURVEY=/path/to/claude/audits/claude-2026-11-30/survey-rebuttal
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
taskset -c 0 python run.py "$SURVEY"
python score.py "$SURVEY"
```

The principal study and sensitivity used different hosts and thread counts. Compare times within each controlled campaign. Windows and a physical 32 GB desktop were not tested.
