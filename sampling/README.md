# Item 9 — sampling an incorrect far block

For a preexisting additive error in the coefficient map, the chance of a miss depends on **where** the incorrect entries fall in tree order. These probabilities are conditional on the damage. They say nothing about how often a block is wrong, or about a particular released field. Use the identity as an exact reference to isolate the check. Run `python sampling/check.py` from bench.

## General bound

Assume the support is fixed before independent uniform draws. Count only rows R and columns C where a whole probe by itself must reject, even allowing for other numerical noise. For instance a single entry larger than the applicable root-sum-square limit times the norm divided by its trust weight suffices, allowing a margin for baseline residual and rounding. Use an upper bound on the possible norm in this test. Assume the fault affects the forward and adjoint consistently. For a one-sided bug use only the affected direction.

For leaf l let p_l be the fraction of its positions in R. For each of the up to 48 strata S of consecutive **leaves**, the chance of missing is one minus the mean p_l over S. Multiply these terms. If there are fewer than 48 leaves, conditional on missing all those draws, multiply by binom(n-L-|R|,d)/binom(n-L,d), with L leaves and d=min(48,n)-L remaining rows. A zero-probability event stays zero.

For each of the up to 16 strata of **positions**, count starts whose three-column patch intersects C (clip at the last column). Multiply one minus that fraction across strata. Multiply the row and column answers. This is exact for missing those supports in the initial draws and an upper bound on a miss after top-ups and partial probes, under the stated assumptions. The column count after deduplication can be less than 48. See ghost_backend/fmm/integrity.py lines 246–282 and 306–316. Independent repetitions raise a fixed miss probability to a power. Sampling the same bad oracle twice gives no such benefit.

Partial tests use one or more positions per remaining leaf, unions of column sets, and signed sums (lines 326–410). Conditional on a particular sampled term above the mixed rejection threshold after weighting, fix the other signs. At most one of its two signs yields a sum below threshold by the triangle inequality. That gives at least 1/2 detection conditional on such coverage, not independence across coefficients. A dense, detectably wrong translation between active clusters can be much easier to catch than a single bad entry. No positive universal guarantee follows for subthreshold errors or a shared error.

## An exact example including partial probes

Use 144 leaves of 8 positions, 72 leaves on each side, a single all-active medium, both directed translations between halves, all within-half interactions near, no special positions. Each half has 24 whole rows and 48 partial rows in exactly three groups. Top-ups do nothing. For an r by c solid error within one target leaf by a contiguous opposite-half interval, initial row miss A = 1 - r/24. Call the above patch miss B. A given source cluster's four sampled columns are shared by the groups. Their miss probability F = binom(576-c,4)/binom(576,4). If they hit, every target leaf contributes a row. Only one leaf can contribute an error here, so signs cannot cancel. Thus total miss = B [A F + (1-r/8)(1-F)].

| Support at the positions in check.py | Initial miss | Including partial probes |
|---|---:|---:|
| 1 × 1 | 91.84% | 91.78% |
| 4 × 4 | 76.47% | 75.63% |
| 8 × 8 | 57.72% | 54.57% |
| 8 × 64 | 15.84% | 9.88% |
| 8 × 576 | 0% | 0% |

See results.txt for both simulation sizes, independent draws of the strata, and a separate exercise of GHOST's compare with a synthetic operator and identity oracle. The simulation is the precision check. The 48 seeds are a functional check. Neither changes the thresholds.

## What to check independently

For stored near errors the second evaluation in recheck (182–214) traverses the near field. A post-build mutation is a different case handled by Seal. For preexisting far errors I would keep the current comparison and add a few offline independent coefficient tests. Integrate separated trial and test functions in physical coordinates with high-precision adaptive quadrature of H0 and its analytic normal derivatives, split endpoint singularities for touching panels, and integrate jump mass directly. Include both normal orientations and a discontinuous material assignment. That can see common sign, permittivity and jump errors that the present comparator cannot. A plane-wave solution or independent cylinder series tests the whole formulation but does not localize one bad coefficient. These are proposals. I did not recalibrate rounding limits, measure production fault rates, or run a full physical FMM solve here.
