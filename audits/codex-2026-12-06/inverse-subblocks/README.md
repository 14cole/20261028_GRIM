# Independent check of the hierarchical inverse, 6 December 2026

The first-order evidence for a partition-dependent numerical problem extends to cubic meshes. The untilted strip is the most informative comparison. Its quadratic Compressed solve succeeds in the source study and its cubic solve stalls. The worse principal half changes from a scaled condition estimate of 1.46e15 to 1.62e17. The global published condition estimate and a principal-block condition number measure different matrices, in different norms.

## Physical matrix experiment

The product source is main 414bb11. The fixtures and original P2 singular values come from Claude's f2727f0. GitHub Actions run 47632261571 built the initial adaptive mesh directly with coarsening 8, the shipping local discretization and 180 angles. An observer intercepted the first retained hierarchical operator at inverse construction. Each geometry and degree ran independently on hosted Linux using NumPy 2.4.6, SciPy 1.17.1 and four BLAS threads for the numerical diagnostics. The code measured the actual retained coefficient arrays. Solve success or failure in the table is the outcome recorded in Claude's study. These particular runs stop before the factorization.

The table gives estimated 1-norm conditions of principal blocks after applying the production full-operator row/column scales, including block balancing when applicable. We extracted every entry in batches and used pivoted LAPACK GETRF and GECON. No entries were sampled for this measurement. As a separate check, we measured every singular value of the unscaled first quarter.

| Body | Degree | Unknowns | Reported Compressed solve | Left half | Right half | First and last quarters combined |
|---|---:|---:|---|---:|---:|---:|
| Tilted strip, 382 GHz | 2 | 9,704 | Stalled | 2.54e17 | 4.19e17 | 1.10e17 |
| Tilted strip, 382 GHz | 3 | 14,556 | Stalled | 6.67e17 | 2.95e17 | 1.45e17 |
| Untilted strip, 382 GHz | 2 | 9,704 | Succeeded | 1.34e15 | 1.46e15 | 8.30e12 |
| Untilted strip, 382 GHz | 3 | 14,556 | Stalled | 1.62e17 | 5.45e16 | 1.36e13 |
| Chevron, 410 GHz | 2 | 9,648 | Succeeded | 5.93e11 | 9.00e9 | 2.97e14 |
| Chevron, 410 GHz | 3 | 14,472 | Succeeded | 1.59e10 | 2.59e9 | 9.93e14 |
| Lossy magneto-dielectric pentagon, 100 GHz | 2 | 9,536 | Succeeded | 9.02e11 | 6.08e10 | 6.54e8 |
| Lossy magneto-dielectric pentagon, 100 GHz | 3 | 14,304 | Succeeded | 1.46e12 | 8.15e11 | 8.64e8 |

The material fixture has five straight edges. Its vertices match the PEC pentagon in Claude’s investigation, and its homogeneous relative permittivity and permeability are 4 − 0.2i and 1.5 − 0.1i.

Unscaled P2 first-quarter SVD conditions were 4.94e14 (Claude 5.02e14) for the tilted strip, 1.796e11 for the untilted strip, 2.508e7 for the chevron and 3.633e12 for the dielectric. The latter three match the original values to the digits shown. Estimates at or beyond reciprocal machine precision identify severe sensitivity and have little precise numerical meaning. Subtle changes in the retained values affect the smallest singular values appreciably at that scale. The source study's whole-body figures are equilibrated 1-norm estimates. Its tabulated principal-block figures are unscaled 2-norm SVD conditions.

Combining the first and last quarters of the **same** ordering improves the untilted strip's cubic child by four orders of magnitude compared with the worse original child. It damages the working cubic chevron by nearly five orders of magnitude. We measured one alternative child, with the existing operator held fixed. A complete inverse would also need its complementary child, all lower splits, off-diagonal compression, a stable update and a full field test.

## What the production algorithm requires

HMatrixSystem checks that its permutation equals the retained operator's order. hmatrix_build.build halves that order, factors each child, applies those inverses to off-diagonal low-rank factors and factors the small Woodbury correction. Thus a pivot available in the other half of a well-conditioned global system can be unavailable to the child. The raw singular values were calculated at the right indices. The published global condition estimate uses equilibration, and a high condition estimate for one child alone cannot identify the direction or size of the error propagated by the Woodbury update.

A four-by-four algebraic example in witness.py makes this distinction explicit. The matrix has diagonal 1e-15 I and identity off-diagonal links. Its global 2-norm condition is approximately 1. The original two-by-two child is also condition 1, yet its inverse norm is 1e15. The two-block Woodbury evaluation loses 19.2% relative solution accuracy through cancellation. Pairing coupled unknowns across the original split, or pivoting globally, resolves this witness to roundoff. It is an illustration of a mechanism, independent of the physical study. A next discriminating measurement would track child inverse amplification in the actual off-diagonal factor directions and the backward error of the final update.

## Early rejection

The production CompressedFactor._refine loop recovers an independent well-conditioned algebraic case whose errors are 1.26e-2 immediately after applying the approximate inverse and 4.07e-4 after the first correction. Nine corrections take it to 5.89e-16 backward error and 1.54e-15 relative solution error, with zero GMRES columns. A fixed 1e-4 rejection at either of the first two points would discard that solution. This example uses a constructed imperfect inverse. A physical counterexample requires a complete geometry solve. An early exit should be tested on the observed contraction, trial upgrade and fallback with all accuracy gates enforced.

## Reproduce

From the research branch's repository root with the solver's Linux dependencies and threadpoolctl installed:

```sh
d=audits/codex-2026-12-06/inverse-subblocks
PYTHONPATH=tools/GHOST OPENBLAS_NUM_THREADS=4 python "$d/check.py" "$d/inputs/strip_0.geo" 382 3 /tmp/strip_0-3.json
PYTHONPATH=tools/GHOST python "$d/witness.py"
python "$d/summarize.py"
```

The workflow file gives every frequency and command. The results folder contains the raw estimates, largest and smallest quarter singular values, exact sizes, host, software versions, peak process RSS and per-block timings. These run costs include diagnostic dense allocations. They do not price a production solve. Only the first retained operator at each degree was examined. We did not factor the alternative physical split or rerun this measurement on Windows, macOS or a physical 32 GB desktop.
