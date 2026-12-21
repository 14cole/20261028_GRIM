# G2D-0055 · Opus · Ranked decision and stop rule

Written after the hypotheses, the prior evidence (0041, 0043 and its review, 0050, 0054, FMM archive) and my own
stage split of unmodified `9031e3af`, and **before** the prototype existed. Not edited after results.

## Where the time goes (own measurement, 1 thread, forced hierarchical, 361 angles, VV and HH)

Exclusive split of coefficient fetches by purpose. One run per case, four pinned lanes on a 4-core cloud VM.

| Case | Unknowns | Wall s | Exact near | Far sampling | Far QR/SVD | Validation rows | Inverse + condition | Angular basis + solve |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| notch (PEC) | 10,205 | 55.4 | 10.5 | 17.5 | 3.6 | 4.8 | 7.0 | 6.9 |
| magnet (lossy magnetic) | 10,032 | 56.8 | 8.8 | 14.0 | 6.1 | 2.5 | 12.5 | 8.7 |
| insert (nested) | 9,498 | 65.0 | 11.2 | 20.4 | 6.4 | 2.7 | 13.0 | 7.5 |
| loose (sheet + body) | 8,975 | 60.4 | 16.0 | 20.1 | 4.2 | 4.3 | 6.4 | 6.1 |

Far lists cost 35 to 41% of wall. Removing them **entirely** and keeping all else caps the gain at 1.55 to 1.7x.
No single replacement in the same discretization reaches 2x here. That bound is the main correction to my prior.

## Ranking

1. **Nested proxy skeletons as a direct constructor (selected).** For each cluster, pick skeleton rows and columns from
   single panel integrals against a circle of proxy sources, one circle per region wavenumber, bottom-up through
   the tree. Evaluate true coefficients only at skeleton x skeleton. Expand into the existing low-rank lists. This
   differs from 0043, which converted finished lists after paying for them, and from 0054, which changed sample
   counts but kept sampling. It keeps the operator, integrity checks, sample-row gates and inverse unchanged.
2. **Smaller leaves enabled by (1).** Near coefficients scale with leaf size. Cheap far lists may move the optimum.
3. **Coarser inverse with block Krylov (H3).** Inverse and condition work are 11 to 22%, so the ceiling is about 1.2x,
   and electrically large bodies need the full incident width (0043 review). Not first.
4. **Recursive-skeletonization direct solver in place of the HODLR inverse.** Same ceiling as 3, larger change.
5. **FMM (H5).** Removes storage, not near work. Archived many-angle runs lost by roughly 9x. No new mechanism.
6. **High-order collocation (H4).** Largest theoretical ceiling, but a new discretization for every junction,
   sheet and coating rule, and it cannot be checked at 1e-10 on the same mesh. Out of proportion for this task.

## Stop rule for the selected idea

Stop and report a negative if, on actual coefficients at two sizes in at least three unrelated families, any holds:

- far-list construction including all proxy, skeleton, coupling and recompression work is above 40% of stock's;
- the unchanged sampled operator gate (1e-11) or solve gates (1e-12) reject the operator on ordinary cases;
- median whole-solver wall, every other stage included, improves by less than 15%.

## Frozen plan

Cases: board panel shapes (one per family, scaled) plus shapes of my own not in any panel. Seeds: production defaults.
Budget 12 GiB, single frequency, 0 to 360 degrees inclusive in 1 degree steps, both polarizations, P1 global mesh.
Audits: same-mesh dense, direct RHS, every row and column. Timing: at least three alternating fresh-process pairs.
