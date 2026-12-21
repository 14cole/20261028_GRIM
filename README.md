# G2D-0037 · Where the field error comes from

21 December 2026 · Linux research on [9031e3af](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4) · Independent confirmation pending

**Keep the current defaults and limits.** The strongest result is the combination of weighted fitting and one selective correction of the retained solve. It passed all 20,938 delivered columns on the original 29 requests. A different fit seed and a finer mesh exposed limits. This evidence supports more testing of how the solver controls error. It does not establish a performance improvement or justify promoting weighted fitting.

[Method and limits](ANALYSIS.md) · [Reproduction](REPRODUCE.md) · [Full audit](audit.csv) · [Field contributions](attribution.csv) · [Block re-solves](substitution.csv) · [Additional cases](extensions.csv) · [Timings](timing.csv) · [Cylinder](cylinder.csv) · [Mesh ladder](resolution.csv)

## Original 29 requests

Each arm used both polarizations at 361 angles on each mesh. Each column was checked on all rows against the identical-mesh dense matrix. Counts in a row may overlap. The controls reproduce the [previous study](https://github.com/14cole/20261028_GRIM/tree/a896bcf9fb87321e90622004015672d26a7abf22) exactly.

| Method | Clean requests | Physical over 1e−12 | Equilibrated over 1e−12 | Field over 1e−10 | Worst field |
|---|---:|---:|---:|---:|---:|
| Stock | 17/29 | 186 | 5,163 | 1,525 | 1.04e−8 |
| Buried source weighting and selective correction (Nq) | 23/29 | 0 | 1,987 | 269 | 3.43e−9 |
| Existing weighted fit (W) | 26/29 | 0 | 652 | 443 | 6.05e−9 |
| Weighted and selective correction (Wq) | 29/29 | 0 | 0 | 0 | 6.12e−11 |

The largest cell contribution to the field error in every stock case that missed the field target involved the same buried source density. Yet replacing just the largest contributing list with exact values **quadrupled** the skewed body's VV error. Other errors had partially canceled it. The [field decomposition](ANALYSIS.md) recovers the signed measured differences to within 9.72e−14 of channel peak. This rules out a simple policy of repairing the largest single contribution.

After weighting, the remaining problems were largely errors in solving the represented matrix. Wq spends one additional inverse application on selected internal columns, with no extra operator assembly. It changed columns on only five of the 29 requests and retained the same ranks, storage and coefficient counts as W throughout. The median changes from stock in operator storage and the sum of the coefficient counters were +0.87% and +1.41%. Maxima were +3.69% and +4.07%. These small systems do not settle scaling.

## Stress tests

**Sampling.** On four difficult requests and two additional fit seeds each, W missed 1,304 equilibrated and 899 field checks. Wq passed both backward-error checks on all 5,776 columns but left 16 field misses in test24 with seed 3, peaking at 1.12e−10. The product normally keeps this seed fixed. All primary runs used the normal fit seed.

**Refinement.** Doubling the panels on lobes0 cleared the stock field discrepancy but left 722 equilibrated failures. Both W and Wq passed. The finer skew2 geometry reached a condition estimate of 1.68e6, above the existing 1e6 limit, even with dense LU. Diagnostic Wq reduced stock's 638 field misses to 146 and peak discrepancy from 2.86e−7 to 6.07e−10. Both Wq backward errors passed, which did not guarantee field agreement. Keep this case rejected.

**Physical reference.** The independent two-interface cylinder series uses the same physical parameters with a circular boundary. Increasing the number of panels from 288 to 576 reduced both polarizations' errors by approximately four across all methods. At 576 the relative errors were 8.48e−5 VV and 1.56e−4 HH. Those physical discrepancies dominate the solver differences. On the primary grid, even stock stayed within the exploratory 0.00001 dB and 0.00001° differences from same-mesh dense LU. That comparison cannot certify those tolerances against the true smooth geometry or at a deep null.

## Cost on this Linux host

All 41 fresh-process timed results were bit-identical to their corresponding audited fields. The runs were single-threaded in rotated order. The third and fourth columns separate the existing weighted fit from the added correction. The differences between W and Wq are small compared with run-to-run variation.

| Case | Stock median | W median | Wq median | Stock → Wq peak RSS, median | Repetitions each |
|---|---:|---:|---:|---:|---:|
| lobes0 | 4.625 s | 4.789 s | 4.798 s | 199.0 → 200.8 MiB | 4 |
| skew2 | 5.087 s | 5.156 s | 5.185 s | 210.1 → 211.1 MiB | 4 |
| test24 | 5.905 s | 6.094 s | 6.110 s | 240.1 → 240.4 MiB | 3 |

The combined median cost was 1.9–3.8% above stock, with less than 1% change in median peak memory. There is no demonstrated speedup. The measurement covers three small systems. Larger, threaded and native Windows costs remain open.

## The two exceptions require different fixes

The [exception replays](raw/misses.gz) repeated the measured fields exactly. With seed 3 on test24 the VV field discrepancy was overwhelmingly due to compression. Solving the represented matrix H by equilibrated LU still gave 1.12e−10. Substituting the leading interaction list brought it to 1.23e−11. On the finer skew2 mesh the retained solve contributed up to 6.55e−10 while the far lists contributed 7.03e−11. Dense solution of H brought the difference to 7.03e−11. The condition check still failed. Neither case supports relaxing the limits.

More consequentially, the **dense** VV field of skew2 changed by 12.84% of the earlier peak going from 328 to 656 panels per boundary, then by 3.16% from 656 to 1,312. The estimated condition increased from 0.826 million to 1.68 million to 3.40 million. Raising the degree on the original polygon also failed the condition check and did not reproduce the fine polygon. In lobes0 the corresponding VV changes were 0.0393% and 0.0098%. The [mesh ladder](resolution.csv) measures sensitivity. It does not give the exact error against the continuous geometry. All these mesh comparisons use the earlier grid as the denominator for successive P1 refinements.

## Decision and next evidence

1. Prioritize the skewed, high-contrast physical problem. Separate polygon approximation from basis error on a fixed boundary. Compare adjacent frequencies and an independent converged reference. Retain condition refusals.
2. Test selective solve correction against new material families and the larger desktop cases before any proposal. Evaluate memory accounting, repeated reconstruction and fallback explicitly. Where the operator dominates, compare coordinated changes across interacting lists on the whole solution.
3. Hold one-sided weighting, automatic promotion and isolated largest-list repair. Preserve all production limits. Do not expose a user setting.

All 265 archived process records, rotated timing checks and eight focused tests are documented in [the reproduction guide](REPRODUCE.md). This package has no production patch and schedules no work. Independent review should use the pinned inputs and check the signed decomposition, both outliers and end-to-end cost.
