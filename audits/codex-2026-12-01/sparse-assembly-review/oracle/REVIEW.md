# Do coefficient query shapes explain the mixed-body failure?

I compared the underlying regional coefficients on exactly the same mesh, independently of either low-rank construction. The controls use Claude's asymmetric mixed body, both polarizations, main 394f782, and native shipping quadrature on Linux. The two fixed cubic meshes also ran the ordinary Dense solve at all 180 monostatic angles. The Automatic tests concern matrix coefficients on its actual published and comparison meshes.

## Smaller P3 controls

For each query schedule I assembled every physical-order entry and compared with the matrix captured before factorization inside shipping's Dense solve. The norm below is the maximum absolute row sum of the matrix difference divided by the Dense operator's infinity norm. A zero means every real and imaginary component matched. The two different body sizes come from changing frequency on the same literal shape and density (8 PPW). I added the 0.9 GHz case because a single original-sized query at 2.5 GHz exceeded the oracle's 16 MiB response cap. Its legal full-width row strips were used at 2.5 GHz.

| Query schedule | 0.9 GHz, 519 unknowns, TE / TM | 2.5 GHz, 1,089 unknowns, TE / TM |
|---|---:|---:|
| Paired, widest query permitted | 0 / 0 | 5.04e−15 / 4.25e−15 |
| Paired, contiguous rectangles | 1.26e−16 / 1.06e−16 | 5.04e−15 / 4.25e−15 |
| Paired, random permutations of both axes, 3 × 4 rectangles | 7.90e−17 / 6.62e−17 | 4.43e−15 / 3.73e−15 |
| Separate regional oracles, contiguous rectangles | 1.26e−16 / 1.06e−16 | 5.04e−15 / 4.25e−15 |

Across selected worst-discrepancy entries and predetermined controls, singleton, full-row and full-column queries differed from the captured Dense value by at most 7.59e−18 in absolute coefficient units. The two smaller cases disabled attenuation truncation to isolate quadrature and routing. The large-mesh reproduction uses shipping's attenuation cutoff of 32. The all-angle fixed fields, literal inputs, selected individual coefficients and full-matrix comparison receipts are retained under results.

A coefficient can differ between schedules in principle. The far quadrature order depends on maximum panel length and minimum eligible separation within a tile. A combined hypersingular contribution can raise that order for the tile. If attenuation truncation is enabled, the prepared oracle can also drop a route when the entire requested subset passes its attenuation criterion, returning a per-entry absolute error estimate. These effects have different meanings from low-rank approximation error. The small numerical variations above are measured at the underlying coefficient level.

## The 24 GHz far-list coefficients

For each Automatic rung I forced the captured regional mesh through shipping’s paired Dense assembly and retained the physical rows and columns of its most erroneous nested far list. I queried the very same entries through the normal paired regional oracle in the H-matrix tree ordering, shuffled blocking, eight column batches, a separate suspect-row call and three singletons. Both computations use native GHOST quadrature. Dense independently evaluates the coefficients relative to the low-rank construction; it shares the underlying Galerkin formulation. This controls grouping, querying and row/column routing. The independent field references in the parent study answer the separate physical-accuracy question.

| Actual Automatic mesh and offending list | Maximum queried coefficient row error vs Dense, TE / TM | Nested full-list physical error from parent run, TE / TM |
|---|---:|---:|
| P2, 3,501 unknowns, list 9, 110 × 438 | 1.65e−16 / 1.45e−16 | 1.11e−8 / 2.55e−8 |
| P3, 5,247 unknowns, list 9, 164 × 656 | 7.47e−16 / 6.43e−16 | 2.96e−8 / 6.62e−8 |

Here the first numeric column is the largest measured error across query schedules in units of the full Dense infinity norm. The nested column uses shipping's measured operator norm. Even normalizing by the smaller local Dense list norm, the matrix-query discrepancies were below 1.70e−15 and 9.18e−15 respectively. All coefficient arrays needed for this local replay are saved. The query-shape effect on these exact two lists is far too small to account for the observed nested miss.

## Location of the misses

I reconstructed the unmodified Automatic panelization at 24 GHz, coarsening 8 and local strategy, on each degree. SHA-256 of the physical nodes, tagged elements and unknown permutation matched the fresh Automatic capture. At 1,258 panels the P2 mesh has 3,501 unknowns and P3 has 5,247. The highest-error cluster on each rung is cluster 9.

| Degree | Tree row → physical DOF | Coordinates, metres | Location |
|---|---|---|---|
| P2 | 432 → 2,962 | (−0.03106445, −0.07083181) | Interior basis node on element 1099, length 0.03424 mm, 0.01712 mm from the outer corner of the detached dielectric bar |
| P3 | 653 → 4,357 | (−0.03104962, −0.07042854) | Interior basis node on element 1097, length 0.59940 mm, 0.40425 mm from the same corner, on the other incident edge |

Both are on the minus-side flux row of the air–material-3 interface. The nearest combined-potential junction is more than 50 mm away in either case. The coordinates point to the back of the bar, away from the 0.5 mm coating gap. Of the 20 largest fine-mesh cumulative row errors, ten were on the bar and ten were on the material-2 coated-conductor interface. Physical proximity to one particular corner alone does not classify all the errors. Full support endpoints and polynomial local indices are in the geometry receipts.

## Reproduction

Use the archived folder layout and release Linux Python environment. The SPARSE_STUDY directory must keep the sibling November studies used by Claude's geometry reader. For the targeted checks, run the parent Automatic audit first or retain its archived nested-operators.json and nested-rows files. The targeted driver validates its physical mapping against those files before scoring.

```sh
export GRIM_ROOT=/path/to/main-394f782
export SPARSE_STUDY=/path/to/archive/claude/audits/claude-2026-12-01/sparse-assembly
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python check.py --ghz 0.9 --out low
python check.py
python target.py 2 9 432
python target.py 3 9 653
python target.py 2 9 432 --geometry-only
python target.py 3 9 653 --geometry-only
python verify.py
```
