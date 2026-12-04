# Compression at 1e-6: plan, written before any measurement

Question from the user: is GHOST's matrix compression the best available, and what would a 1e-6 tolerance buy?
Baseline: main `5d39208`. Host: one Linux container (glibc), 4 logical CPUs, about 15 GiB RAM. No Windows.
Nothing in the product tree is changed. Tolerances are changed at run time by a harness; any prototype stays in this folder.

## What is fixed today (read from the code)

| Constant | Value | Meaning |
|---|---|---|
| `hmatrix.TOLERANCE` | 1e-12 | target error of each compressed far block, relative to the operator norm |
| `hmatrix.OPERATOR_ERROR_LIMIT` | 1e-11 | measured error allowed on exactly evaluated sample rows |
| `factor.PRECONDITIONER_TOLERANCE` | 1e-8 | accuracy of the approximate inverse |
| `factor.REFINEMENT_BACKWARD_ERROR` | 3e-15 | each solve is refined to this against the retained operator |
| `factor.SOLVE_BACKWARD_ERROR_LIMIT` | 1e-12 | acceptance of each solve, including on exact sample rows |
| tile operator tolerance | 1e-14 | per-tile low-rank acceptance |

There is no user setting for any of them.

## Part A. The existing hierarchical backend at looser tolerances

Harness wraps the constants above at run time. Settings T = 1e-12 (stock), 1e-9, 1e-6, 1e-4:
- A1 "operator only": block tolerance T, sample-row limits scaled to 10 T / 100 T, solve policy unchanged.
- A2 "operator and solve": as A1, plus approximate inverse at max(1e-8, T) and refinement stopped at T/100.

Fixtures (mine, fixed P1 meshes at about 10 panels per wavelength in the densest medium, one frequency, 180 monostatic
angles, both polarizations): conductor pentagon at 4,000 / 8,000 / 16,000 unknowns; lossy magneto-dielectric pentagon at
6,000 and 12,000 unknowns; one thin coated case if the hierarchical path accepts it. Reference: Dense LU on the same mesh.

Recorded: error vs Dense per polarization (max over angles of |F - F_ref| / max|F_ref|, and the largest dB change at angles
within 40 dB of the peak), retained operator bytes, inverse bytes, peak RSS, time in assembly / factorization / solve,
refinement steps, any rejection or rebuild, quality gate.

Criteria, fixed now:
- **Usable at 1e-6**: every fixture publishes, passes the quality gate, error vs Dense <= 1e-4 and dB change <= 0.01 dB.
- **Worth having**: on the two largest fixtures, operator storage falls by at least 30% or end-to-end time by at least 20%
  relative to stock.
- If error vs Dense exceeds 100 x T x condition estimate anywhere, report it as a failure of the loosened gates, not a success.

## Part B. Is another format better? Measured on GHOST's own matrices

Capture the coefficient oracle GHOST hands to the hierarchical operator and evaluate the full dense matrix (4,000 and 8,000
unknowns; conductor and dielectric; two electrical sizes). With exact SVD ranks at 1e-6 and 1e-12 (same row/column scaling
GHOST uses), compute the storage each format would need:

| Format | What it represents |
|---|---|
| H, per-block optimum | best case for GHOST's current layout (same tree, same admissibility) |
| GHOST as built | bytes actually retained, to see how far it is from that optimum |
| HODLR (weak admissibility) | what the inverse tree uses |
| H2 (nested bases, strong admissibility) | shared row/column bases per cluster |
| HSS / skeleton (nested, weak) | what recursive skeletonization would store |

Also the rank of each cluster's far field as a function of cluster size in wavelengths, to show where rank growth with
frequency starts to dominate.

Criterion: a format is worth a prototype only if its storage is at most half of the per-block H optimum at 1e-6 on the
8,000-unknown cases. Otherwise the recommendation is to keep the format and change the tolerance.

Limits known in advance: storage is not time; I will not have a working direct solver for the nested formats, so any
speed claim for them would be an estimate and will be labelled so. Sizes are bounded by a 15 GiB host.
