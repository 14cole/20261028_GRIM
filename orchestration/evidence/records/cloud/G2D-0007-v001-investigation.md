# G2D-0007 · What changes the error and rank on fine interfaces?

20 December 2026 · Cloud Linux · [Data and digests](G2D-0007-v001-results.csv) · [Prior review](../claude/G2D-0004-v001-review.md)

**Keep this in research.** Stronger fitting weights repaired the weak-equation misses in the original cylinder. Direct flux saved storage on asymmetric closed interfaces, with a larger difference from same-mesh dense fields on both new cases. One case failed the condition check even with dense LU. Keep all safeguards and defaults.

## Matched concentric control

A fresh run reproduced the original F, C and dense field digests at seed 28. The first 256 and final 105 VV columns all exceeded 1e−12 equilibrated in F. All HH columns passed. In the 105-column batch the largest scaled retained-system residual b−Hx was 1.10e−16. The contribution from (H−A)x reached 4.05e−12, essentially the entire exact residual. Here A is the same-mesh dense operator and H is the compressed one. At the peak column about 94% of the scaled operator residual numerator came from unexcited rows. Further solving of H alone cannot remove the discrepancy.

| Fit | Seed | Misses / 722 | Worst equilibrated | Worst field | Operator rank | Requests M |
|---|---:|---:|---:|---:|---:|---:|
| F | 28 | 361 | 4.05e−12 | 2.01e−11 | 45 | 22.08 |
| C | 28 | 0 | 4.95e−13 | 1.55e−11 | 47 | 22.67 |
| C | 29 | 0 | 4.76e−13 | 2.0e−11 | 47 | 23.13 |
| C | 30 | 0 | 5.03e−13 | 2.2e−11 | 47 | 22.92 |

Each case includes 361 incidence angles and both polarizations. The 2,166 C columns passed, with roughly twofold worst residual margin. Increasing the power cost a few percent in queries. F passed the sampled product gate despite the full-row misses. The smooth-cylinder series discrepancy was at most 7.45e−6 VV and 6.79e−6 HH. The analytic comparison uses independent per-harmonic matching and elimination with different expansion orders. The polygon discretization dominates. Avoid interpreting a tiny same-mesh difference as the physical error.

## Asymmetric control

The two new bodies have the same offset, rotated elliptical TYPE 5 core inside a circular outer interface. Entries show A → C, two runs per method in A C C A order. Reruns of a given method produced identical complex fields. All-row audits include 5,776 returned columns here. All 12 runs including the ring total 8,664 columns. Counts include repeats and the duplicated angular endpoint.

| Quantity | Core εr 100 · 6,144 unknowns | Core εr 400 · 10,240 unknowns |
|---|---:|---:|
| Operator rank | 93 → 46 | 333 → 47 |
| Retained operators MiB | 349.7 → 301.3 | 1,169.2 → 497.6 |
| Peak RSS MiB | 671.8 → 621.5 | 1,769.5 → 1,078.3 |
| Coefficient requests M | 15.74 → 12.74 | 55.95 → 22.93 |
| Assembly seconds | 23.65 → 19.86 | 85.96 → 38.50 |
| Factorization seconds | 3.25 → 2.80 | 9.84 → 9.07 |
| Total seconds | 38.07 → 31.95 | 118.99 → 63.64 |
| Physical backward error | 9.24e−15 → 1.07e−14 | 4.76e−15 → 4.65e−14 |
| Equilibrated backward error | 2.32e−14 → 5.19e−14 | 2.71e−13 → 6.87e−13 |
| Peak-normalized field error | 6.20e−12 → 2.42e−11 | 1.83e−11 → 3.47e−11 |
| Condition estimate | 2.23e5 | 1.016e6 |
| Strict outcome | Both pass | Both fail, including dense reference |

Timing and peak RSS are medians of two fresh processes. The host was shared with other checks. The low-contrast wall ranges overlap. Query counts and retained bytes give stronger evidence than elapsed time. At εr 400 the strict gate would refuse delivery. Measurements used diagnostic return with gate status recorded to examine that case. The two sizes change both mesh and contrast, so only within-column comparisons isolate flux. There is no independent smooth-body reference for the ellipses, no test below −80 dB and no native Windows measurement. No universal speedup follows.

## Reproduction specification for independent review

- Base [9031e3af](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4) plus [01](https://github.com/14cole/20261028_GRIM/blob/2644209bf0e2dbc37618da7d3196801affd714a3/benchmarks/ghost-2d-phase4-cloud-9031e3af/01-qr-correction-recovery.patch) and research overlay 06. [Overlay fingerprints and original controls](../ABLATION.md). Applying 01 then 06 to a clean export matched the local shared backend Python sources. Overlay 06 and in-memory hooks are local. This board describes them for independent reconstruction.
- In 06 only the weighted multi-transmitting-interface H-matrix case without conductor boundaries asks for an earlier correction in the direct batch solver. When the maximum retained equilibrated error exceeds 1e−14, perform one existing whole-batch correction. Leave 1e−12 acceptance, reconstruction and sample validation unchanged. This is a correction trigger, never a new acceptance limit.
- All runs use the weighted experiment. A and C multiply the returned row scales of the weighted fit once more by their ratio to the operator compression row scales. Keep column scales unchanged. F retains original weighted row and column scales. No clipping. F and C enable the research flux eligibility extension to TYPE 5 in the cycle predicate as well as TYPE 3. Use only known homogeneous, consistently oriented closed loops. Preserve complete support, wavenumber, attenuation, distance and normal checks. A uses the weak form. No blanket extension to other topologies.
- Linux x86-64, four-core quota, 16 GiB, Python 3.13, NumPy 2.4.6 and SciPy 1.17.1, one BLAS and assembly thread, mirror LU disabled. Single 1 GHz P1 solve, global mesh, weighted H-matrix, automatic angular reconstruction in 256 and 105 columns. Fixed fit seeds as shown, seed 28 on ellipses. Validation bits from the Python Random stream seeded 923641. VV then HH, 0° through 360° by 1°. Dense direct RHS control on the identical mesh. Check input batch hashes before contraction against every dense row. Capture b−Hx and form (H−A)x by subtraction from b−Ax. Component maxima need not occur in the same column or add in norm.
- Air exterior, shell εr 3.4−0.08i, core εr 400 or 100, unit μr. Clockwise polygons in metres starting on positive x. Outer radius 0.10, inner radius 0.045. Use 2,560 sides per loop for ring and ecc, 1,536 for lo. Segment properties are 3 1 0 1 0 and 5 1 0 1 2. For ecc and lo only, map each original inner point to (x + 0.06y + 0.012, 0.14x + 0.89y + 0.006). Format coordinates at 16 significant digits. No ellipse series comparison.
- CSV fields include time in seconds, MiB, operator and inverse ranks, shared requests counted once, VV and HH relative to each channel peak, phase in degrees, magnitude in dB, checks and complex field hashes. The gate column is the solver diagnostic, strict_ok also includes the full-row and dense audits. For a fair review, keep the rejected case and verify at least one admissible non-circular case independently before extending eligibility.
