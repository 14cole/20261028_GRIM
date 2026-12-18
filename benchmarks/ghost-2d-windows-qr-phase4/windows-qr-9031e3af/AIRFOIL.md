# Airfoil verification from 1 to 10 GHz

[Engineering report](README.md) · [Each frequency](tables/airfoil.md) · [All isolated comparisons](tables/air-costs.md) · [Discarded trials](tables/attempts.md) · [All recovered batches](tables/recovery.md) · [Four threads](tables/series.md) · [One thread](tables/series-one.md) · [Fit checks](tables/series-follow.md) · [Single-frequency cost](tables/timing.md)

## What the solver delivered

Every test here uses the original airfoil, frequency-dependent meshing, P1, 0° through 360° by one degree, both channels, a 256 + 105 split, strict quality checks and condition estimation. The common four-thread matrix of four paths and ten frequencies has **28,880 returned columns. All pass P, E and F** against identical-mesh dense LU. This count excludes additional controls, pilot and thread repeats, and all timing arms. The largest dense-normalized errors across the ten frequencies are below.

| Fit and reconstruction | Pol | P | E | F | Relative coefficient L₂ |
|---|---|---:|---:|---:|---:|
| Standard auto | VV | 2.466e−13 | 3.071e−13 | 3.672e−12 | 9.483e−11 |
| | HH | 1.964e−13 | 9.886e−14 | 4.455e−12 | 4.326e−9 |
| Standard support | VV | 2.466e−13 | 3.071e−13 | 3.672e−12 | 9.483e−11 |
| | HH | 1.417e−13 | 8.872e−14 | 3.468e−12 | 1.459e−10 |
| Weighted auto | VV | 3.159e−14 | 2.420e−14 | 4.223e−12 | 2.082e−11 |
| | HH | 3.516e−13 | 3.997e−14 | 3.763e−12 | 4.326e−9 |
| Weighted support | VV | 3.158e−14 | 2.420e−14 | 4.223e−12 | 2.082e−11 |
| | HH | 1.569e−13 | 2.371e−14 | 1.355e−12 | 5.277e−11 |

The separate coefficient norm is diagnostic. The 1e−10 field limit applies to the peak-normalized complex output. The dense LU and compressed solves share the same geometry and discretization at each frequency, so these measurements cannot certify continuum accuracy. The airfoil input also produces a solver warning about four nodes with more than two connected primitives. The original geometry and warnings are retained.

### One-thread comparison across the full band

The corresponding 1–10 GHz set at one thread also passes all three checks on **28,880 columns**. The following maxima are calculated from its own audit entries. Separate dense assemblies at 1–9 GHz can differ slightly with thread budget. This can change a final digit of a normalized error even though the delivered compressed vectors match. The 10 GHz reference is [shared as described below](#one-thread-10-ghz-dense-admission).

| Fit and reconstruction | Pol | P | E | F | Relative coefficient L₂ |
|---|---|---:|---:|---:|---:|
| Standard auto | VV | 2.4664e−13 | 3.0707e−13 | 3.6718e−12 | 9.4833e−11 |
| | HH | 1.9643e−13 | 9.8864e−14 | 4.4553e−12 | 4.3264e−9 |
| Standard support | VV | 2.4664e−13 | 3.0707e−13 | 3.6718e−12 | 9.4833e−11 |
| | HH | 1.4175e−13 | 8.8717e−14 | 3.4687e−12 | 1.4583e−10 |
| Weighted auto | VV | 3.1585e−14 | 2.4199e−14 | 4.2231e−12 | 2.0816e−11 |
| | HH | 3.5158e−13 | 3.9966e−14 | 3.7630e−12 | 4.3263e−9 |
| Weighted support | VV | 3.1585e−14 | 2.4198e−14 | 4.2227e−12 | 2.0816e−11 |
| | HH | 1.5694e−13 | 2.3705e−14 | 1.3541e−12 | 5.2771e−11 |

### Independent 9 GHz thread check

Fresh single-thread solves and an independent single-thread dense assembly and LU reproduce the four-thread result for all four paths. All **2,888** additional column comparisons pass. The compressed solution, excitation, retained residual and output field fingerprints agree across budgets. The largest one-thread P, E and F are 7.015e−14, 1.183e−13 and 2.451e−12. Ordinary QR retries the first HH batch under both fits. Support avoids it under both fits. This check also covers the remaining 105 HH directions where the weighted coefficient regression is largest. [One-thread audit](results/columns/air9t1-lu.csv.gz) · [Cross-budget results](results/thread_pairs.csv)

### Independent comparison of retained arrays

I compared the actual complex128 payloads across the one- and four-thread captures using the [streaming checker](scripts/air_integrity.py). The reader uses the NumPy file headers and reads the payload in blocks without loading NumPy or calling the solver. It compares each pair of files byte by byte and recomputes the SHA-256 of both arrays. Each recorded snapshot, mesh, row count, polarization, width and starting position must also agree.

**All 160 pairs of batches matched.** This covers the excitation, delivered solution and retained residual, plus 40 pairs of complex output fields. The checker read 43,446,240,256 payload bytes across 1–10 GHz. The four 10 GHz captures at one thread therefore supplied exactly the same vectors as the four-thread comparisons with the independently assembled dense LU. This equality is specific to the observed Windows calculations. It does not imply that two independent reference factorizations must have identical roundoff. [Cross-budget file checks](results/airfoil/budget_integrity.csv)

### One-thread 10 GHz dense admission

Windows declined the separate one-thread dense solve at 10 GHz. Its gate reported a safe 12.37 GiB against a required 12.53 GiB even after the automatic angle batch decreased to 31. Available physical memory was 18.50 GiB. The binding constraint was live commit headroom. No limits were changed. [Unsuccessful process](results/review/unaccepted.csv) · [Readings between blocks](results/review/headroom.csv)

The matching captures above let me check every one-thread output against the existing independent 28,402-unknown four-thread reference. The [10 GHz table](results/columns/air10t4-lu.csv.gz) lists all 5,776 delivered columns over the eight captures. It contains two independently solved sets of compressed vectors, with one dense comparison per distinct input and vector. **There is no second 10 GHz LU timing or one-thread LU reproducibility result.** Frequencies 1–9 GHz have separate dense runs at both budgets. [How to repeat with a dedicated reference](REPRODUCE.md#choice-of-reference-at-10-ghz)

## High-frequency recovery

Both ordinary fits reproduce all 47 HH rejected angles in the original Windows diagnostics. At 8, 9 and 10 GHz the first batch contains 256 reconstructed columns. A single over-limit check discards that batch and retries all 256. The remaining 105 go direct. Both support variants pass all four angular batches at each of these frequencies. Their first HH ranks are 73, 78 and 84. The second HH batch adds 22, 24 and 26 columns respectively.

| GHz | Unknowns | First HH rank ordinary → support | Ordinary misses | Peak ordinary | Peak standard support | Peak weighted support | VV + HH solved ordinary → support |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 8 | 22,730 | 73 → 73 | 5 | 1.19e−12 | 1.59e−14 | 1.23e−14 | 529 → 190 |
| 9 | 25,612 | 77 → 78 | 25 | 1.87e−12 | 1.71e−14 | 1.75e−14 | 540 → 204 |
| 10 | 28,402 | 83 → 84 | 17 | 1.91e−12 | 1.63e−14 | 1.96e−14 | 553 → 219 |

The displayed peaks are the live native check on the first attempted HH batch in the four-thread captures, before recovery. Fresh random samples affect this maximum. The unchanged 8 GHz trial fails at 47°, 48°, 235°, 242° and 243°. At 9 GHz the set is 1–5°, 7–10°, 16–20°, 35–37°, 45–46°, 61°, 134–135° and 144–146°. At 10 GHz the set is 21–24°, 30–33°, 41°, 48–50°, 55–57° and 253–254°. The standard automatic post-retry fields also reproduce the archived Phase 2 field fingerprints. [High-band history](results/history/high_band.csv) · [Angle-by-angle comparison](results/history/high_band_angles.csv.gz)

Across all ten frequencies an ordinary fit solves 2,558 RHS and a support fit 1,549. The 1,009 fewer solves amount to 39.44% of these RHS. That percentage cannot be applied to total time. Assembly, factorization and related work remain. The support sweeps omit 218,296 row occurrences per fit. At 9 GHz this means 8,923 rows per proposal across four proposals.

The ordinary **standard** trials took 2.885, 3.630 and 4.267 s through the failed check, plus 5.021, 5.887 and 6.601 s on the subsequent complete retry. These instrumented intervals omit the 105-column direct tail. Omitting the retry avoids work but does not save the entire pre-check period, since successful reconstructed batches also have to be solved and verified. Matched uninstrumented runs measure the net effect.

### Which term crossed the limit

The [instrumented replays](tables/attempts.md) recorded 28,250 checked columns in the four-path sweep. The remaining 630 were the direct tails after the six failed proposals. The separate 1 GHz pilot adds 722 records to the [angle data](results/attempts/checks.csv.gz). No pilot result enters the sweep statistics.

In all **94 individually rejected columns**, the largest scaled residual occurs on an unexcited row. The retained dimensionless error crosses 1e−12 in every one. The physical residual for the retained operator stays between 5.162e−15 and 9.928e−15. Random row checks independently detect 14 in the 9 GHz standard replay and none in the five other rejected batches. Those counts describe this set of seeds. The full dimensionless check alone would have rejected each of the six batches.

| Term under the retained dimensionless scaling | Range or maximum on individually rejected directions |
|---|---:|
| Angular representation on inactive rows | 1.026e−12 to 1.912e−12 |
| Transported residual from the retained basis solutions | ≤ 2.532e−15 |
| Sum of individual basis residual bounds | ≤ 2.586e−15 |
| Remaining closure error | ≤ 3.351e−17 |
| Largest absolute coefficient multiplying a basis vector | 68.81 to 126.23 |

For example, at 9 GHz and 9° in the standard replay, the checked error was 1.8728e−12, the inactive-row representation term 1.8727e−12 and the transported residual 1.178e−17. The discarded trials have finite angular weights, but their propagation of basis error is much too small to explain the violation. The inactive representation term is exactly zero in **7,220 of 7,220 HH checks with support QR**. This is direct evidence for the proposed mechanism on Windows. It does not establish a cause for other builds with different pivoting or amplification.

The native dimensionless check uses a retained matrix and its own scaling and norm. The independent E test uses every row of the reassembled dense matrix with equilibrated one-norms. [Definitions and denominators](METHOD.md#supplemental-error-attribution)

### How the discarded vectors compare with dense LU

The solver discarded six entire 256-column trials. In a separate check the saved trial vectors passed the independent dense limits on all **1,536 columns**. Maximum P was 1.481e−13, maximum E was 8.340e−14 and maximum F was 4.282e−12. No discarded trial contributed to a delivered field. Peak relative coefficient error on the discarded set reached 5.084e−9. The field discrepancy alone does not reveal that coefficient error.

| GHz | Peak F, standard rejected trial → retry | Peak F, weighted rejected trial → retry | Largest trial-to-retry field change, either fit |
|---:|---:|---:|---:|
| 8 | 4.282e−12 → 2.177e−12 | 3.831e−12 → 1.355e−12 | 2.983e−12 |
| 9 | 2.902e−12 → 1.443e−12 | 2.546e−12 → 8.449e−13 | 2.237e−12 |
| 10 | 3.539e−12 → 1.420e−12 | 3.560e−12 → 3.880e−13 | 3.422e−12 |

These peaks are restricted to the first 256 HH positions using the same full dense peak. The 8–10 GHz trial maxima occur at 64°, 87° and 56° in each fit. None is an individually rejected angle at 8 or 9 GHz. At 10 GHz, 56° was individually rejected. The full retry improved the first-batch field maximum in all six comparisons. There is no basis here to waive the live checks.

The first implementation of the offline check dispatched to the P1 quadrature used outside a solver session. It failed exact reproduction of the delivered retry. Matching the actual assembly kernel with its monostatic excitation weights reproduced every delivered retry field bit for bit. A separate evaluation of the kernel with fresh moments changed the two fields by at most 7.698e−15 of the dense peak. Using the direct Gauss path on the delivered vectors changed them by at most 1.116e−14. The [verified offline comparison](tables/discarded-fields.md) records each original batch and links the complete complex values.

## Numerical cost of avoiding a retry

Before the retry boundary, better angular reconstruction can have a large effect on the solution vector. For example at 7 GHz the worst weighted HH coefficient error drops from 4.326e−9 to 4.041e−11. The 8–10 GHz ordinary solve instead supplies direct solutions after its failed trial. The following compare those **delivered** solutions with successful support reconstruction.

| GHz | Weighted HH relative L₂, ordinary → support | Angle at support peak | Weighted peak HH F, ordinary → support |
|---:|---:|---:|---:|
| 8 | 2.747e−11 → 4.796e−11 | 300° | 1.354e−12 → 1.355e−12 |
| 9 | 1.005e−11 → 4.958e−11 | 311° | 8.449e−13 → 8.437e−13 |
| 10 | 1.823e−11 → 5.277e−11 | 314° | 5.648e−13 → 5.692e−13 |

At 9 GHz and 311° the retained-system E term rises from 1.22e−17 to 8.64e−15. The operator contribution is almost unchanged at 8.89e−15. The largest change of HH coefficients between the two delivered paths is 4.88e−11 relative to the ordinary solution at 312°. The largest complex HH field change is 1.012e−13 of the dense peak at 292°. Checking only the original 256 directions would have missed the largest coefficient regression. [Vector comparisons](results/airfoil/solution_change.csv.gz)

Weighting also has costs independent of QR. Total coefficient requests for the ten frequencies rise from 484,883,236 to 510,814,488. At 10 GHz the maximum operator rank rises from 68 to 98 and retained operators grow from 1,355.3 to 1,442.7 MiB. The final inverses occupy 689.5 MiB under each fit. At 8 GHz the maximum rank falls from 99 to 75 while retained bytes still rise. Weighted VV F also rises there, from 2.490e−12 to 4.223e−12. A rank reduction does not guarantee a smaller operator or a closer observable.

## What the full matrix of isolated frequencies shows

The [complete table](tables/air-costs.md) covers four separate contrasts × ten frequencies × two budgets × four alternating pairs. Each arm starts a new process. **All 640 field hashes** match the corresponding accuracy measurements. The table below sums the ten single-frequency times with each repetition number and reports the median paired change of those four sums. The wins column counts individual frequency pairs, 40 per row. A high-frequency saving can dominate the sum even when many individual timings get worse.

| Threads | Change | Sum of solver seconds | Median change | Solver wins | Largest working set, MiB |
|---:|---|---:|---:|---:|---:|
| 1 | Standard ordinary → weighted support | 614.05 → 592.08 | −3.52% | 20/40 | 2,887.2 → 2,979.6 |
| 1 | Standard, ordinary → support | 614.71 → 582.49 | −5.13% | 36/40 | 2,887.0 → 2,887.3 |
| 1 | Weighted, ordinary → support | 626.57 → 592.53 | −5.36% | 35/40 | 2,979.6 → 2,979.7 |
| 1 | Support, standard → weighted | 580.89 → 592.85 | +2.13% | 9/40 | 2,887.8 → 2,979.5 |
| 4 | Standard ordinary → weighted support | 468.83 → 445.09 | −3.95% | 25/40 | 2,902.1 → 3,000.1 |
| 4 | Standard, ordinary → support | 472.33 → 450.94 | −5.29% | 29/40 | 2,901.5 → 2,902.2 |
| 4 | Weighted, ordinary → support | 450.83 → 429.16 | −4.81% | 39/40 | 3,000.8 → 2,999.4 |
| 4 | Support, standard → weighted | 409.62 → 412.19 | +0.90% | 14/40 | 2,901.8 → 2,997.8 |

The combined change loses all four one-thread pairs at each of 2, 3 and 4 GHz, with solver medians up 3.60%, 6.48% and 6.40%. At those frequencies switching QR alone at standard fit saves 0.53%, 0.51% and 0.41%. Weighting at fixed support adds 4.32%, 6.64% and 6.67%. At 8, 9 and 10 GHz the combined change wins time at both budgets as three HH retries disappear. At 6 GHz the combined one-thread median rises 4.06%, while the first four-thread isolated comparison falls 0.67%. This timing variation accompanies a large, reproducible [storage increase](STORAGE.md) at both budgets.

All ten individual frequencies have fresh launches, separate CPU and wall clocks and per-process memory peaks. Each contrast uses different launches. Differences in absolute times for the same setting across rows can include changes in host conditions. The measurements that follow include the original 9 GHz block, the 8 and 10 GHz extension and the separately timed continuous sweeps.

## Independent fresh processes at 9 GHz

In block 25, all 24 ordinary runs discarded and retried the first 256 HH columns. All 40 support runs avoided the retry. The native counters record 102 VV solves in every arm and 438 HH solves with ordinary QR versus 102 with support. Each support run skipped 17,846 row occurrences per polarization. All 64 timed field fingerprints agree with their corresponding dense-audited captures. This count excludes separate patch-disabled controls. In block 29, all 16 additional fields at four threads match their own captures. Comparing the unchanged solver with the inactive patch gives paired solver medians of −3.23% for standard and −1.72% for weighted. Their ranges extend from −11.38% to +1.48% and from −7.50% to +3.80%, respectively. The ranges and different host activity make those medians poor estimates of any inactive-path cost.

Each row has four adjacent pairs in alternating order. Times are seconds. The range gives the extremes of the four percentage changes. The angular stage includes linear solving, verification and any recovery. Working set is in MiB.

| Threads | Change | Solver A → B | Median paired change | Range | Angular A → B | Working set A → B |
|---:|---|---:|---:|---:|---:|---:|
| 1 | Standard ordinary → weighted support | 122.642 → 111.165 | −8.89% | −11.48 to −7.96% | 24.79 → 14.23 | 2,652 → 2,716 |
| 4 | Standard ordinary → weighted support | 87.166 → 81.107 | −8.06% | −13.04 to −5.34% | 17.37 → 10.07 | 2,669 → 2,733 |
| 1 | Standard, ordinary → support | 123.392 → 113.211 | −7.85% | −10.25 to −6.69% | 24.67 → 14.06 | 2,652 → 2,652 |
| 4 | Standard, ordinary → support | 92.335 → 81.974 | −10.29% | −11.40 to −8.84% | 17.72 → 10.19 | 2,669 → 2,671 |
| 1 | Weighted, ordinary → support | 122.953 → 111.849 | −8.87% | −9.78 to −8.01% | 25.29 → 14.16 | 2,716 → 2,716 |
| 4 | Weighted, ordinary → support | 88.503 → 84.143 | −5.70% | −7.64 to −3.45% | 17.50 → 10.69 | 2,732 → 2,731 |
| 1 | Support, standard → weighted | 110.327 → 111.395 | +0.97% | −0.14 to +2.08% | 13.84 → 14.29 | 2,653 → 2,715 |
| 4 | Support, standard → weighted | 82.268 → 81.283 | −0.65% | −8.33 to +3.01% | 9.95 → 10.00 | 2,670 → 2,732 |

**The retry avoidance explains the repeatable time savings.** Changing only the fit has a range crossing zero at both budgets and costs about 63 MiB of working set. At four threads the within-fit angular savings are 7.53 and 6.81 s. Assembly varies between runs even with the same fit. Do not subtract times across different rows to estimate the cost of QR.

For the combined change, the one-thread end-to-end process medians are 124.140 → 112.644 s, CPU 122.88 → 111.53 s and peak commitment 2,687 → 2,752 MiB. At four threads the process medians are 88.649 → 82.602 s, CPU 149.39 → 140.80 s and commitment 3,083 → 3,149 MiB. [All individual observations](results/runs.csv) · [All pair differences](results/pairs.csv)

## Independent fresh processes at 8 and 10 GHz

All 48 runs at four threads in block 26 reproduced their audited output. All 24 ordinary runs retried 256 HH directions. All 24 support runs avoided that retry. At 8 GHz the solved HH counts were 434 → 95, at 10 GHz 444 → 110. Four pairs per comparison.

| GHz | Change | Solver seconds A → B | Median paired change | Range | Angular seconds A → B | Working set MiB A → B |
|---:|---|---:|---:|---:|---:|---:|
| 8 | Standard ordinary → weighted support | 69.341 → 62.773 | −9.76% | −17.22 to +1.46% | 14.32 → 7.79 | 2,329 → 2,373 |
| 8 | Standard, ordinary → support | 67.427 → 61.876 | −7.97% | −10.50 to +2.46% | 14.32 → 7.91 | 2,330 → 2,329 |
| 8 | Weighted, ordinary → support | 67.533 → 60.968 | −11.11% | −12.39 to −4.70% | 14.38 → 8.02 | 2,374 → 2,375 |
| 10 | Standard ordinary → weighted support | 101.383 → 94.690 | −5.70% | −8.25 to +1.99% | 20.12 → 12.47 | 2,902 → 3,000 |
| 10 | Standard, ordinary → support | 103.048 → 95.777 | −6.76% | −13.22 to −3.35% | 20.23 → 12.13 | 2,901 → 2,902 |
| 10 | Weighted, ordinary → support | 107.774 → 99.234 | −7.86% | −16.64 to −4.11% | 20.73 → 13.27 | 3,001 → 2,999 |

For the combined change the 8 GHz process median falls from 70.876 to 64.293 s, CPU from 123.65 to 112.48 s and peak commit rises from 2,742 to 2,788 MiB. At 10 GHz these values are 103.059 to 96.208 s, 176.08 to 166.48 s and 3,316 to 3,406 MiB. At fixed fit, QR alone changes median paired resident peaks by at most 0.04% in this block.

### When a faster angular stage still lost

Three of the 24 pairs above were slower on solver time. In all three the support arm ran first. The observations do not establish that order caused these losses.

| Pair | Solver A → B, s | Assembly A → B, s | Angular A → B, s | Estimated other host CPU A → B |
|---|---:|---:|---:|---:|
| 8 GHz combined, round 2 | 67.77 → 68.77 | 36.24 → 46.22 | 16.47 → 7.82 | 12.64 → 17.82% |
| 8 GHz standard QR, round 2 | 67.45 → 69.11 | 37.86 → 45.77 | 14.40 → 7.90 | 7.38 → 14.55% |
| 10 GHz combined, round 4 | 107.41 → 109.55 | 64.35 → 71.35 | 20.80 → 13.18 | 8.88 → 9.51% |

The two 8 GHz assembly increases alone exceed the angular savings. At 10 GHz they largely cancel and the remaining stages decide the outcome. The increased background activity on the first two pairs may matter. Measurements cannot assign it to a specific process or prove causality. In the 8 GHz standard-only comparison even the fitted operator is unchanged. Count these pairs in the original estimates. [Pair records](results/pairs.csv) · [Every stage](results/stages.csv.gz)

## One-thread 1–10 GHz sweeps in one process

These are direct measurements of ten successive solver calls inside each process. The four instrumented sweeps reproduced all **160** single-frequency batches by mesh, excitation, solution and retained residual. The 40 separate timing sweeps reproduced all **400** single-frequency fields. No timing alert occurred. Each contrast has four alternating pairs of fresh processes, and each arm solves both polarizations at 361 directions per frequency. The stage and peak tables retain each call.

| Change | Solver seconds | Paired change and range | Process seconds | CPU seconds | Peak working set MiB |
|---|---:|---:|---:|---:|---:|
| Standard ordinary → weighted support | 610.03 → 588.38 | −3.51% [−3.66%, −3.37%] | 612.44 → 590.81 | 607.25 → 585.67 | 2,895.37 → 2,987.88 |
| Standard, ordinary → support | 609.42 → 576.55 | −5.32% [−5.57%, −4.74%] | 611.85 → 578.94 | 606.30 → 573.59 | 2,896.64 → 2,896.07 |
| Weighted, ordinary → support | 622.70 → 588.98 | −5.37% [−5.50%, −5.27%] | 625.16 → 591.37 | 619.75 → 586.23 | 2,988.31 → 2,987.98 |
| Support, standard → weighted | 576.44 → 588.76 | +2.18% [+1.97%, +2.33%] | 578.91 → 591.24 | 574.23 → 586.01 | 2,896.62 → 2,987.95 |
| Ordinary, standard → weighted | 609.67 → 621.65 | +2.03% [+1.80%, +2.09%] | 612.14 → 624.09 | 606.75 → 618.84 | 2,895.64 → 2,987.23 |

With either fit the support change won all four pairs. Median angular time fell 31.15% on standard and 30.91% on weighted. Paired peak working set changed by −0.02% and −0.01%. Weighting lost all four solver comparisons at each fixed QR path. The combined setting won all four overall, but only 20 of the 40 individual frequency comparisons. It added 92.51 MiB of median working set and 87.76 MiB of median commitment.

At 2, 3 and 4 GHz the combined solver medians rose 3.85%, 6.13% and 6.41%. At 8, 9 and 10 GHz they fell 9.30%, 8.64% and 5.64%. Independent measurements give a small apparent interaction between weighting and QR at this budget. Comparing QR across fits gives −0.05% and comparing fits across QR methods gives +0.15%. Both are small relative to the QR savings from removing retries.

[All paired measures](tables/series-one.md) · [Each frequency](results/series/one/by_frequency.csv) · [Numerical links](results/series/one/linked.csv) · [Interaction and order](tables/cost-interaction.md)

## Four-thread 1–10 GHz sweeps in one process

Each fresh process made ten sequential public solver calls in increasing frequency order. Each call retained strict quality checks, condition estimation, both polarizations and all directions. These measurements cover the solver API through process exit. No GUI launch, plot or solution-file rendering is included. Four separate instrumented sweeps preserved every delivered coefficient and retained residual fingerprint across **160 batches** when compared with the independent isolated audits. In the 32 additional clean processes all 320 frequency fields matched those captures. All 360 calls ran on the CPU H-matrix backend. Every ordinary sweep retried 768 columns in three HH batches. No support sweep retried any.

### Matched whole-sweep measurements

Each row contains four different alternating pairs. All displayed seconds and MiB are separate arm medians. Percentage changes are the medians of the paired ratios. [Sweep, per-frequency and storage tables](tables/series.md) · [All 16 pairs](results/series/whole/pairs.csv) · [Every arm](results/series/whole/runs.csv)

| A → B | Solver, s | Change and paired range | Process, s | CPU, s | Peak working set, MiB | Peak commit, MiB |
|---|---:|---:|---:|---:|---:|---:|
| Standard ordinary → weighted support | 455.10 → 435.52 | −4.35% [−4.46%, −4.17%] | 457.50 → 437.88 | 827.13 → 794.00 | 2,918.69 → 3,012.71 | 3,327.66 → 3,416.91 |
| Standard ordinary → standard support | 455.35 → 425.42 | −5.13% [−8.77%, −4.11%] | 457.72 → 427.84 | 794.89 → 744.92 | 2,919.86 → 2,920.05 | 3,328.26 → 3,328.45 |
| Weighted ordinary → weighted support | 460.58 → 435.11 | −5.63% [−5.92%, −4.89%] | 464.58 → 437.53 | 795.69 → 756.59 | 3,011.38 → 3,011.29 | 3,416.32 → 3,416.04 |
| Standard support → weighted support | 429.77 → 438.31 | +0.27% [−2.98%, +6.41%] | 432.15 → 440.69 | 767.23 → 799.32 | 2,921.36 → 3,013.33 | 3,330.85 → 3,417.65 |

Changing QR at fixed fit wins **all eight pairs** on solver time. The angular stage falls by 31.01% for each fit, while median paired assembly changes by +0.04% for standard and −0.43% for weighted. The combined change wins its four solver comparisons, with a 30.21% reduction in angular time and a 3.23% increase in working set. For this airfoil, the evidence favors qualifying the support change independently. Charging all improvements to the fit would miss the main mechanism.

The fit-only comparison has no consistent time advantage. The second arm finished sooner in all four pairs, whichever fit ran second. With weighting second, the solver ratios fell 1.34% and 2.98%. With weighting first, the ratios rose 6.41% and 1.87%. In the largest difference, assembly accounts for 18.47 of the 27.66 extra seconds. Host activity and measurement order are potential confounders. This small comparison cannot establish the cause of the ordering pattern. Both fit choices still have consistent storage differences.

### Separate four-thread fit comparisons

The first four matched process pairs above interleaved the fit comparison with three other changes. To test the observed run-order effect I repeated the support comparison in four consecutive alternating pairs. I followed it with four more pairs holding ordinary QR fixed. All **160 frequency outputs** matched their audited captures. No timing alert occurred. The table keeps the original interleaved comparison separate.

| QR during standard → weighted | Paired solver changes in AB, BA, AB, BA order | Solver median | Wall median | CPU median | Peak working set | Second faster |
|---|---|---:|---:|---:|---:|---:|
| Support, adjacent repeat | −0.85%, +0.62%, +1.35%, +1.03% | +0.82% | +0.81% | +0.89% | +3.17% | 3/4 |
| Ordinary, adjacent | +0.66%, +1.73%, +1.09%, −0.20% | +0.88% | +0.88% | +0.78% | +3.19% | 1/4 |

For each QR path weighting took longer in three of the four new pairs and added about 92 MiB to the median peak working set. The initial second-process advantage weakened under support QR and went in the opposite direction with ordinary QR. The overall time differences at fixed QR are small compared with the savings from avoiding retries. The results do not support assigning the original order pattern to a particular machine or solver effect. [Follow-up costs](tables/series-follow.md) · [Cost interaction](tables/cost-interaction.md)

### The frequency totals hide changes in both directions

The combined change lost all four 2, 3, 4 and 7 GHz comparisons at each of those frequencies. Their respective solver medians changed by +3.67%, +4.33%, +3.65% and +0.34%. It won all four at each other frequency. At 8, 9 and 10 GHz, solver changes were −9.34%, −7.79% and −6.20%. The 6 GHz cumulative peak through that call increased by 312.5 MiB. By 10 GHz the median peak difference for the complete process was 94.0 MiB. Both facts matter for sizing a job. [Storage mechanism](STORAGE.md)

### A low-CPU observation at 6 GHz

In the third fit-only standard arm, `whole-fitQR-3A`, the process CPU counter remained at 223.359375 s between 126.477344 and 127.284791 s after launch. **The entire 0.807447 s interval is a gap between adjacent controller samples.** The 6 GHz call spans 91.138–140.672 s in that process. Working set grew by 720,896 bytes, private memory by 716,800 bytes and faults by 201. Available physical memory rose by 499.91 MiB. Neither process read nor write bytes changed and both endpoints reported 14 threads. A pause of the sampler, preemption and a resource wait cannot be distinguished from these endpoints. This interval is weak evidence of a solver stall. There is no direct observation tying it to the prior 9.85 s interval.

The solver time of 49.45 s for that call lies near the other three observations of 48.86, 48.26 and 43.92 s. All original samples remain included in the estimate. [Event record](results/events/intervals.csv) · [Counter samples](results/events/samples.csv.gz)

I replayed that process through 6 GHz and repeated the next same-side arm through 6 GHz in a second fresh process. The two replays reproduced all 12 field hashes. The distinguished solver PID matched each exit record, including in environments where the virtual-environment launcher had a different PID. The two 6 GHz calls took 45.52 and 45.25 solver seconds with monitoring. No half-second controller gap or unchanged CPU interval recurred. The largest within-call sample intervals at 6 GHz were 0.111 s in both processes.

The monitors collected 349 Python snapshots and 578 Windows thread-state samples during these two 6 GHz calls. The longest gaps between internal observations were 0.280 s for Python and 0.172 s for the thread-state observer. In both replays the main thread frequently waited while process CPU advanced. The stack and wait records describe the **replays**. They cannot identify the original cause. All 32 original timing processes, including this observation, remain in the estimates. The replays are excluded.

[Counter summary](results/series/latency/summary.csv) · [Process links](results/series/latency/runs.csv) · [Stack and thread records](results/series/latency) · [Diagnostic driver](scripts/sweep_watch.py)

## Four-thread QR retest after the timing alerts

I repeated the two fixed-fit QR comparisons after reviewing all original process and per-frequency counters. This block uses 16 fresh processes in eight alternating pairs. The pairs keep their original relative order, with both fitting changes omitted. Every one of the **160 new frequency fields** matched its independent capture. The timing screens flagged no process or individual call in the retest. The [complete repeat table](tables/series-recheck.md) includes each frequency, order, process peak and stage. The [counter review](tables/sweep-review.md) preserves all original alerts.

| Fit held fixed | Original solver change | Repeat solver seconds | Repeat solver change | Process wall change | Process CPU change | Angular change | Working set change |
|---|---:|---:|---:|---:|---:|---:|---:|
| Standard | −5.13% | 430.98 → 409.69 | −4.84% | −4.82% | −4.51% | −30.89% | −0.10% |
| Weighted | −5.63% | 438.06 → 414.84 | −5.35% | −5.34% | −4.65% | −31.24% | +0.08% |

Each row has four new pairs. Percentages are paired medians. All eight sweeps were faster with support QR, by 4.56% to 5.82% in solver time. At fixed fit, operator and inverse maximum ranks, storage, query and coefficient counts agreed in every one of the 80 frequency pairs. The solver was faster in 34 of 40 standard and 32 of 40 weighted frequency pairs, including all 24 pairs at 8–10 GHz. Each of those 24 comparisons changes the number of discarded HH columns from 256 to zero. By summing raw paired solver seconds across the two contrasts within this retest, the three high frequencies account for 169.32 of 177.27 seconds saved, about 95.5%. This last calculation describes where time was saved. The estimates above use each fit separately.

Across the original four-thread series, the four-thread fitting repeats, the one-thread series and this retest there are **52 matched pairs, 104 timed processes and 1,040 matching frequency outputs**. The eight separate instrumented processes match all 320 isolated batch fingerprints. The short pilot, instrumented sweeps and diagnostic replays are excluded from the 52 pairs. No repeat replaces an original result. [Individual pair records](results/series/recheck/frequency_pairs.csv) · [All aligned counter windows](results/series/context/windows.csv)
