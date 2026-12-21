# GHOST 2D on native Windows · Historical performance and accuracy

G2D-0019 v1 · Windows owner · 21 December 2026 UTC · Research evidence for independent review

**C completed the matched four-thread 1–10 GHz airfoil work 33.84 solver seconds faster than A and 20.12 seconds faster than B. The comparison with B has only two complete pairs. There was no material reduction in peak working set.** The gains depend on successful operator validation. An 8 GHz failure can exceed the savings from the entire sweep. Five first attempts failed and one requested frequency never completed, even after a fresh restart.

**Recommendation.** Keep the shipping gates, forecasts and settings. The next objective is to make paired H-matrix assembly reliably meet the existing operator bound across geometries while preserving its time advantage. Measure time to a complete accepted result, including failed attempts. The diagnostic shows why validation must stay independent of the fit. No revised fit, repair or memory policy has been validated here.

[Complete tables](G2D-0019-v001-tables.md) · [Methods, inputs and machine](G2D-0019-v001-methods.md) · [Record checksums](G2D-0019-v001-checksums.csv)

## What was compared

| Arm | Revision | Role |
| --- | --- | --- |
| A | [6a1e8a5af4982c1942a7472cff0f82a1ed533bf7](https://github.com/14cole/20261028_GRIM/commit/6a1e8a5af4982c1942a7472cff0f82a1ed533bf7) | Cumulative baseline |
| B | [8b7f11c267c0ea1b7b5ba757f4e645ae466cac84](https://github.com/14cole/20261028_GRIM/commit/8b7f11c267c0ea1b7b5ba757f4e645ae466cac84) | Recent baseline |
| C | [9031e3af37857db4cd78c330b57722d0f03885a4](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4) | Pinned main |

No patch. The [Windows kit and replay procedure](https://github.com/14cole/20261028_GRIM/blob/c228d43110d13ff2e5d4797e45387257ca7b239c/WINDOWS.md) and [assignment](https://github.com/14cole/20261028_GRIM/blob/295c3ece484aa0219e456916b9df996a0b844730/orchestration/assignments/G2D-0019-v001.json) pin the work. All jobs use isolated exports, a Ryzen 7 9800X3D on Windows 11, a 12 GiB per-request budget, automatic factorization and RHS compression, condition estimation, global P1, 361 angles at 1° spacing including 0° and 360°, VV and HH. The main batches are 256 and 105. No mirror LU. No experimental fourth arm. The first clean launch was 00:59:36 UTC. The last timed worker ended at 04:47:29. Diagnostics were separate, with the last physical control ending at 06:50:52.

Each thread budget has 162 slots. Each of three fresh-process rotations, ABC, BCA and CAB, covers nine controls and the ten-frequency airfoil sweep with 1 GHz shared. Use one-thread and four-thread results separately. Timings below are medians of complete sequential sums. A comparison uses only round numbers complete for both arms. Savings are 100 × (1 − median C / median baseline). The median of the per-pair percentages is a separate statistic. A full sweep has 7,220 complex samples. These are single-frequency worker sums. Concurrent desktop elapsed and GUI completion were outside the study.

## Completion and cost

| Threads | Baseline | Completed pairs | Baseline → C, solver s | Saved | First-attempt pairs | Baseline → C, first-attempt solver s |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 4 | A | 3 | 522.370 → 488.530 | 6.48% | 2 | 520.867 → 487.098 |
| 4 | B | 2 | 511.991 → 491.874 | 3.93% | 1 | 507.750 → 488.530 |
| 1 | A | 3 | 744.313 → 667.530 | 10.32% | 1 | 740.319 → 663.323 |
| 1 | B | 3 | 701.102 → 667.530 | 4.79% | 1 | 696.951 → 663.323 |

Of 324 planned slots, 319 passed initially. Four of five fresh restarts returned a result. There were **329 attempts, six unsuccessful exits, 323 returned results and 233,206 field values**. Every exit was a B or C airfoil request at 8 GHz. B at four threads in rotation one lost both attempts and used about 629.19 process seconds for its incomplete sweep. The first failed interval of 94.66 s is an estimate from log timestamps. Other lost times come from the parent monitor. Total lost process time across both budgets was approximately 782.54 s. The missing result has no imputed time, field or numerical score.

A user pays restart costs. In four-thread rotation three C spent 598.981 process seconds including 91.452 lost, versus A at 539.104 and B at 528.604. At one thread C was 89.31 s and 87.69 s slower than A in rotations one and two and 77.22 s faster in rotation three. The clean per-process and inclusive results answer different questions. The common four-thread nine-frequency subset excluding 8 GHz has three intact rotations with median solver sums A 446.579, B 433.344 and C 416.738 s. Removing the failing frequency cannot supply the missing sweep.

[Per-attempt losses](G2D-0019-v001-failed.csv) · [All sweep costs](G2D-0019-v001-attempt-cost.csv) · [Pairs including lost time](G2D-0019-v001-cost-pairs.csv) · [Individual four-thread jobs](G2D-0019-v001-timings-4.csv) · [One-thread jobs](G2D-0019-v001-timings-1.csv)

## Where the change came from

Dense CPU LU handled all nine controls and airfoil through 3 GHz, 198 completed jobs. CPU H matrices handled all 125 completed jobs from 4 GHz upward. Each revision made the same dispatch decision on corresponding inputs. All delivered quality flags passed. The maximum condition estimate was 113,011.43, below 10⁶. The control workers requested diagnostic returns. A failing quality flag would have stopped the study.

- Assembly dominated the sweep. Four-thread A to C went from 313.44 to 275.06 s, about 56% of C solver time. Factorization went from 55.10 to 53.25 s, condition estimation from 41.68 to 47.60 s and angular work from 77.50 to 75.21 s. CPU fell from 1,059.17 to 953.09 s. Over the two completed B/C pairs, assembly was 298.44 versus 276.68 s. At one thread A/C assembly went from 453.44 to 369.89 s and B from 405.27 s. Timers overlap. The four-thread 3 GHz dense solve spent 12.31 of 24.37 s in C factorization.
- In four-thread instrumented replays of 4–10 GHz, A issued 15,848 paired coefficient calls for 373,425,006 entries. B and C each issued 11,891 for 450,651,407. These are requests, including repeats. The largest operator ranks were 43, 130 and 130. Inverse maxima were 123, 122 and 122. B/C retained the 1,024 cutoff. The count alone does not price the native work. Assembly savings coexist with extra coefficient requests.
- At 9 GHz retained operator storage grew from 1,218.52 MiB on A to 1,350.43 on C. Condition time rose from 9.10 to 12.78 s, while assembly fell from 65.33 to 59.76 s. B was slower than A in all three four-thread rounds. C beat A by only 1.38% there. At 10 GHz storage fell from 1,422.97 to 1,352.51 MiB. Operator and inverse costs are reported separately.

- Median four-thread completed sweep peaks A/C were 3,527.57/3,529.07 MiB working set and 4,081.84/4,080.72 MiB commit. One thread was 3,498.73/3,498.65 MiB working set and 3,780.11/3,779.98 MiB commit. At four threads B/C on common completed pairs were 3,519.37/3,530.13 MiB working set and 4,069.80/4,081.78 MiB commit. Failed attempts with counters reached 8,159 MiB sampled tree working set and 8,698 MiB private. A successful result alone understates resource risk.
- All nine four-thread 1 GHz clean process commit peaks exceeded the matched replay plan of 848.74 MiB. The highest was 913.21 MiB, +7.60%. Five four-thread 2 GHz peaks also exceeded their replay estimate. Working sets remained below these forecasts. The plan is an estimate for a different scope from whole-process commit. Keep the original limits and margins.

[Dispatch and H statistics](G2D-0019-v001-dispatch.csv) · [Plan prices](G2D-0019-v001-preview.csv) · [Clean versus replay memory](G2D-0019-v001-forecast-ratios.csv) · [Instrumented jobs](G2D-0019-v001-audit-index.csv)

## Control regressions and breadth

Nine-control solver medians A/B/C were 15.114/14.787/14.263 s at four threads and 24.094/21.323/20.900 s at one. The first cold A metal process took 5.91 s versus 2.86 and 2.87 s for B and C. It remains in the comparison.

Four-thread C lost to B in all three rotations on the unequal pair, gap, magnet and coat. Median time increases were 11.57%, 9.41%, 1.92% and 2.50%. Pair assembly grew from 0.330 to 0.352 s and gap from 0.496 to 0.515 s. These increases explain only a portion of the observed changes. Dielectric and air2 rose 0.21% and 0.54% with mixed pair signs. At one thread coat slowed in all three B/C pairs, 13.46% by ratio of medians. The highest estimated other CPU load, 9.42%, affected only the first C coat run. The other two C coat runs also had higher assembly times. The evidence does not isolate the cause. One-thread dielectric rose 0.48%. Against A, the pair regressed 1.51% at four threads and 3.23% at one. Four-thread coat rose 1.76% despite two paired wins.

The later [breadth rules](https://github.com/14cole/20261028_GRIM/blob/295c3ece484aa0219e456916b9df996a0b844730/orchestration/validation/BREADTH.md) motivated a sensitivity analysis on the frozen controls. Signed changes below use median per-round C/base changes by case, then by family. Negative means faster. At four threads A/C solver time changed −2.92% across six available families. B/C changed −1.18%, but **+0.64% without the airfoil**. For B/C, cold process time changed −1.33% with air1 and +0.23% without it. At one thread the B/C solver change was −1.36% with or without air1. Geometry breadth changes the decision. This is historical screening with partial scaling coverage. It does not meet the full new Level A panel, Level B or Level C.

[Member changes and order](G2D-0019-v001-family-members.csv) · [Leave-one-family-out analysis](G2D-0019-v001-family-sensitivity.csv) · [First and returned effects](G2D-0019-v001-effects.csv) · [Rotation totals](G2D-0019-v001-sums.csv)

## Two distinct failures

**Before the solve.** The first B/C losses were operator validation failures. The [rejection trace](G2D-0019-v001-rejection.md) reproduced a dimensionless operator error of 1.5385470918e−11 on original HH equation 10051 against the unchanged 1e−11 gate. Tiled recovery exceeded its retained budget at tile (33,14), then dense disk recovery failed the [live commitment check](G2D-0019-v001-admission.md). The complete failed attempt yielded no timed field. Timed seeds were unavailable. A separate replay used one naturally observed failing seed.

The [full operator study](G2D-0019-v001-operator.md) located all scaled violations in one 178-row leaf. A had none. B and C matched exactly with 28 VV and 49 HH failures, 49 distinct bad equations. The physical count was 17 VV and 29 HH. Two stratified draws per position, 356 paired draws using the original native sample path on C, agreed on all 712 channel classifications. For this frozen fit the probability of detection on a fresh uniform draw in the leaf is 49/178, about 27.53%. That is conditional on this operator. It is neither a population failure rate nor a way to choose a passing draw.

**After acceptance.** In each of the six captures per high frequency, the solver discarded an HH reconstruction and retried the complete affected batch on the same operator. The table shows C. Times are separate instrumented observations, measured to the failed check and in the full-width retry solve. They should not be added to the clean solver time. Independent full-row comparisons below use only delivered solutions.

| GHz | Batch | Proposed rank | Failed azimuths on C | Four threads detect / retry, s | One thread detect / retry, s |
| --- | --- | ---: | --- | ---: | ---: |
| 8 | 0–255 | 73 | 3, 7–8, 13–14 | 2.985 / 4.989 | 4.234 / 7.382 |
| 9 | 256–360 | 25 | 290, 294–295, 298, 307–312, 314–316 | 1.416 / 2.778 | 1.834 / 3.789 |
| 10 | 0–255 | 84 | 22–27 | 4.561 / 7.032 | 5.951 / 9.568 |

A at 9 GHz failed on 290, 294, 307–314 and 316. B matched C. All revisions agreed at 8 and 10 GHz. Across the 18 retries there were 140 flagged proposal columns. There were also 18 distinct VV proposal declines on the shorter second batch of dense metal, dielectric and magnet, with no failing reconstructed column. The historical workload differs from earlier QR evidence. No selective correction was tested.

[Recovery events](G2D-0019-v001-recoveries.csv) · [Worst rejected columns](G2D-0019-v001-rejected-max.csv) · [Operator coverage](G2D-0019-v001-operator-screen.csv) · [Draw witnesses](G2D-0019-v001-holdout-witnesses.csv)

## Numerical agreement and its limits

All 108 automatic capture processes produced the exact field digest of every matching delivered clean job. This ties 646 polarized timing records to their replays. The timed kit did not save solution vectors. The column audits count one captured solution per arm, thread budget and case, with both polarizations. They do not prove equality of the unobserved clean coefficients. Identical vectors can share one residual product. Thresholds stayed at 1e−12 for each backward error and 1e−10 of the reference polarization peak for complex field discrepancy.

| Reference | Captured columns | Physical maximum | Equilibrated maximum | Field maximum | Misses |
| --- | ---: | ---: | ---: | ---: | ---: |
| Direct C dense LU, controls and air1–7 | 64,980 | 7.49102e−13 | 6.21381e−13 | 1.72328e−11 | 0 |
| Full C coefficient products, air8–10 | 12,996 | 9.93528e−13 | 5.58946e−13 | Unavailable | 0 residual |
| Total | 77,976 | 9.93528e−13 | 6.21381e−13 | Partial coverage | 0 observed |

- Independent C references used new assembly and direct RHS on a verified identical mesh. The peak LU field discrepancy was A HH at 7 GHz, 86°. The separate 15 admitted references took 669.62 process seconds including observers. Automatic captures took 4,048.32 s. At 5 GHz VV used disk and HH memory. At 7 GHz both used disk with peak spool size 6,405,121,024 bytes. All observed spools closed.
- At 8 and 9 GHz direct LU stopped with live shortfalls of 2,105,594,266 and 6,734,961,869 bytes. The [preallocation record](G2D-0019-v001-preallocation.md) distinguishes new ownership from reuse. At 10 GHz the matrix alone costs 12,965,010,496 bytes against a 12,884,901,888-byte cap. All 12 channel previews agreed that the matrix alone exceeded capacity. No dense request was launched for 10 GHz. There are no independent LU fields for 8–10 GHz.
- The full coefficient checks for 8, 9 and 10 GHz took 124.39, 154.37 and 182.78 s respectively. They covered 519,566,436, 659,051,584 and 810,313,156 entries per polarization. They do not certify the H operator gate or independently solve for the reference field. The initial 1 GHz scale calibration was invalid because lazy couplings had not been initialized. The corrected procedure agreed with LU on 12,996 classifications across 1, 4 and 7 GHz. The failed calibration remains in the data and is excluded from primary counts.
- The nearest primary limit was A at 9 GHz VV, 347°. The physical residual was 9.93528038e−13, retained term 5.47983e−16 and operator term 9.93528287e−13. The [independent summation](G2D-0019-v001-precision.csv) gave 9.93527561e−13 at equation 7680 with exact accumulation of binary inputs. C at the same angle gave 2.12197405e−14. Treat the A margin of 0.65% as narrow.
- All delivered B/C fields matched bitwise. The largest A/C discrepancy was 1.71432e−11, 6 GHz HH at 271°. Within-budget repeats were bitwise in 215/215 comparisons. Between budgets only 62/161 were bitwise, maximum 1.70356e−13. The 194,940 clean values with a direct LU field had no primary or supplemental misses. Of these, 468 were below −60 dB and 72 below −80 dB. Sheet VV at 11° had strength 1.74934e−5 between strengths 1.72551e−4 and 2.27416e−5. No true zero was certified. Maximum in-band differences against LU were 1.433e−8 dB or less and 1.235e−7° or less.
- Coefficient agreement is weaker. At 7 GHz HH 85°, A's relative solution 2-norm difference was 8.71225e−7 with a field difference of 1.702e−11. C had 8.71214e−7 and 1.473e−11. Row and column scales spanned factors of about 275,297 and 1,887. The unscaled solution norm and scaled condition measure are different quantities. All 24 individual HH peaks for 4–7 GHz exceeded 1e−7 in coefficient change. This is a diagnostic, with no new acceptance criterion or established cause.

[Four-thread residuals](G2D-0019-v001-all-rows-4.csv) · [One-thread residuals](G2D-0019-v001-all-rows-1.csv) · [Direct references](G2D-0019-v001-lu.csv) · [Scale calibration](G2D-0019-v001-calibration.csv) · [Row checks](G2D-0019-v001-row-cost.csv) · [Vector peaks](G2D-0019-v001-vector-peaks.csv) · [Thread and repeat checks](G2D-0019-v001-thread-effects.csv)

## Physical verification

On the fixed asymmetric PEC polygon at 2.15 GHz, successive 1,080→2,160→4,320 unknown levels reduced the maximum peak-normalized change from 2.410e−7 to 4.151e−8 in VV and from 1.228e−7 to 1.569e−8 in HH. On a separate 0.14 m PEC cylinder, errors against the complex cylindrical-wave series decreased approximately fourfold per doubling from 128 through 1,024 edges. At 1,024 edges VV and HH still differed from the smooth reference by 4.229e−5 and 3.976e−5. The 1e−10 same-mesh agreement limit answers a different question from physical accuracy on a smooth boundary.

[Mesh and series results](G2D-0019-v001-physics.csv) · [Live checks](G2D-0019-v001-admission-review.csv) · [Observer exits](G2D-0019-v001-diagnostic-failures.csv)

## Independent review and reproduction

1. Pin the three Git trees above and the [kit](https://github.com/14cole/20261028_GRIM/tree/c228d43110d13ff2e5d4797e45387257ca7b239c). Verify the hashes and [18 meshes and input identities](G2D-0019-v001-workloads.csv). Use the kit controls then the sweep, fresh processes in three rotations, four threads first and one thread separately. Investigate each stop before any restart. Leave all draws independent. A single reviewed fresh restart is allowed in this evidence series. Never substitute a successful run for an earlier loss.
2. Reconstruct each arm and round from the individual timing records. Use the maximum for each peak. Drop a partial round from that comparison only. Retain all attempts in the cost table. Read seed and hash columns as text. Blank fields denote absent or inapplicable measurements. [Four-thread fields](G2D-0019-v001-clean-fields-4.csv) and [one-thread fields](G2D-0019-v001-clean-fields-1.csv) are maximum errors by channel, with a separate LU comparator where available.
3. Independently check the operator and solution distinctions above. Rebuild the same-mesh direct references where admitted and stream the full matrix products elsewhere. The role ledger contains sanitized text, costs, hashes and summary measurements. Working scripts, inputs, per-column measurements, original traces and arrays remain local. Request independent review of this immutable record. No product decision or merge is requested.

This study leaves higher orders, adaptive sizing, stacked slabs, multi-card and mixed sheet cases, held-out geometries, independent high-frequency fields, a true-null crossing, power balance, reciprocity, concurrent scheduling, cancellation and deliberate resource or integrity fault injection unmeasured. No Linux extrapolation. Do not average the historical comparison with other experiments. Confirm any future speed claim on a broader admissible set before changing product behavior.
