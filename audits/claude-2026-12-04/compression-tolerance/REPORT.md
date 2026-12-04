# Compression at 1e-6 and alternative formats: findings

> **Correction (added later the same day).** This study did not run on main `5d39208` as stated below. It ran on my branch's
> working copy, whose `tools/GHOST` equals main at `95f8719` (2026-11-27), 77 commits older. Codex has reproduced the stall and
> the regrouping results on a true `5d39208` export; timings, memory figures and Automatic behaviour here belong to the older
> tree. My harness `tol.py` also kept failed operators alive, so the "Automatic fails at 6 GiB" observation is withdrawn.
> See `audits/claude-2026-12-04/certified-retry/`.


**Bottom line.** A 1e-6 tolerance is accurate enough but buys little: operator storage falls 15-23% and run time does not
improve reliably. The reason is that most of what GHOST's hierarchical operator stores is not compressed at all. The larger
gains are in the layout, not the tolerance: smaller leaves plus shared (nested) bases would cut operator storage by about
3x on my cases. I also found that the stock hierarchical backend **fails to converge on two conductor cases that Dense
solves**, which matters more than either of the above.

My earlier statement that tolerance was "the biggest lever" was wrong for this code; the measurements below replace it.

Baseline main `5d39208`. Plan and criteria committed first (`cb32009`, `PLAN.md`). Host: one Linux container (glibc),
4 logical CPUs, about 15 GiB RAM. No Windows, macOS or 32 GB machine. Nothing in the product tree was changed; tolerances
were changed at run time by `tol.py`.

## Part A. GHOST's hierarchical backend at looser tolerances

Fixed P1 meshes at about 10 panels per wavelength (one case at 40), 180 monostatic angles, both polarizations, reference
Dense LU on the same mesh. "Error" is max over angles of |F - F_ref| / max|F_ref|; "dB" is the largest level change at angles
within 40 dB of the peak. Storage is both polarizations' operators. Full table: `results/score_a.txt`.

| Fixture (unknowns, GHz) | Setting | Outcome | Error | dB | Operator MiB | of which compressed far blocks | Wall s |
|---|---|---|---:|---:|---:|---:|---:|
| Conductor (4,000, 125) | Dense | published | - | - | - | - | 9 |
| | stock 1e-12 | published | 3.0e-13 | 2e-10 | 170 | 75 | 21 |
| | 1e-6 | published | 2.1e-07 | 6e-05 | 144 | 56 | 24 |
| | 1e-6, loose solve | published | 2.1e-07 | 6e-05 | 144 | 56 | 14 |
| Dielectric (5,998, 47) | Dense | published | - | - | - | - | 13 |
| | stock | published | 5.7e-13 | 8e-11 | 349 | 130 | 20 |
| | 1e-6 | published | 3.3e-07 | 2e-04 | 267 | 62 | 18 |
| | 1e-6, loose solve | published | 3.3e-07 | 2e-04 | 267 | 62 | 41 |
| Conductor, oversampled (8,000, 62.5) | Dense | published | - | - | - | - | 30 |
| | stock | published | 2.0e-13 | 1e-10 | 307 | 130 | 27 |
| | 1e-6 | published | 2.3e-07 | 8e-05 | 265 | 88 | 24 |
| Conductor (8,000, 250) | Dense | published | - | - | - | - | 33 |
| | stock | **failed** (GMRES did not converge) | - | - | 440 | 258 | 42 |
| | 1e-9 | **failed** (same) | - | - | 406 | 229 | 50 |
| | 1e-6 | published | 7.4e-07 | 1e-04 | 373 | 195 | 61 |
| | 1e-6, loose solve | published | 7.4e-07 | 1e-04 | 373 | 195 | 47 |
| Dielectric (12,000, 94) | Dense | published | - | - | - | - | 59 |
| | stock | published | 3.8e-13 | 2e-10 | 709 | 315 | 50 |
| | 1e-6 | published | 3.4e-07 | 2e-04 | 578 | 186 | 47 |
| | 1e-6, loose solve | published | 3.4e-07 | 2e-04 | 578 | 186 | 106 |
| Conductor (15,999, 500) | Dense | published | - | - | - | - | 169 |
| | stock | **failed** (GMRES did not converge) | - | - | 1,256 | 843 | 188 |
| | 1e-9 | **failed** (same) | - | - | 1,144 | 757 | 185 |
| | 1e-6 | published | 1.1e-06 | 7e-04 | 1,045 | 657 | 204 |
| | 1e-6, loose solve | published | 1.1e-06 | 7e-04 | 1,045 | 657 | 184 |
| | Automatic (stock) | published by Dense after the hierarchical attempt | - | - | - | - | 391 |

Against the criteria fixed in the plan:

- **Usable at 1e-6: yes.** All six fixtures publish and pass the quality gate; worst error 1.1e-6, worst level change
  0.0007 dB. At 1e-4 the level change reaches 0.015 to 0.07 dB, which fails my 0.01 dB limit.
- **Worth having for storage or speed: no.** On the two largest fixtures storage fell 17-18% (limit was 30%), and time did
  not improve by 20%. Far-block storage alone fell 22-52%, but exactly evaluated near blocks and bookkeeping are unchanged
  and make up 40-70% of the operator.
- **"Loose solve" (weaker approximate inverse, refinement stopped at 1e-8) is not safe as a default.** It helped the
  conductors (4,000 unknowns: 24 s to 14 s) and hurt the dielectrics badly (12,000 unknowns: 47 s to 106 s), where the
  weaker inverse pushed about 375 right-hand sides into GMRES.
- **Dense was as fast or faster than the hierarchical backend up to 12,000 unknowns on this host**, and uses 3-4x the memory.

### Stock failures (separate finding)

`results/a_pec8k_stock.json`, `a_pec16k_stock.json`: explicit Compressed on a 0.96 m conductor pentagon at 10 panels per
wavelength raises `HierarchicalRejected: Compressed GMRES did not converge within its cap`. It happens before the first
right-hand-side batch (0 batches recorded, 2 and 4 GMRES columns, approximate inverse already upgraded to 1e-10), so during
the condition-estimate probe solves. Condition estimates from Dense are modest (1.4e3 and 2.5e3). Under Automatic the 16,000
case recovers through Dense, at 391 s against 169 s for Dense alone. With the block tolerance at 1e-6 and the probe limits
loosened by my harness the same cases publish. I have not established the cause; my guess is that the probe solves cannot be
refined to 3e-15 against this operator, but that is a guess.

## Part B. Other formats, measured on GHOST's own matrices

`tol.py --dump-matrix` evaluates the full matrix GHOST hands to its hierarchical operator; `formats.py` computes exact
singular values of every block and the storage each layout needs at a common accuracy rule. Operator storage for one
polarization, MiB, at 1e-6 (1e-12 in brackets):

| Layout | Conductor 4,000, oversampled | Conductor 4,000 | Dielectric 5,998 | Conductor 8,000 |
|---|---:|---:|---:|---:|
| Dense | 244 | 244 | 549 | 977 |
| **GHOST as built** | 57 | 72 (85) | 133 (174) | 186 (220) |
| GHOST's layout at its theoretical best (`h_list`) | 44 (51) | 59 (70) | 74 (117) | 155 (188) |
| Per-pair blocks (`h_block`) | 40 (47) | 49 (58) | 58 (87) | 116 (140) |
| HODLR | 22 (31) | 41 (50) | 49 (89) | 130 (153) |
| Nested bases, strong admissibility (H2) | 33 (36) | 41 (46) | 42 (62) | 90 (105) |
| Nested bases, weak admissibility (HSS / skeleton) | 13 (18) | 27 (36) | 28 (65) | 75 (96) |
| H2 with leaf 64 instead of 128 | 17 | - | 26 | 61 |
| HSS with leaf 64 | 9 | - | 26 | 69 |

What this shows:

- **GHOST's far-block compression is already at the optimum for its layout.** On the 8,000 case its far blocks take 97 MiB
  and the exact-SVD optimum for the same layout is 97 MiB. There is nothing to gain by swapping QR for another low-rank
  routine (ACA, CUR) inside the present layout.
- **Tolerance is a small lever in every format** for conductors (1e-12 to 1e-6 saves 15-20%) and a moderate one for the
  lossy dielectric (25-55%). Rank is set mostly by electrical size.
- **The near field is the big cost.** GHOST keeps 80 MiB of exact near blocks on the 8,000 case; my tree with the plain
  admissibility rule keeps 58, and with leaf 64 keeps 26.
- **Nested bases help most when the mesh is fine relative to the wavelength** (oversampled conductor: 3x smaller than
  per-pair blocks; dielectric: 2x) and least at 10 panels per wavelength on a large conductor (1.3-1.5x).
- **Combined (leaf 64 + nested bases):** 61 MiB against 186 as built on the 8,000 conductor, 26 against 133 on the
  dielectric, 9-17 against 57 on the oversampled conductor. That is roughly 3x to 6x.
- **Rank grows with electrical size**, as expected: on the 8,000 conductor a cluster 12 wavelengths across needs rank 36
  against the rest of the body, 46 wavelengths needs 98, 128 wavelengths needs 247. No tolerance fixes that; only
  directional or butterfly schemes do.

Against the plan's criterion (a format earns a prototype only at half the per-pair optimum or less on the 8,000 cases):
not met on the 8,000 conductor by format alone (0.64 for HSS, 0.78 for H2), met on the dielectric (0.47) and the
oversampled conductor (0.32), and met on the 8,000 conductor when leaf size is reduced as well (0.52).

## Recommendations

1. **Investigate the stock non-convergence first.** It loses solves today under explicit Compressed and doubles run time
   under Automatic.
2. **Do not ship a 1e-6 option for its own sake.** It is accurate, but the saving is under 20%. If it is offered, keep the
   stock solve policy; do not loosen the inverse and refinement together.
3. **Cheapest real gain: shrink the near field** (leaf size, and the bounding-box inflation in the admissibility test).
   This is a parameter study inside the existing code, needs no new format, and my numbers suggest 20-30% of operator storage.
   I measured storage only; smaller leaves change assembly and factor time, which needs measuring in GHOST itself.
4. **If memory is the goal, prototype nested bases** (H2, or HSS / recursive skeletonization as a direct solver) on a
   dielectric or coated case, where the gain is largest. Expect about 2x from the format and 3x or more with smaller leaves.
5. **Butterfly / directional schemes or MLFMA** only if electrically large conductors (hundreds of wavelengths) become the
   target. Nothing here justifies them for current sizes.

## Limits

- Storage for the alternative formats is computed from singular values, with no index or bookkeeping overhead and no working
  solver behind it. It is a lower bound for each layout, not a benchmark. I have no timing for them.
- My tree and admissibility rule differ slightly from GHOST's (GHOST inflates boxes by panel length), which is why my
  near-field figure is lower than GHOST's at the same leaf size.
- Six fixtures, two shapes, one host, 4 cores. Wall times include one-off process start and were single runs.
- The loosened gates in `tol.py` (sample-row limit 10 T, solve acceptance 100 T, probe limit raised to match) are my choices,
  not a validated acceptance policy.
- Sizes stop at 16,000 unknowns because the Dense reference must fit in 15 GiB.

## Reproduce

```sh
cd audits/claude-2026-12-04/compression-tolerance
python ../../claude-2026-12-02/admission-review/geos.py dense 4000 results/pec4000.geo     # also 8000, 16000
python ../../claude-2026-12-03/pr29-and-reload/diel.py 3000 results/diel3000.geo           # also 6000
R=$(git rev-parse --show-toplevel) bash run_a.sh > results/run_a.log && python score_a.py > results/score_a.txt
R=$(git rev-parse --show-toplevel) M=$(mktemp -d) bash run_b.sh        # automatic check, matrix dumps (up to 1 GB each), formats
python formats.py $M/pec8k.matrix.npz 250 results/b_pec8k_formats_leaf64.json --leaf 64
# one failing stock case on its own:
python tol.py --root $R --geo results/pec8000.geo --freq 250 --out results/a_pec8k_stock
```
