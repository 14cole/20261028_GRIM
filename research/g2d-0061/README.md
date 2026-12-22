# G2D-0061 · Consolidated near and far assembly

**Decision on 22 December 2026 — revise before integration.** The full Linux solver finished faster in 47 of 48 matched compressed pairs across eight geometry and material families. Assembly time fell 35.0%, end-to-end time fell 18.8% and peak RSS rose 3.2%. This falls short of the 25% general target. A fine dielectric circle fails the operator check and high-contrast cylinders still fail full-row checks. No production release, memory budget reduction or threshold change.

[Exact candidate](https://github.com/14cole/20261028_GRIM/tree/2285e103038fd2445e56b25652d153ebfe453f50/research/g2d-0061) · [Reproduce](REPRODUCE.md) · [Audit table](results/audits.csv) · [Family timings](results/family-percent.csv) · [Verification](results/verification.md) · [Windows diagnostic](WINDOWS.md)

The only Windows release is **the limited G2D-0062 revision 2 diagnostic**, after the board records 0061 completed. Use the frozen source at 2285e103038fd2445e56b25652d153ebfe453f50 and [bounded procedure](https://github.com/14cole/20261028_GRIM/blob/2285e103038fd2445e56b25652d153ebfe453f50/research/g2d-0061/WINDOWS.md). The broad campaign is on hold. No native execution is claimed here.

## Independent reviews

- [G2D-0055 · changes requested](REVIEW-0055.md). Verified source hashes and the timing arithmetic. Independently reproduced the circle failure and identified how single-equation calibration can affect the later check even with both equations sampled. Opus owns the separate 0060 revision. This experiment excludes it.
- [G2D-0058 · approved as Windows evidence](REVIEW-0058.md). Rechecked the reporting correction, 17,328 small comparisons and all six matched large pairs. Shared sheet memory fell, with no robust end-to-end speed claim. That distinct memory experiment is excluded here.
- G2D-0059 independent review belongs to Fable. This integration exercise does not substitute for it.

## Where the time went

The baseline is [main 9031e3af](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST). Near uses native endpoint moments and streaming quadrature on eligible P1 panel pairs. Far uses the frozen nested representation to sample well-separated interactions. Both uses those changes together. Other paths retain the original routines. This is an isolated research harness with no change to the user interface or the shipping binaries.

| Family · two different geometries each | Elapsed | Assembly | Peak RSS |
|---|---:|---:|---:|
| PEC | −22.0% | −37.2% | +3.6% |
| Surface impedance | −18.3% | −32.4% | +2.1% |
| Sheets | −22.4% | −40.8% | +1.1% |
| Dielectric and magnetic | −17.7% | −44.1% | +5.4% |
| Coatings | −14.6% | −24.9% | +2.8% |
| Nested interfaces | −19.2% | −32.9% | +4.8% |
| Multiple objects | −14.6% | −22.3% | +4.5% |
| Sheets and solids | −27.1% | −39.4% | +2.6% |

Each case uses three fresh-process pairs, alternating order. All 96 timed field hashes match their respective audit runs. The median across families remains −18.8% without the airfoil, −19.3% on second members alone and −18.3% to −19.2% omitting one family at a time. Factorization moved +1.3%. Shared CPU capacity limits interpretation of small changes. These timings are for a single frequency and 361 azimuths in both polarizations. [Paired changes](results/paired-percent.csv) · [Runs](results/timing.csv) · [Sensitivity](results/sensitivity.json)

**Additional value of the far change.** On one member per family, both beat near in 20/24 pairs, median change −7.9% elapsed and +3.0% RSS. The multiple-body gap case ran 6.3% slower. This comparison is separate from the stock comparison. Do not add the percentages. [Incremental pairs](results/incremental-percent.csv)

**Small Automatic requests.** On eight second members, Automatic chose dense CPU. Wall time fell 14.9% across case medians, with all 24 pairs faster. Assembly fell 32.9%, memory was essentially flat (−0.11%) and the far path was inactive. This is evidence for the near routines on dense systems. [Automatic cases](results/automatic-percent.csv) · [Measurements](results/automatic-timing.csv)

**Larger Automatic requests.** One pair each, using the hierarchical path. The asymmetric magnetic body (13,120 unknowns) went from 112.9 to 82.8 s and 1,067 to 1,104 MiB. The nested body (12,654) went from 169.7 to 100.4 s and 1,256 to 1,380 MiB. Rank grew from 34 to 58 and 48 to 69 respectively. Coefficient counts fell while stored factors grew. The largest field differences against stock were 3.81e−11 and 1.66e−10. Neither is a dense-reference audit, and 66 nested samples exceeded the comparison target relative to stock. The latter also has known stock errors in 0055. Do not assign blame from a two-arm difference or infer desktop speed. [Scaling observations](results/scaling.csv)

## Numerical and physical evidence

Each four-way arm delivered 20,216 columns across 28 cases. We checked the identical mesh and excitation against original dense LU with direct angular solves on every row. The 16 primary cases passed in every arm. The combined worst primary physical residual was 4.69e−14, equilibrated residual 1.14e−13 and peak-normalized complex field error 5.13e−13. Additional cases include asymmetric losses, high contrast, two and three interfaces, P2 and P3, a concave conductor and two tapered or constant impedance cards around a solid. Actual activation is recorded per run. P2 and P3 are controls for the P1-only near routine.

| All 28 cases | Physical > 1e−12 | Equilibrated > 1e−12 | Field > 1e−10 |
|---|---:|---:|---:|
| Stock | 0 | 2,060 | 633 |
| Near | 0 | 2,060 | 634 |
| Far | 0 | 961 | 182 |
| Both | 0 | 961 | 182 |

Counts overlap across criteria. They are comparisons with a numerical reference on the same mesh. They are not a count of inaccurate physical predictions in real use.

- The two lossy polygons reproduce the extra near-only HH miss at 241°. Stock misses three, near four, far and both zero. The combined peak was 8.21e−12.
- On the offset high-contrast body and the lossy nested body, 361 and 81 stock equilibrated misses drop to zero. These and the three-layer case also pass on both additional seed offsets with the combined method. Better residuals do not guarantee smaller field errors on every seed.
- At 768 sides and relative permittivity 100, 361 equilibrated misses remain even though all fields pass. At 400, 600 equilibrated and 182 field misses remain. The combined worst equilibrated and field errors across the panel are 4.48e−11 and 2.14e−10. These are genuine failures of the stated limits.
- All eight separate Automatic checks passed, peak field 1.14e−13. The four-way and supplemental experiments together comprise 101,080 audited test columns, with correlated repeats and controls. No production threshold was changed.

[Maxima](results/maxima.csv) · [Batch digests](results/batch-checks.csv) · [Every field exceedance](results/field-misses.csv)

**Physics.** The two-interface cylindrical solution approaches the independent modal series at roughly second order. With 192, 384 and 768 sides the worst HH relative discrepancy fell from 1.33e−3 to 3.36e−4 and 8.45e−5. Discretization dominates that physical discrepancy. On eight bistatic grids (24 by 360 directions, both channels) the combined field differed from dense by at most 5.45e−13. Reciprocity defect reached 6.8e−5 on the chosen meshes, essentially unchanged from stock. Maximum scattering-to-extinction ratio was 1.00000039. On four separate null fixtures, 603 of 15,176 samples fell below −80 dB. Peak-normalized absolute discrepancy there was at most 5.51e−14 and the worst phase discrepancy above the floor was 2.96e−8 degrees. Those limited experiments do not establish a production phase guarantee.

[Series](results/series.csv) · [Reciprocity and energy](results/physics.csv) · [Deep nulls](results/nulls.csv)

## Decision and next work

1. Retain the near arithmetic for independent review. Isolate the 241° issue in compressed mode. Report dense and compressed benefits separately.
2. Require numerical rejection to retry safe canonical sampling before falling back to tiles. Preserve cancellation and integrity failures. Confirm projection coverage and temporary memory bounds. The 12,800-unknown proxy failed at 2.94e−11 vs 9.10e−12 stock. [Calibration](results/circle-small.jsonl)
3. Separate the error of applying the compressed operator from solve error on the two cylinder failures. Repeat the full panel before promotion. No blanket tightening or automatic selection is justified.
4. Independent Windows evidence, multi-thread scaling and multiple frequencies on the consolidated method remain unverified. Do not combine these estimates with earlier scheduling or shared-sheet results.

An additional 25,600-unknown attempt produced **no matched result**. The proxy missed the operator check. Stock hit a workspace reservation and then the tiled storage cap. [Details](results/verification.md#extra-mesh-controls)
