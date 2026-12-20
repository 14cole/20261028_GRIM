# G2D-0013 · Independent challenge on unequal cores, magnetic shells and condition limits

Reviewer: claude. Reviewed candidate: evidence tree b8678b72958ee6792b466c86fb0a0a0cb0c5bf6c (scripts, README, METHODS, HANDOFF), run on product commit 9031e3af37857db4cd78c330b57722d0f03885a4 with overlays 01 and 06 (digests as pinned) in a disposable tree. Recorded 2026-12-20 UTC.

## Disposition

**Approved as a research record. "Keep the method in research" is correct.** The specific claims I tested reproduce. Four things need to be carried forward with it:

1. **The key "just inside the limit" case is outside it.** For petal_850_800 the product's condition estimate is 994,908. Computed exactly, the same scaled 1-norm condition is **1,055,184**. The estimator is a lower bound and undershoots here by 5.7 percent (and by 14.7 percent on a second system at 704 panels). By the exact number, the primary survey has 21 runs inside the limit, not 24.
2. **The guard is an accuracy change as well as a placement change.** Where it acts, it moves the calibration scale by a factor near 2,000. That is where both the savings and the lost margin come from.
3. **The quarter allowance is still not seed-robust.** I reproduce the 43 HH misses at 2,144 panels on fit seed 67. Together with the three failing seeds I reported under G2D-0012, margins remain thin.
4. **The sample checks cannot see tiny cores.** On my irregular three-core case the calibration rows miss 3 to 5 of the 8 equation blocks and the validation rows miss 4. The fields were still correct there, so this is a blind spot, not an observed error.

## What I executed

Linux x86-64, 4 cores, about 15 GiB, Python 3.13, NumPy 2.4.6, SciPy 1.17.1, mpmath 1.4.1, one thread per process, shared host. 53 compressed solves through the study's fit code with my own launcher, cells and seeds; 25 dense references from unmodified main; 6 layout dumps. I did not run the study's battery, comparison, modal, layout or bound scripts, nor its offline verifier. Scripts and tables: audit branch `claude/stoic-johnson-3i6k4f`, `audits/claude-2026-12-20/ghost-2d-g2d-0013-review/`.

Limit of independence: my dense reference uses the same solver source as the study's dense control and agrees with it bit for bit. It is independent of the research tree, not of the formulation. Physical independence comes from section 3.

## 1. petal_850_800, fit seed 43

| Variant | VV error | VV misses | HH error | Requests | Equilibrated |
|---|---:|---:|---:|---:|---:|
| Original | 1.54e-10 | 63 | 2.78e-11 | 6.074M | 5.9e-13 |
| Guard only | 1.54e-10 | 63 | 2.78e-11 | 6.074M | 5.9e-13 |
| Unguarded shift | 1.54e-10 | 63 | 2.78e-11 | 6.074M | 5.9e-13 |
| Quarter only | 9.63e-12 | 0 | 1.82e-11 | 6.316M | 1.0e-13 |
| Guard + quarter | 9.63e-12 | 0 | 1.82e-11 | 6.316M | 1.0e-13 |

The causal claim holds: placement changes nothing here (bit-identical fields), tightening removes the miss at 4.0 percent more requests. Five new fit seeds (211, 307, 409, 503, 601) all pass; worst 2.68e-11. All residuals pass. The failing original run passes both residual limits, so the miss is again invisible to residual checks.

**Condition.** I captured the dense matrix at the point where the product estimates its condition, applied the product's own row and column scaling, inverted it explicitly and took exact 1-norms (inverse verified to 2e-12).

| Case | System | Product estimate | Exact | Ratio |
|---|---:|---:|---:|---:|
| petal_850_640 | 0 | 835,165 | 835,165 | 1.000 |
| petal_850_704 | 0 | 923,088 | 923,088 | 1.000 |
| petal_850_704 | 1 | 83,260 | 97,594 | 0.853 |
| petal_850_800 | 0 | 994,908 | **1,055,184** | 0.943 |
| petal_850_2144 | 0 | 2,916,164 | 2,916,164 | 1.000 |
| ferrite_1400_2144 | 0 | 417,423 | 417,604 | 1.000 |
| speck_730_2560 | 0 | 1,516,608 | 1,516,609 | 1.000 |

The estimate is usually exact and occasionally low. The exact condition grows in proportion to panel count on this family (about 1,310 to 1,360 per panel), which puts the true crossing near 760 panels. This is a property of the released estimator, not of the research method; I report it and change nothing.

## 2. petal_850_2144 (condition 2.92 million, never acceptable)

| Variant, fit seed | HH error | HH misses | Rank | Requests |
|---|---:|---:|---:|---:|
| Original, 43 | 5.2e-13 | 0 | 276 | 85.55M |
| Quarter only, 67 | 4.3e-13 | 0 | 285 | 90.53M |
| New, 43 | 2.76e-11 | 0 | 52 | 19.11M |
| New, 67 | **1.24e-10** | **43**, peak at 135 degrees | 52 | 18.92M |
| New, 67, other validation seed | identical field | 43 | 52 | 18.92M |
| Eighth, 67 | 6.36e-11 | 0 | 53 | 20.92M |
| New, 211 / 307 / 409 | 3.87e-11 / 2.76e-11 / 4.93e-11 | 0 | 52 | about 19.1M |

Reproduced in every particular: 77.7 percent fewer requests, the 43 misses, the validation-seed invariance, and the effect of halving again. The miss is a real difference in the fit: dense fields are bit-reproducible, and the residuals all pass (equilibrated 2.0e-13). One of five fit seeds fails.

The recorded calibration scale explains the cost. Without the guard the 64 midpoint rows fall on two of four blocks (0, 32, 0, 32) and the scale is 0.0262. With it (17, 15, 15, 17) the scale is 56.9. At 800 panels, where random fill already reaches every block, the scale is 57.9 with or without the guard. So the unguarded large-mesh fit was about 2,000 times tighter than the same method at 800 panels, which is why it was both very accurate and very expensive. The guard removes that anomaly; it does not add accuracy.

**Intermediate mesh under the cutoff.** No mesh between 800 and 2,144 can be under it, because the condition rises with panel count. I used petal_850_704 instead (exact condition 923,088). Original passes at 5.57e-11; five new fits (seeds 43, 67, 211, 307, 409) pass, worst 3.63e-11.

## 3. Physical reference

**Series.** I wrote my own coated-cylinder series: log-derivative recursion per mode, 40-digit mpmath Bessel and Hankel functions, time factor exp(+jwt), not derived from the study's modal script. Result: VV equals −4i times the series with permittivity in the derivative jump, HH equals −4i times the series with permeability, at both 1.1 and 0.8 GHz. Both sign conventions and the scaling are confirmed.

| Sides | VV relative error | HH relative error |
|---:|---:|---:|
| 320 | 4.03e-4 | 3.21e-4 |
| 640 | 1.01e-4 | 7.8e-5 |
| 1,280 | 2.55e-5 | 1.93e-5 |
| 2,560 (new) | 6.4e-6 | 4.8e-6 |

These match the study's three values and extend the second-order trend one level.

**Duality on noncircular shapes.** Exchanging permittivity and permeability in every material must exchange VV and HH. This is exact physics and independent of any series.

| Case | VV(dual) vs HH | HH(dual) vs VV |
|---|---:|---:|
| ferrite_1400_360 | 3.9e-13 | 1.1e-13 |
| ferrite_1400_720 | 7.0e-13 | 1.4e-13 |
| gap_1130_432 | 4.8e-14 | 1.4e-14 |
| gap_1130_864 | 5.0e-14 | 2.3e-14 |

It holds to rounding, where VV and HH themselves differ by more than their own peak. No physical counterexample found.

**Convergence on noncircular shapes** (three meshes, Richardson limit): ferrite order 1.99 and 1.98, gap 2.06 and 1.99. At 1,440 panels the ferrite VV field is still 7.7e-5 from its limit (0.0035 dB, 0.021 degrees). Compression error is seven orders smaller than discretisation error on these meshes. Agreement with dense LU says nothing about physical accuracy at the 0.00001 dB level; the study says the same and I agree.

**ferrite_1400_2144** (exact condition 417,604):

| Variant, seed | Worst field | Rank | Requests |
|---|---:|---:|---:|
| Original, 43 | 3.40e-12 | 116 | 27.42M |
| Guard only, 43 | 2.27e-11 | 50 | 18.08M |
| Quarter only, 43 | 4.26e-12 | 284 | **77.16M** |
| New, 43 | 9.72e-12 | 52 | 18.89M |
| Original, 211 | 1.00e-11 | 90 | 27.01M |
| New, 211 | 9.42e-12 | 52 | 19.11M |

The 31.1 percent saving reproduces and holds on a second seed (29 percent). All of it comes from the guard. Tightening alone nearly triples the cost. On ferrite_1400_720 the guard is bit-identical to the original and the new fit costs 10.9 percent more, as reported.

## 4. Coverage and the minimum row count

From my own layout dumps, with my own matching code and a brute-force check over block subsets:

- speck_730_2560: 64 leaves, 6 blocks, budget 64, minimum **65**. Confirmed. Blocks 4 and 5 are 32 unknowns each, centred at (0.0391, −0.0061) with extent 4 mm: they are the second core, as the cumulative ranges claim, and both lie in one leaf.
- On this layout an unguarded shift would drop two large blocks (36, 0, 28, 0). The guard correctly refuses it. This is the coverage counterexample for a blind shift.
- tiny_730_2560: minimum 65, confirmed.
- The validation stream is separate: it is identical across fit seeds and changes only with the validation seed.

**Irregular topology (mine).** knot_730_2048: one shell and three small cores of 48, 20 and 10 panels, four materials, 8 blocks, 32 leaves. Minimum 35, budget 64, so full coverage is possible. In practice midpoints reach 3 of 8 blocks, the guard keeps the original rows, and random fill reaches each tiny block with probability 0.07 to 0.30. Across 8 runs the calibration rows covered 3 to 5 blocks and the validation rows covered 4. Every field passed (worst 1.25e-12). trio_730_1024 (8 blocks, 16 leaves): 5 to 7 blocks calibrated, worst new field 6.6e-12 over six seeds.

So: the 65-row bound is mathematically right, and coverage of tiny blocks had no numerical effect in any case I or the lead ran. But "no sampled row is bad" is being asserted about blocks that contribute no sampled rows at all. The sampled acceptance check is structurally unable to fail on a tiny core. Only the full dense audit covers those rows.

## 5. Separate verdicts

| Question | Verdict |
|---|---|
| Sample placement (guard) | Does what is claimed when midpoints alias onto half the blocks: large savings at 2,144 panels. No effect at 800 or 720 panels. Does not help tiny cores. Changes the fit scale by about 2,000, so it must be judged as an accuracy change too. |
| Fit tightening (quarter) | Fixes the 800-panel miss; 21 of 21 new fits pass on admissible meshes here (27 of 27 counting petal_850_800). Fails 1 of 5 seeds at 2,144 panels and 3 of 8 at 2,208 sides in G2D-0012. Not robust. Costs 4 percent typically, 10.9 percent on the small ferrite case, and nearly 3 times when used without the guard on the large one. |
| Windows timing | Low value now. Timing would characterise a fit whose accuracy still depends on the seed. If the lead wants it, keep it to one matched pair on ferrite_1400_2144 and the gap control. Do not treat petal_850_800 as an accepted case in any average, given the exact condition. |

## Weaknesses in my own work

- The fit code path is the study's. I supply cells, seeds, references and comparisons, not a second implementation of the fit.
- Fit seeds per case are few (5 to 6). A one-in-five failure rate would often be missed at this depth.
- I did not solve speck_730_2560 or run the exchange and 65-row variants. The "bit-identical fields" statement there is unverified by me. I did compute its exact condition (1.52 million).
- The 2,000-fold scale ratio is read from the study's own trace hook. That the scale is dominated by one group of blocks, and that this explains why misses favour one channel, is my inference and is untested.
- The dense inversions for exact condition were done once each; verified by identity defect only.
- One frequency per case. Linux only. Shared host, so timings are indicative.

## Scope of this approval

Approved: the research record; the factorial at 800 panels; the 2,144-panel reproduction; the magnetic series, sign conventions and scaling; the 65-row bound; the ferrite saving.

Not approved: counting petal_850_800 as within the condition limit without the caveat above; any statement that the quarter allowance meets the 1e-10 field limit in general; acceptance on sampled or residual checks alone; any product, default or threshold change.

## Suggested next questions

1. The single calibration scale spans blocks whose sizes differ by about 2,000. A per-block or per-channel scale would make the allowance mean the same thing regardless of which rows happen to be sampled, and might remove both the cost anomaly and the seed sensitivity.
2. The condition estimator undershoot is small but lands exactly at the gate. Worth a separate, product-side look by the owner of that code.
3. Tiny-core blocks need at least one validation row each if the sampled check is ever to carry weight.
