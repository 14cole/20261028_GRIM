# G2D-0029 · Concentrated truncation error and bounded repair

[All-row comparisons](audit.csv) · [Timing pairs](times.csv) · [Local repair](scripts/salvage.py) · [Earlier 48 misses](https://github.com/14cole/20261028_GRIM/blob/ab7a27b0d47091e4bdc805cd0685addfe98812c3/G2D-0028-v001-sampling.md)

## Two different questions

Can we prevent an error on an unsampled equation during construction? Can we recover inexpensively when validation *does* observe a localized error? The first experiment changes the SVD rank policy. The second leaves it alone until the original solver rejects. Neither establishes a general release criterion.

## 1. Concentration in the final SVD

The coating investigation uses 9031e3af with the two G2D-0023 research overlays and weighted fitting throughout. The follow-up guard is absent. On the P3 skew coating at 1 GHz we repeated all 361 VV and HH incidences, batch width 27, validation draw 777. In the worst HH column, the 281 × 1,125 far list at tree node 22 contributed 1.003 times the magnitude of the total residual at equation 2819. Contributions have phases and can cancel. The same list dominated the worst VV equation. In a separate attribution probe, tightening only the final SVD tail tenfold cleared all 48 misses. This may also change subsequent levels' rank guesses. It is evidence of sensitivity to truncation, not a proof that cross interpolation contributes zero.

The row variant uses the original Frobenius tail allowance T for each scaled far list with m output rows. For a proposed rank r, the squared discarded norm of row i of the SVD approximation is the sum over omitted modes j of σⱼ² |Uᵢⱼ|². Require this sum to be at most T²/m. Use the right singular directions for transposed cross fits. Bound the furthest omitted modes together by at most half the row budget in norm and expand only the intervening modes, in reverse order. A violation retains the offending mode and all larger ones. This is conservative and may keep extra modes. It bounds truncation of an already fitted list, with no access to the dense reference. It cannot bound cross approximation, unscaling, conditioning or the complete physical field. The same criterion applies to small directly evaluated SVD lists. Existing sampling, memory ledgers, rank/storage rejection and release thresholds remain active.

The [property checks](observations/properties.json) exercise complex skinny, wide, localized and spread factors over four scales. All 240 cross and 240 direct recompressions respected the scaled row budget within rounding. No rank decreased relative to recompression of the same input. Whole-system ranks can change in either direction as later sampling changes.

### Same-mesh dense LU comparisons

Nine requests per arm with 722 columns each. This count includes two resolutions of one cylinder, a repeated family of skewed coatings and a condition-gate failure retained for diagnosis. Seven of nine requests passed every comparison with the row rule. Each line below covers 6,498 columns. The direct-LU reference used uncompressed right-hand sides. Every compressed solution was independently applied to its matching dense operator on all rows. Counts in the three error columns may overlap.

| Final fit | Physical over 1e−12 | Equilibrated over 1e−12 | Field over 1e−10 of peak | Median retained change |
|---|---:|---:|---:|---:|
| Original weighted | 48 | 920 | 448 | reference |
| Row budget | 0 | 0 | 432 | +2.46% |
| Tenfold smaller SVD tail | 0 | 26 | 428 | +4.37% |

* The original 48 physical misses vanished. At the 768-panel concentric dielectric ε=400 case, 361 equilibrated misses fell to zero with the row rule and to 26 with tenfold smaller tail. Retaining just one extra direction or using a fourfold larger row budget left all 361. The magnetic skew variant cleared 198 equilibrated misses under the row rule. No originally passing request became a failure in these nine.
* An asymmetric ε=900 grain passed the condition and residual gates yet still failed the field comparison on 126 columns, maximum about 2.31e−10. A P2 offset oval failed the condition gate even in dense LU and contributed 306 other row-rule field misses. It remains a failed request. We did not change production rejection behavior. Small errors sometimes increased, for example on the magnetic case.
* The worst row-rule differences were 1.77e−8 dB and 1.60e−7 degrees, both inside the exploratory criteria. No observation reached −80 dB. These observations cannot establish deep-null phase accuracy. On the concentric family the analytic relative VV error fell from 3.323e−4 to 8.290e−5 as sides doubled from 384 to 768, and HH fell from 2.993e−4 to 7.515e−5. Dense and all three variants agree to those digits. This supports second-order convergence on that family only.
* The rule often changed many lists, including 109 of 112 on the skew coating. The largest retained storage increase was 5.83%, coefficient requests 4.13% and maximum rank 36.2% on the grid. Selection acts on singular directions and is not generally sparse in lists. The asymmetric counterexample rules out automatic promotion.

## 2. The distinct airfoil rejection

This study uses clean main 9031e3af, standard fitting, no earlier overlays. [Persistent's diagnostic](https://github.com/14cole/20261028_GRIM/blob/c2187d4f98d984637398f47eedca12d18ac4fcfb/orchestration/evidence/records/windows/G2D-0019-v001-rejection.md) supplied the geometry, 8 GHz, P1, 22,794 unknowns, first validation draw 1108550776434041670, 12 GiB and four threads. The portable input hash matched. The Linux HH operator rejected on the same zero-based row 10051, scaled 1.759e−11 against 1e−11 (Windows 1.539e−11). This is an assembly check before angular solves. The different Linux and Windows error magnitudes require independent validation. A separate row-rule probe stopped after operator validation. It passed at 1.767e−12, with HH maximum rank 65 → 105 and combined block storage 1,080,258,160 → 1,179,486,944 bytes. These are block payloads, distinct from the global ledger and RSS.

A second Linux probe attempted one exact-list repair **only on a real rejection**. Find the largest physical discrepancy in the failed holdout and the largest absolute row-sum contribution from a low-rank list. Require at least 80% and at most 524,288 entries. These are exploratory bounds chosen after inspecting the case. No equation number, frequency or material enters selection. Query the exact block with its original oracle, reserve the entire replacement before releasing any old storage, verify all existing payloads, rebuild indexes and norms, verify again, rerun the failing check, then run two more 128-row HH holdouts and restore and retest the original draw. No new numerical tolerance or storage allowance. One repaired list, no subsequent repair loop.

* The 356 × 1,069 rank-16 list at node 140 accounted for 97.69% of the physical discrepancy. It required 380,564 exact coefficients. Payload grew by 5,724,224 bytes (5.46 MiB). The research ledger conservatively charged the entire 6,097,608-byte replacement. Original HH scaled error fell to 1.872e−12. The two additional draws gave 8.330e−13 and 1.127e−12. Verification and replacement took 2.80 s. Three additional HH sample passes requested 8,752,896 coefficients, bringing total local work to 6.50 s. The unmodified shared assembly counter excludes these extra queries.
* This prototype operates only before factorization in a disposable process. It is not a general repair mechanism for a pre-existing factor or a spooled partner. The operator norm was recomputed and the original random draw was restored. Initial calibration passed before replacement and was not separately rerun afterward. A release candidate must revalidate all affected calibration evidence, account for retry work, preserve CRC provenance, invalidate any stale downstream state and fail closed on a repeated failure, cancellation, multiple defects, changed layouts, or insufficient memory. Unsampled damage cannot trigger this path.

### Returned airfoil fields

The [repaired solve](observations/air-repair.json) and [unmodified fit on a different validation draw](observations/air-control.json) completed with cpu_hmatrix and passed the normal quality gate. Condition estimates were about 77,772. Across 722 fields VV was identical and HH differed by at most 3.7051e−12 of channel peak. Maximum magnitude and phase differences were 2.33e−9 dB and 1.05e−8 degrees. Both use the same underlying hierarchical method. No 8 GHz dense-LU reference, independent mesh convergence or deep-null check is claimed. Assembly diagnosis here concerns the deterministic replay of one draw. It supplies no rejection rate estimate.

Single illustrative Linux runs were 130.52 s and 2,460 MiB for the repaired solve, 120.93 s and 2,526 MiB for the separate clean control. The repaired run partly overlapped smaller probes. The clean control used draw 777 and never needed recovery. These numbers do not establish a speed or peak memory difference. The unmodified failing path was stopped at the rejected check on Linux, and the Windows owner observed a terminal refusal. Use the repair as a candidate for avoiding that fallback, subject to independent review.

## Cost of the row rule on ordinary solves

Two fresh pairs per case, original then row, then reversed. No concurrent solver, no dense audit buffers during timing. All eight field hashes, request counts and rank summaries matched the corresponding audits exactly. Times below are median solver wall (range), assembly then factorization in seconds and process peak RSS in MiB.

| Case | Original | Row rule |
|---|---|---|
| Skew coating P3, four threads | 20.89 (20.41–21.38), 13.29, 1.63, 418.5 MiB | 20.16 (20.15–20.16), 12.59, 1.57, 419.0 MiB |
| Dielectric cylinder 768 P1, one thread | 14.63 (14.58–14.69), 8.64, 1.61, 308.4 MiB | 14.66 (14.63–14.69), 8.65, 1.61, 312.9 MiB |

Timings are too few for a general speed claim. The result supports inexpensive error reduction on these two workloads. It also shows small retained and peak memory costs. Do not apply the row policy universally. Prioritize independent challenge of the bounded local repair because it avoids extra work on already accepted assemblies. Repeat with fresh failures across asymmetric materials and multiple frequencies, and compare affected solutions against same-mesh dense LU at tractable sizes. Keep accuracy, condition and memory limits intact.
