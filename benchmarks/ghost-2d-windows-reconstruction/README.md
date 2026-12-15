# GHOST 2D on Windows · Why HH reconstruction fails

[Methods and equations](METHODS.md) · [Experiment log](LOG.md) · [Reproduce or audit](REPRODUCE.md) · [Data dictionary](DATA.md) · [Run order](manifest.json)

**The first-batch failures come from reconstructing the excitation on rows where the input is exactly zero.** At 8, 9 and 10 GHz, 47 failed columns caused 768 direct retries and suspended compression on 315 more angles. A second, different problem becomes visible after those first batches are repaired. At 9 GHz one accurately solved basis vector contributes an error amplified about 339,000 times.

**Restricting QR to the nonzero rows of the current projected excitation improved all six paired 1–10 GHz sweeps.** Including confirmation, average elapsed time fell from 401.86 to 378.33 s (**5.85%**). Four separate 8–10 GHz pairs averaged 225.59 → 203.25 s (**9.90%** less time). The method gave no consistent benefit on short cases. There was **no demonstrated reduction in whole-process peak RAM**. The peak occurred during VV, before the expensive HH retries.

**All 63,536 stock airfoil columns passed the independent dense tests.** Seven methods covered the full sweep and six more covered 8–10 GHz. On the cambered foil, 22 HH columns needed a second correction to meet the native limit. Four other workloads missed at least one independent target on unchanged PR #63 and all tested variants, even with angular compression off. Checking every row using the current sample formula would still miss those discrepancies on the fixed direct solutions.

**The 9.855 s Windows pause did not recur in 96 timed 8 GHz intervals.** The evidence favors a storage delay amplified by worker synchronization. The historical data cannot identify the blocking call. No numerical default, memory forecast, cluster cutoff or solver source was changed.

| Review question | Evidence |
|---|---|
| Which HH angles failed, and why? | [Root cause](#1-two-numerical-failure-mechanisms) · [Recovery cost](#2-prevention-refinement-and-fallback) · [Earlier detection](#9-how-early-can-a-bad-reconstruction-be-detected) |
| Did the savings repeat? | [Timings and ranks](#3-matched-windows-performance) · [Confirmation and RAM](#11-full-band-confirmation-and-peak-working-set) · [Launch delays](#15-launch-delays-at-width-128) |
| How accurate were the reconstructed solutions? | [Full-band LU](#5-independent-dense-lu-on-the-full-airfoil-band) · [Coefficient errors](#10-what-the-accepted-hh-columns-look-like-against-dense-lu) · [Second correction](#12-a-second-correction-for-genuinely-difficult-columns) · [Before and after](#13-independent-checks-before-and-after-correction) |
| Where does the method fail to generalize? | [Materials and geometry](#4-transfer-to-other-geometries-and-materials) · [Compression off](#6-what-survives-with-angular-compression-off) · [Batch width](#7-sensitivity-to-batch-width-and-geometry) · [Separation and norms](#14-separation-and-error-concentration) |
| What caused the Windows stall? | [Historical counters, natural waits and worker controls](#8-windows-pause-at-8-ghz) |
| What should be checked next? | [Coverage and safeguards](#16-coverage-and-safeguards) · [Decisions for independent review](#17-decisions-for-independent-review) |

## Scope and decision

| Role | Revision |
|---|---|
| Product baseline and parent of the evidence branch | [1e208f417a5cfd4f0b3f2d295d0ca1ebbe81eee5](https://github.com/14cole/20261028_GRIM/commit/1e208f417a5cfd4f0b3f2d295d0ca1ebbe81eee5) |
| Numerical control and base for all experiments | [PR #63](https://github.com/14cole/20261028_GRIM/pull/63) at [cbc136f06309194a1c2d9ae699460232b82f7b63](https://github.com/14cole/20261028_GRIM/commit/cbc136f06309194a1c2d9ae699460232b82f7b63) |
| Earlier Windows evidence | [914625972ced7084a6b8a8b25bb34a8780bdacf0](https://github.com/14cole/20261028_GRIM/blob/914625972ced7084a6b8a8b25bb34a8780bdacf0/benchmarks/ghost-2d-windows-pr63/README.md) |
| Phase 2 | `benchmarks/ghost-2d-windows-reconstruction` · evidence and opt-in research scripts only |

**Revision boundary.** During the campaign, GitHub recorded [the independent merge of PR #63](https://github.com/14cole/20261028_GRIM/commit/10baf23478cda459863218696110eef0a536ae3f) at 06:00:20 UTC on December 15. At the publication check, [main at 1d5501c](https://github.com/14cole/20261028_GRIM/commit/1d5501c38f8ac1cfdad332112dba51587b389874) was 14 commits ahead of the measured PR head and included [the opt-in coating formulation from PR #67](https://github.com/14cole/20261028_GRIM/pull/67). Every performance and accuracy claim here is pinned to `cbc136f` and its isolated variants. Retest later code before applying these findings to it, particularly the coated PEC result.

This evidence branch contains no product change or merge. The question is whether a general angular algorithm can prevent wasted solves without weakening any rejection or recovery rule. **Advance exact-support QR to independent review. Keep the checked inverse correction as a separate recovery candidate.** Both require further validation. Dense failures, negative controls and timing regressions are retained below. This study makes no merge or default-selection decision. The reporting structure follows [the engineering result template in PR #64](https://github.com/14cole/20261028_GRIM/blob/e6f7486ea1655ed8e5a18b2d578985e2df2d19ea/docs/ghost-2d/AGENTS.md#result-template).

Native Windows 11 Home 26H2 build 26300.10251, AMD Ryzen 7 9800X3D (8 cores, 16 logical CPUs), 32 GiB installed, Balanced. CPython 3.13.18 x64, NumPy 2.4.6, SciPy 1.17.1, psutil 7.2.2, OpenBLAS 0.3.31.188.0 and 0.3.30. Four assembly threads and four BLAS threads, with the solver's one-thread policy for small products. [Full environment and SHA-256 hashes](results/environment.json).

The [stock airfoil](https://github.com/14cole/20261028_GRIM/blob/cbc136f06309194a1c2d9ae699460232b82f7b63/tools/GHOST/ghost_backend/airfoil.geo) uses inches. The two material cards give (εᵣ, μᵣ) of (101.19 − 11.88i, 3.45 − 3.47i) and (7.41 − 0.40i, 2.02 − 0.62i). Global P1, 20 panels per wavelength, no mesh grading, CPU H-matrix, standard mode, cluster 1,024, automatic angular compression and 256 + 105 incidence batches. Each frequency covers 0°–360° inclusive in 1° steps for VV and HH. Projection checking is off in primary timings and exercised separately. Requested and actual backend for the timed airfoil was CPU H-matrix. No mirror or symmetry shortcut. A full process emits 7,220 complex values. These are fixed-mesh algebraic comparisons. There is no mesh-convergence claim.

## 1. Two numerical failure mechanisms

![Two panels showing excitation error controlling the first 9 GHz HH batch and basis error controlling the second](results/hh-9ghz.svg)

The left panel shows the unmodified control. The right shows the trial exposed when selective correction lets the first batch retain its basis. Orange and purple curves lie on top of the checked curve when that term dominates. The blue points show individual rechecks. [Plot data](results/figure-data.csv) · [Individual columns](results/columns.csv) · [Per-vector evidence](results/basis.csv).

### First 256 HH columns

All failed indices are zero-based and equal their measured azimuths in degrees for this batch. The first batch has **no retained columns**. The following are independent maxima for each diagnostic batch. The exact sampled rows are drawn afresh, so their maxima vary by run.

| GHz | Rank | Failed | Worst angle | Physical | Dimensionless | Sampled | Excitation term | Propagated basis term |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 7 | 69 | 0 | 42° | 4.60e−15 | 6.75e−13 | 1.18e−14 | 6.75e−13 | 1.91e−17 |
| 8 | 73 | 5 | 243° | 7.11e−15 | 1.19e−12 | 1.08e−14 | 1.19e−12 | 1.99e−17 |
| 9 | 77 | 25 | 9° | 9.93e−15 | 1.87e−12 | 2.01e−14 | 1.87e−12 | 1.79e−17 |
| 10 | 83 | 17 | 23° | 9.13e−15 | 1.91e−12 | 1.47e−14 | 1.91e−12 | 3.51e−15 |

| GHz | Failed angles, inclusive | Controlling equation indices |
|---:|---|---|
| 8 | 47–48, 235, 242–243 | 11, 12 |
| 9 | 1–5, 7–10, 16–20, 35–37, 45–46, 61, 134–135, 144–146 | 12, 18, 19, 24 |
| 10 | 21–24, 30–33, 41, 48–50, 55–57, 253–254 | 5, 12, 15, 18, 23 |

**Why the global QR test passes.** The stock scale is the largest incident magnitude per row. A row with no excitation gets a scale of one to avoid division by zero. At 8–10 GHz the input contains 7,919, 8,923 and 9,891 such rows. Finite-precision pivoted QR can put nonzero basis entries there, especially in weak directions. The full scaled Frobenius discrepancy is only 2.27–2.40e−15, below the 1e−14 representation check. Restoring units and applying the factor's dimensionless equation weights makes local leakage visible. The worst row is exactly unexcited across the input in **47 of 47** failures.

At 9 GHz and 9°, the physical excitation discrepancy on row 24 is 2.234e−13. Multiplying by the equation weight 35,580 and dividing by the column denominator 4,244 gives 1.873e−12. The propagated basis residual for that angle is 1.18e−17. The original 1e−12 per-column bound correctly rejects the reconstruction. The [batch diagnostics](results/diagnostic_batches.csv) also retain the 7 GHz passing control and separate errors on active and inactive rows.

### The second 105 columns after repair

Unchanged PR #63 retries all 256 columns on one operator and directly solves the remaining 105. It never attempts these three HH second reconstructions. In the refinement experiment the original basis solutions are retained after the first recovered batch. All checks are applied again to the new angles.

| GHz | Retained + new rank | Failed angles | Worst | Checked maximum | Max propagated | Max excitation |
|---:|---:|---|---:|---:|---:|---:|
| 8 | 73 + 22 | None | 310° | 6.26e−13 | 3.17e−13 | 6.40e−13 |
| 9 | 77 + 24 | 273°–338° (66) | 310° | 7.28e−10 | 7.28e−10 | 7.82e−13 |
| 10 | 83 + 26 | 291°–292°, 302°–304°, 310°–313° (9) | 312° | 1.80e−12 | 3.28e−13 | 1.79e−12 |

At **9 GHz, 310°**, the retained and new solution contributions each reach about 322,323 times the final scaled solution magnitude. They almost cancel. On controlling row 28 the largest contributor is new basis vector 78, counting from zero across both spans. Its own dimensionless backward error is 2.279e−15. Its coefficient magnitude 67.093 times the ratio of basis to output denominators gives **339,073**. Its realized contribution is 7.728e−10, 1.062 times the final residual magnitude. The physical and sampled checks also fail at 3.86e−12 and 1.47e−10. At this angle the retained-only and new-only propagated error norms are 3.69e−10 and 7.74e−10. Their complex sum matters.

Large amplification alone is a poor rejection rule. At 8 GHz a maximum potential amplification of 672,066 coexists with a passing batch. At 10 GHz some retained and new propagated terms almost cancel, leaving representation error as a major contributor. See [the decomposition](METHODS.md) for denominators and cancellation definitions.

The independently supplied Linux observation had 65 failures at 272°–336°, about 329,000-fold amplification and a 6.29e−10 maximum. Windows reproduces the mechanism, with different angles and magnitude. The Linux values were supplied as context and are excluded from the Windows measurements.

## 2. Prevention, refinement and fallback

* **Exact-support QR** (`compact`) removes only rows exactly zero across the current projected remainder from the QR input. The basis is expanded back with zeros in those rows. No numerical magnitude cutoff is introduced. It recomputes support after projection and can admit a new row in a later batch. At 9 GHz the HH first rank rises from 77 to 78 and the second adds 24 columns. At 10 GHz the first rank rises from 83 to 84. Both batches pass in all three high-band cases. At 9 GHz the combined scaled solution-basis condition number falls from about 2.97 million after selective repair to 164. The original per-column tests remain mandatory.
* **Selective correction** (`refine`) uses one existing-inverse application on only the rejected columns, followed by a fresh residual and every applicable original check. All 47 first-batch and 75 second-batch failures were corrected in the diagnostic run. The 9 GHz second-batch maximum on the 66 corrected columns fell from 7.277e−10 to 4.110e−13. The overall accepted maximum was 7.231e−13 because untouched angles also count. [Individual corrections](results/corrections.csv).
* **Operator row weighting** (`balance`) uses inverse dimensionless equation weights for the row scale and keeps an extra representation check in the original scale. It also eliminates the high-band retries. Its additional work increased angular time at every frequency from 1 to 7 GHz in the first two full pairs.
* **Complete-batch recovery remains the last numerical fallback.** A normal solve on only the failed columns could rebuild the operator in place. The experimental path never calls that solver on a correction subset. It checks operator generation and inverse identity, discards an incomplete repair, and reuses the original full retry. No stale solution is multiplied into a replacement basis. Release-integrity and cancellation failures propagate. [Implementation](scripts/candidates.py) · [Injected failure cases](scripts/safety.py).

### Time and resident memory before rejection and during recovery

Means over 16 stock and four selective processes per frequency in the primary full and high-band groups. Every stock repetition reproduced the same first-batch refusal. RSS values are per-phase sampled process peaks including event boundaries. The full retry column excludes the separate 105-angle direct solve.

| GHz | Stock attempt s / MiB | Stock retry s / MiB | Next direct s | Selective correction s / MiB | Next correction s / MiB |
|---:|---:|---:|---:|---:|---:|
| 8 | 2.86 / 1,600 | 5.01 / 1,825 | 2.10 | 0.087 / 1,488 | No correction |
| 9 | 3.62 / 1,805 | 5.91 / 2,056 | 2.49 | 0.247 / 1,723 | 0.602 / 1,574 |
| 10 | 4.23 / 1,963 | 6.57 / 2,248 | 2.77 | 0.224 / 1,855 | 0.154 / 1,597 |

The memory column for a correction ends at its last check. Including the rest of the first batch raises the selective peaks to 1,580, 1,819 and 2,061 MiB. Mean peak private commit during the corrections was 1,903, 2,137 and 2,270 MiB, compared with 2,240, 2,473 and 2,665 MiB during full retry. **No HH recovery raised the process lifetime working-set record** in these primary runs.

The correction experiment still paid for the attempted reconstruction. The 9 GHz second batch took about 1.37 s before correction. The two 9 GHz correction chunks held 64 and two columns. Some passing first-batch maxima stayed very close to 1e−12, up to 9.987e−13 at 8 GHz. The prevention strategy has more margin. [Recovery means](results/recovery.csv) · [Every timed batch](results/batches.csv).

## 3. Matched Windows performance

![Changes in elapsed and angular time for individual fresh pairs on both airfoil grids](results/paired.svg)

The chart includes the follow-ups. Open circles show individual elapsed changes against matched controls. Green diamonds mark the mean angular change. An interval joins the observed extremes. Later validation and screening blocks have separate rows. [Pair data](results/pairs.csv) · [Draw the chart](scripts/paired_plot.py).

**Primary comparisons.** Every pair uses separate native processes in alternating order, with the same settings and no other benchmark job running. The extra two full and high-band pairs for exact-support QR were scheduled as confirmation before timed runs started. The four pairs for that method contain two stock-first and two experiment-first pairs. Times below are means in seconds. Changes are ratios of matched means. Each arrow goes from that candidate's own stock controls to the experiment. These are finite samples on one machine. No run was trimmed.

| Grid and experiment | Pairs | Wall s | Change | Assembly s | Factorization s | Angular s | OS peak MiB |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1–10 · nonzero rows | 4 | 400.12 → 377.03 | −5.77% | 270.83 → 270.50 | 39.47 → 39.43 | 73.47 → 50.74 | 2,886.2 → 2,887.0 |
| 1–10 · selective | 2 | 399.48 → 378.54 | −5.24% | 270.50 → 269.21 | 39.37 → 39.36 | 73.21 → 53.61 | 2,885.0 → 2,885.3 |
| 1–10 · weighted | 2 | 396.91 → 378.94 | −4.53% | 268.17 → 269.83 | 39.29 → 39.37 | 73.06 → 53.42 | 2,886.6 → 2,887.9 |
| 8–10 · nonzero rows | 4 | 225.59 → 203.25 | −9.90% | 145.18 → 144.40 | 20.80 → 20.83 | 50.69 → 29.17 | 2,875.1 → 2,875.2 |
| 8–10 · selective | 2 | 224.69 → 205.85 | −8.39% | 144.25 → 144.95 | 20.81 → 20.78 | 50.76 → 31.28 | 2,876.2 → 2,877.1 |
| 8–10 · weighted | 2 | 225.38 → 204.36 | −9.33% | 144.82 → 144.00 | 20.82 → 20.75 | 50.84 → 30.77 | 2,876.8 → 2,876.0 |

All 16 primary pairs improved. Exact-support QR saved **22.73 s in angular work** out of 23.09 s wall on the full sweep. Its process CPU consumption fell from 688.2 to 648.6 CPU seconds. Individual full-pair gains ranged from 4.51% to 6.72%. The high-band range was 9.70% to 10.11%. Matched control variation is larger than some differences between the three experiments. Do not rank them by a fraction of a second. [Individual processes](results/runs.csv) · [Matched pairs](results/pairs.csv) · [By block](results/paired_summary.csv) · [Pooled repetitions](results/pooled.csv).

### Stock airfoil by frequency

Four full pairs for exact-support QR only. Wall is measured at driver frequency boundaries. Startup and teardown appear in whole-process totals. Angular includes checking, basis solves and any retry. Memory here is the mean of sampled within-frequency process peaks. A short-lived OS peak can be higher.

| GHz | Unknowns | Wall s | Assembly s | Factor s | Angular s | Sampled MiB |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2,940 | 4.84 → 4.80 | 3.26 → 3.23 | 0.41 → 0.40 | 0.48 → 0.47 | 295 → 289 |
| 2 | 5,730 | 9.02 → 8.83 | 6.19 → 6.10 | 1.06 → 1.05 | 1.21 → 1.12 | 552 → 538 |
| 3 | 8,608 | 15.48 → 15.23 | 10.83 → 10.71 | 1.87 → 1.85 | 1.99 → 1.88 | 798 → 798 |
| 4 | 11,392 | 21.37 → 21.26 | 14.89 → 14.90 | 2.47 → 2.49 | 2.94 → 2.80 | 1,106 → 1,102 |
| 5 | 14,282 | 31.62 → 31.32 | 22.74 → 22.72 | 3.42 → 3.40 | 4.13 → 3.89 | 1,333 → 1,338 |
| 6 | 17,060 | 41.40 → 40.59 | 30.40 → 29.93 | 4.24 → 4.20 | 5.22 → 4.91 | 1,551 → 1,550 |
| 7 | 19,946 | 47.64 → 47.17 | 34.20 → 34.09 | 5.03 → 5.00 | 6.58 → 6.25 | 1,911 → 1,894 |
| 8 | 22,730 | 59.73 → 53.32 | 37.94 → 37.74 | 5.70 → 5.68 | 13.98 → 7.77 | 2,189 → 2,214 |
| 9 | 25,612 | 78.90 → 72.51 | 51.99 → 52.69 | 7.27 → 7.41 | 17.24 → 10.00 | 2,538 → 2,500 |
| 10 | 28,402 | 88.71 → 80.59 | 58.39 → 58.38 | 8.00 → 7.95 | 19.70 → 11.65 | 2,717 → 2,740 |

Some individual lower-frequency measurements regressed. The largest such wall regression for this method was 3.91% at 4 GHz. All four full pairs improved at every frequency from 8 to 10 GHz. [All frequency timings](results/frequencies.csv) include the other methods and their matching controls.

Across the 208 matched primary operator comparisons, geometry-query counts, coefficients, H-matrix and inverse ranks, retained bytes and reported operator/inverse forecasts did not change. High-frequency work is shown per target. A shared VV/HH geometry query is reported by both operators. Summing those counts would double count.

| GHz | Queries | Geometry coefficients | Operator rank VV / HH | Inverse rank VV / HH | New QR ranks VV / HH by batch, exact-support run |
|---:|---:|---:|---:|---:|---|
| 8 | 1,758 | 71,632,822 | 99 / 97 | 121 / 110 | 73 + 22 / 73 + 22 |
| 9 | 2,254 | 90,787,826 | 72 / 71 | 123 / 107 | 78 + 24 / 78 + 24 |
| 10 | 2,513 | 96,226,494 | 68 / 66 | 122 / 108 | 83 + 26 / 84 + 26 |

The eight primary full controls reproduced the [Phase 1](https://github.com/14cole/20261028_GRIM/tree/914625972ced7084a6b8a8b25bb34a8780bdacf0/benchmarks/ghost-2d-windows-pr63) raw-field digest `002938056f96baa3d82c7572aeedfc28e4f341dbab34b347002fbaf6ced0cb6d`. Full-sweep maximum complex changes, normalized by each stock frequency and polarization peak, were **1.02e−14 VV and 3.77e−12 HH** for exact-support QR, **zero VV and 2.98e−12 HH** for selective correction and **1.69e−14 VV and 3.77e−12 HH** for weighting. The largest HH change for exact-support QR was at 7 GHz, where the stock reconstruction already passed. These are comparisons to another compressed result. Dense references are a separate check. [Field differences](results/matched_fields.csv) · [Per-operator ranks, validation draws and memory](results/factors.csv).

## 4. Transfer to other geometries and materials

The first nine non-stock cases used both channels at all 361 angles, 256 + 105 batches, condition estimation and the benchmark's mesh policy. Each cell is the change in mean **whole-process wall** over two matched pairs, one in each order. Each method has its own fresh controls. Positive percentages are regressions. The example wall and peak columns show only the exact-support comparison. [Means and stage deltas for every method](results/process_summary.csv) · [Meshes, units, materials and input hashes](results/geometry.json).

| Case | GHz | Unknowns | Stock → exact-support s | Peak MiB | Exact support | Selective | Weighted |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cambered foil `foil2` | 1.35 | 4,162 | 9.54 → 9.57 | 424 → 423 | +0.38% | −0.89% | +0.34% |
| Magnetic dielectric `trap2` | 42 | 4,026 | 8.86 → 8.90 | 481 → 480 | +0.48% | +0.29% | +0.21% |
| Coated PEC `coat` | 1 | 1,504 | 4.28 → 4.29 | 217 → 220 | +0.34% | +0.41% | −0.29% |
| 60 µm bridge `bridge60` | 1 | 4,473 | 17.92 → 17.69 | 439 → 441 | −1.33% | +0.18% | +0.90% |
| Rotated bridge `tilted60` | 1 | 4,473 | 13.47 → 13.54 | 388 → 387 | +0.53% | +0.47% | +0.002% |
| P3 mixed sheet `sheet40` | 1 | 4,711 | 14.64 → 14.67 | 597 → 598 | +0.25% | −0.15% | −0.47% |
| Four offset slabs `slabs4` | 1 | 5,276 | 15.67 → 15.72 | 680 → 679 | +0.29% | +0.11% | +0.19% |
| 80 µm gap `rotated80` | 1.46 | 2,896 | 6.70 → 6.77 | 323 → 323 | +0.91% | −0.08% | +0.04% |
| Asymmetric PEC `blob3` | 3 | 2,359 | 5.67 → 5.66 | 273 → 272 | −0.13% | +0.41% | −0.31% |

**No general speedup is established.** None of these 108 processes needed numerical recovery of a reconstructed column. Exact-support QR lost 13 of 18 pairs and seven of nine case means. Its angular time increased in eight of nine means, by at most 28.4 ms. Most of the apparent bridge gain came from a shorter assembly. Selective correction never fired and matched the control fields exactly. It still lost 12 of 18 pairs. Differences at this scale include normal timing variation. No memory credit is justified.

The magnetic dielectric and asymmetric PEC declined the first VV QR before a reconstructed check. The automatic policy suspended the next VV and both HH batches. The coating took the small-batch direct path on the initial 256 columns in each polarization. The P3 mixed sheet retained a hierarchical VV operator, then rejected the HH hierarchical fit on the dimensionless sampled operator error. The original checked tile fallback handled HH throughout these comparisons. This fallback is separate from angular reconstruction. `trap2` records only the inner H-matrix assembly timer. Its control and experiment use that same timer. Other cases use the enclosing compressed assembly timer.

A separate correction already exists inside [the sheet factor](https://github.com/14cole/20261028_GRIM/blob/cbc136f06309194a1c2d9ae699460232b82f7b63/tools/GHOST/ghost_backend/compressed/factor.py#L383-L409). It can act on the RHS of a **basis solve** before the solver reconstructs any angle. On the P3 sheet the ordinary VV solve corrected 40 basis RHS in two calls, while equation weighting corrected 31 in one. The 600 µm bridge also required a seven-column internal correction under stock, the probe and the two selective methods. Support restriction, reorthogonalization and row weighting did not need it there. In all cases the final sheet errors stayed within the original bound. [Per-factor sheet checks and counts](results/factors.csv)

### Same-mesh double-precision reference

![Residual and field discrepancies relative to their limits in the independent dense audits](results/dense-margins.svg)

The chart includes the full airfoil band and the additional challenges described below. Open circles indicate PR #63. Solid dots show the corresponding exact-support results. A crossing in either panel counts as a failure.

These are maxima across all rows and angles of the independent dense audit. The first four numeric columns describe **unchanged PR #63**. The last two describe the nonzero-row QR. Field differences are peak-normalized complex differences per polarization. An audit requires physical and equilibrated errors ≤ 1e−12 on every column and normalized fields ≤ 1e−10 in both channels. The LU references use no angular compression or symmetry. [Dense comparisons by method](results/dense_summary.csv) · [Individual blocks and failed angles](results/dense_rows.csv) · [Complex field discrepancies](results/dense_fields.csv).

| Case | Physical | Equilibrated | VV | HH | QR VV | QR HH |
|---|---:|---:|---:|---:|---:|---:|
| foil2 | 1.31e−14 | 3.31e−13 | 8.59e−13 | 2.81e−12 | 8.59e−13 | 5.53e−13 |
| trap2 | 2.02e−16 | 8.14e−14 | 1.61e−12 | 8.41e−13 | 1.61e−12 | 8.41e−13 |
| coat | 5.42e−14 | **1.44e−12** | 8.72e−13 | 7.43e−12 | 8.72e−13 | 2.24e−12 |
| bridge60 | 1.97e−13 | 2.96e−14 | 5.08e−11 | 2.04e−11 | 5.08e−11 | 2.04e−11 |
| tilted60 | 5.14e−13 | 2.05e−14 | 1.57e−11 | **1.79e−10** | 1.57e−11 | **1.79e−10** |
| sheet40 | 3.86e−13 | 2.85e−14 | 5.28e−11 | 1.24e−13 | 5.28e−11 | 1.24e−13 |
| slabs4 | 3.97e−14 | 1.51e−13 | 7.53e−11 | 8.23e−12 | 7.53e−11 | 8.23e−12 |
| rotated80 | 8.02e−14 | 5.54e−13 | 4.81e−11 | 8.18e−12 | 4.81e−11 | 8.18e−12 |
| blob3 | 2.50e−13 | 5.93e−14 | 3.65e−13 | 1.60e−13 | 3.65e−13 | 1.60e−13 |

Seven of nine cases passed for all four methods. Three results are particularly informative.

* **Coated PEC** failed all 361 HH equilibrated checks, including all 256 direct columns. The maximum was 1.4443e−12 for stock and refinement, 1.1886e−12 for nonzero-row QR and weighting. All four are failures. Small physical errors and close fields would have hidden this.
* **Tilted bridge** passed both all-row residual tests. All four methods exceeded the HH field criterion at 82 angles, worst at 185° with 1.794e−10. The dense condition estimates of the tilted and untilted bridges are both about 82,628. Exact-support QR differs from stock here by only 2.07e−15 or less.
* **Cambered foil** had the largest observed reduction in the maximum blockwise relative solution L2 difference in this set, 3.85e−8 → 5.88e−11. Both methods were already below the field limits. The maximum stock-relative field change over all nine cases for exact support was 9.09e−12, on the coating.

The P3 solver also warns of a junction-limited VV field. Neither all-row agreement nor a stable result on one mesh establishes accuracy under refinement. See [warnings](results/warnings.json) and [performance-run comparisons with dense fields](results/dense_coverage.csv).

## 5. Independent dense LU on the full airfoil band

**All 28,880 captured solution columns passed** the physical and equilibrated tests across the four primary methods. The dense and captured excitations agreed exactly. All VV and HH complex comparisons passed. The timed primary fields also matched the corresponding captured fields byte for byte. This last check connects the timing and numerical runs. It does not extend a coefficient audit to an unobserved vector.

| 1–10 GHz maxima | Physical | Equilibrated | VV | HH | Relative coefficient L2, worst block |
|---|---:|---:|---:|---:|---:|
| PR #63 | 2.47e−13 | 1.97e−13 | 3.68e−12 | 4.46e−12 | 1.21e−9 |
| Exact-support QR | 2.47e−13 | 1.15e−13 | 3.68e−12 | 3.47e−12 | 9.84e−11 |
| Selective correction | 5.55e−13 | 4.03e−13 | 3.68e−12 | 4.46e−12 | 1.42e−9 |
| Equation weighting | 2.47e−13 | 1.42e−13 | 3.68e−12 | 3.47e−12 | 1.22e−10 |

In these results, exact-support QR improved the worst blockwise coefficient discrepancy by a factor of 12.3. Selective correction passed but left less margin. Its maximum physical residual was at 8 GHz and its maximum equilibrated residual at 9 GHz. The block norm is diagnostic. The complex-field criterion uses peak-normalized amplitudes.

The following field errors use the peak in each dense frequency and polarization as denominator. The last column gives total process wall and peak working set for the **reference job**. That job includes fresh LU, direct angular solves and all-row checks on four captured methods. The timings include substantial extra I/O and are excluded from every performance pair.

| GHz | Stock VV | Stock HH | Exact-support VV | Exact-support HH | Reference storage | Reference s / MiB |
|---:|---:|---:|---:|---:|---|---:|
| 1 | 1.93e−12 | 6.89e−13 | 1.93e−12 | 3.42e−13 | RAM | 5.30 / 600 |
| 2 | 8.16e−13 | 4.77e−13 | 8.16e−13 | 4.51e−13 | RAM | 11.39 / 1,768 |
| 3 | 2.73e−12 | 1.74e−12 | 2.73e−12 | 1.77e−12 | RAM | 23.86 / 3,604 |
| 4 | 1.74e−12 | 2.14e−12 | 1.74e−12 | 1.60e−12 | RAM | 42.20 / 5,877 |
| 5 | 3.68e−12 | 3.84e−12 | 3.68e−12 | 2.37e−12 | RAM | 68.22 / 8,719 |
| 6 | 2.05e−12 | 4.31e−12 | 2.05e−12 | 3.47e−12 | Separate channels, disk spool | 140.70 / 5,113 |
| 7 | 1.37e−12 | 4.46e−12 | 1.37e−12 | 2.04e−12 | Automatic disk spool | 183.20 / 6,941 |
| 8 | 2.48e−12 | 2.18e−12 | 2.48e−12 | 2.18e−12 | Separate, file-backed + spool | 281.16 / 8,746 |
| 9 | 2.45e−12 | 1.45e−12 | 2.45e−12 | 1.45e−12 | Separate, file-backed + spool | 415.38 / 10,967 |
| 10 | 2.81e−12 | 1.78e−12 | 2.81e−12 | 1.77e−12 | Separate, file-backed + spool | 537.62 / 13,359 |

### What made the high-frequency audits possible

Ordinary requests at 6, 8, 9 and 10 GHz stopped at the native live memory check before overwriting the original matrix. Sequential single-polarization solves without an optional partner matrix sufficed at 6 GHz. A first attempt using an ordinary memory-mapped view failed the ownership check. It was discarded. No refused run contributes to a numerical comparison.

For 8–10 GHz the separate **reference-only** process used a local allocator for one NumPy-owned, file-backed matrix at a time. This reduces Windows private commit pressure. It still charges the original matrix in full, checks disk space, retains the solver's disk residual spool, and calls the same double LU, direct solves, exact-row products and validation. At 10 GHz each 12,906,777,664-byte matrix remained in the 14,672,817,216-byte forecast. Both mappings were released. This setup has different storage traffic from an ordinary dense solve. It supplies an independent numerical reference, without establishing any product memory saving.

The 6 GHz calibration kept the same channel calls and residual storage, changing only the original matrix backing. It returned bit-identical VV and HH fields and identical residual block statistics. At 1 GHz the combination of separate calls and file backing differed from the ordinary two-channel dense fields by at most 4.17e−15 normalized. The residual records agreed again. See [memory plans](results/plans.csv), [owned allocations](results/mapped.csv), [calibration results](results/storage_control.csv), [dense repeats](results/dense_repeats.csv), [failed attempts](results/attempts.csv) and [reference procedure](METHODS.md#independent-references).

## 6. What survives with angular compression off?

In the `direct` controls the solver retains the compressed operator but solves every incident RHS directly. That isolates the question of whether angular reconstruction is necessary for a failure. In a separate process, dense LU recomputes both fields and the residuals of those same captured columns. On each fixed solution, the difference between its dense and retained-operator residuals is the operator discrepancy applied to that solution, up to arithmetic rounding. All three residual columns use the **dense equilibrated denominator**. Each entry is an independent maximum over HH angles. The maxima need not add.

| Direct HH | Residual on retained operator | Operator discrepancy | Dense residual | Field vs dense | Field misses |
|---|---:|---:|---:|---:|---:|
| Coated PEC | 2.69e−14 | **1.187e−12** | **1.189e−12** | 2.24e−12 | 0 |
| 60 µm bridge | 1.12e−16 | 1.41e−14 | 1.41e−14 | 2.04e−11 | 0 |
| Rotated bridge | 2.51e−17 | 2.03e−14 | 2.03e−14 | **1.794e−10** | 82 |
| Four slabs | 3.18e−17 | 1.51e−13 | 1.51e−13 | 8.24e−12 | 0 |

**Coating.** All 361 HH columns failed again. At the worst angle, 141°, the operator term alone is 1.187e−12. The solve residual on the retained operator is 2.64e−14 there. Improving the solve of that operator alone is unlikely to remove the failure.

**Rotation.** HH again missed the field target by the most at 185°, even with a very small residual on the retained operator. The physical residual against dense peaked at 5.14e−13, within its bound. The unrotated bridge stayed within both targets. This points to sensitivity to operator approximation and field extraction. These data do not localize the responsible blocks or independently bound discretization error.

**Wider gap.** A supplementary sheet-free pair of asymmetric dielectric bodies with a 600 µm separation (`bodies600`, 4,348 unknowns) missed the independent equilibrated target on every VV and HH angle for stock and all three primary experiments. Turning off angular compression left **722 of 722** misses. At 73° VV the peak was 1.538e−12. At 55° HH it was 1.465e−12. The respective maximum discrepancy terms were 1.538e−12 and 1.464e−12, against retained-operator residuals of 4.23e−17 and 2.43e−14 with the same denominator. Normalized direct field changes were only 1.48e−11 VV and 7.85e−12 HH. In contrast, `bridge600` (4,479 unknowns) passed all checks. Its two bodies also differ in outline and discretization. A sheet alone cannot be credited for that result.

These failures also occur on unchanged PR #63. The repeated dense fields for both channels of these six controls were bit-identical to the earlier dense references. [Direct residual decomposition](results/dense_rows.csv) · [Field comparisons](results/dense_fields.csv) · [Independent repeats](results/dense_repeats.csv).

## 7. Sensitivity to batch width and geometry

At 9 GHz the first rejection persisted when the same 361 incidences were partitioned differently, and also after cambering the airfoil with the asymmetric foil map. Each cell below compares its own two fresh pairs in opposite orders. Every method in this table won both of its pairs. These are changes in the full process, including assembly, checks and output. The smaller widths are sensitivity tests.

| Workload | Stock first HH failures | HH failures by batch when repair allows further attempts | Exact-support QR | One correction | Row balancing |
|---|---:|---:|---:|---:|---:|
| 128 + 128 + 105 | 13 | 13, 6, 56 | −8.90% | −5.92% | −3.15% |
| 192 + 169 | 15 | 15, 72 | −8.99% | −6.58% | −7.35% |
| Cambered, 256 + 105 | 15 | 15, 69 | −9.46% | −5.24% | −9.20% |

At width 128 the new ranks were 46, 40 and 29 on the correction path. At width 192 they were 61 and 41. All 75 and 87 corrections respectively passed the original checks. Both support restriction and row balancing avoided these failures.

The 128-column comparison had three launch delays exceeding four seconds, one each for a stock control, a balancing run and a later probe. In the original stock-versus-support pairs the mean change within the frequency itself was −7.40% versus −8.90% including process boundaries. For balancing it was −5.31% versus −3.15%. The probe gained 1.78 s in angular work and 1.29 s inside the frequency yet **lost 0.32 s per process**. Its second launch reached the frequency boundary in 4.65 s versus 1.44 s for its control. There was no matching shadow timeout. All observations are included.

### Accuracy under repartitioning

For each width, the six captures of stock, support restriction, one correction, row weighting, extra projection and the probe passed **4,332 of 4,332** independent dense checks. The smallest margins were in the HH columns that never triggered a correction. At width 128, 270° gave a physical error of 8.926e−13, between the repaired 269° and 271° columns. At width 192 the largest physical and equilibrated errors were 8.450e−13 at 251° and 6.581e−13 at 218°. Both angles passed on their first try.

These are maximum normalized HH field changes from **each method's own 256-column result**, with the same 361 angles. The dense comparison uses fresh LU runs with the corresponding width. The rightmost column shows the separate one-correction comparison against dense LU at the new width.

| Width | Dense vs 256 | Stock vs 256 | Support vs 256 | One correction vs 256 | One correction vs dense |
|---:|---:|---:|---:|---:|---:|
| 128 | 2.30e−15 | 0 | 2.74e−13 | 2.09e−12 | 2.03e−12 |
| 192 | 3.72e−15 | 0 | 2.66e−13 | 3.48e−12 | 3.85e−12 |

Stock fell back to direct HH at all three widths. The largest VV change across these methods and widths was 4.52e−14, including extra projection. The accepted HH reconstruction was more sensitive to the basis partition than the dense reference, particularly with the original basis and selective correction. [Partition comparisons](results/width_fields.csv) · [Independent residuals](results/dense_rows.csv)

### A real refusal after one correction

Camber changed the mesh to 25,598 unknowns. The first HH batch needed 15 corrections. The next used 79 retained and 24 new vectors. The uncorrected checked maximum reached **1.897e−9**, with 69 failures at 271°–339°. After one inverse application to the first 64 failures, **22 were still above the bound**, at 290°–298° and 306°–318°. The maximum was 1.809e−12. The code stopped before trying 335°–339° and discarded all provisional results. It solved all 105 original columns directly. Both timings and the independent capture followed that path.

The second batch averaged 1.440 s through initial rejection, 0.510 s in unsuccessful repair and 2.604 s in direct retry, or 4.559 s including transitions. Mean sampled working-set maxima were 1,466 MiB through rejection and 1,549 MiB during recovery. Corresponding private memory was 1,904 MiB and 1,970 MiB through the failed recheck. These phases overlap the process lifetime peak statistic.

Stock and the three paths in the table passed all 2,888 same-mesh dense column comparisons on the cambered foil. The worst normalized fields were below 1.70e−12 VV and 2.20e−12 HH. After complete fallback the one-correction method's worst HH equilibrated error over both batches was 3.19e−13. A successful final result would have hidden the failed recheck without separate recording.

[Paired times](results/process_summary.csv) · [All rechecks and unused angles](results/rechecks.csv) · [Per-column steps](results/correction_steps.csv) · [Reference checks](results/dense_summary.csv)

## 8. Windows pause at 8 GHz

**The strongest historical evidence points to a storage wait during a volume snapshot. The responsible thread and wait object are unknown.** In [Phase 1](https://github.com/14cole/20261028_GRIM/blob/914625972ced7084a6b8a8b25bb34a8780bdacf0/benchmarks/ghost-2d-windows-pr63/README.md) the second PR #63 sweep B2 took 70.08 s at 8 GHz versus B1's 58.99 s. Assembly accounted for 10.92 of 11.09 extra seconds. The solver accrued 103.16 versus 103.19 CPU seconds. Those times remain in the record.

![Windows event times and the flat process CPU interval in the original B2 trace](results/pause.svg)

Times are UTC on December 15. Wall-clock estimates for process samples use the measured end stamp and monotonic offsets. Event timestamps are independent.

| Time | Observation |
|---|---|
| 01:01:06.897 | VSS 8231 recorded snapshot initiation. |
| 01:01:07.837 | First of 92 equal-CPU samples. The 8 GHz interval was 30.337 s old. |
| 01:01:15.030 | Volsnap 25 reported a shadow-storage timeout on the volume holding the trace. |
| 01:01:17.692 | Last equal sample. The sampled plateau lasted **9.85494 s**. |
| 01:01:17.800 | Process CPU advanced 15.625 ms. |
| 01:01:18.212–18.276 | NTFS recorded two shadow dismounts, each with start and finish events. |
| 01:01:18.341 | First subsequent change in both working set and private bytes. |

The process counter stayed at 356.375 CPU s. Its working set and private bytes remained exactly 1,301,004,288 and 1,732,612,096. The sampler continued with gaps under 112 ms, while host busy CPU advanced 6.703 s. This weighs against a machine-wide suspension or a stopped sampler. Available memory stayed above 16 GiB throughout the flat samples. In the seven days ending with Phase 1, the retained logs contain 12 snapshot starts and three such timeouts. These counts do not establish a failure probability.

**Where the pause likely occurred.** In 16 separate Phase 2 stock controls, matching the wall marker and separately matching 57.015625 process CPU seconds since the first 8 GHz sample placed all 32 observations in H-matrix assembly with cross approximation on a stack. Nearest-sample offsets were at most 0.121 wall seconds and 0.25 CPU seconds respectively. The coordinator was at [the ordered future wait](https://github.com/14cole/20261028_GRIM/blob/cbc136f06309194a1c2d9ae699460232b82f7b63/tools/GHOST/ghost_backend/compressed/hmatrix.py#L749-L775) at all 32 markers. The nearest observations split between the pilot and the remaining tasks. The pilot accounted for nine of the 16 CPU matches and four of the 16 wall matches. This is a stage estimate. B2 itself had no Python stacks, native wait reasons or kernel I/O trace. A thread blocked on file access, an internal synchronization wait and a scheduling delay cannot be separated conclusively for that historical interval.

**How recurrences were tested.** An independent parent sampled the solver and system around 10 times per second. Child samples captured stages and Python stacks at a nominal 250 ms cadence. Slow CPU progress also triggered external Windows thread-state queries. A 4.5 s intentional sleep produced three in-window scheduler observations with the Python main thread waiting at the injected sleep. The diagnostic mode reads existing counters and event channels. No snapshot was requested, monitoring channel enabled or machine setting changed.

**No 8 GHz timing reproduced B2.** There were 96 separately timed 8 GHz intervals, 48 stock and 48 experimental, totaling 5,505.06 s within the driver boundaries. Across 50,580 process samples, **every adjacent pair within an interval gained more than 31.25 ms of solver CPU**. The largest gap between samples was 113 ms. Average process utilization ranged from 1.72 to 1.87 logical CPUs per interval and at least 15,840 MiB of host memory remained available. A sub-sample stall could escape detection. This exposure does not bound how often an external snapshot will coincide with a solve. [Per-frequency activity](results/telemetry.csv)

The first live plateau was a different wait. During the file-backed 8 GHz **reference**, 20 equal samples spanned 2.077 s. The Python frames inside it show temporary-file resizing in the diagnostic allocator. Writes increased by 3,488,137 bytes, faults by 152 and context switches by 56. RSS and private bytes did not move. The scheduler result arrived 0.141 s after that flat interval, too late to classify the original wait. B2 never used this allocator.

**Exposure across all workloads.** The 468 timing processes accounted for 36,957.34 s of elapsed time and 338,935 counter observations. None met the 0.65 s low-CPU trigger. Across all 810 main solver jobs there were 532,381 observations. The 33 triggered scheduler queries came from untimed jobs, 31 in dense references and two in captures. Queries can repeat within one delay. Both capture stacks showed comparison with saved arrays. All 19 recorded flat intervals lasting at least 0.65 s were in reference jobs. Eighteen had temporary-file frames and one showed an array equality check. From 02:15 to 19:45 UTC the available channels recorded two snapshot starts and no further Volsnap 25. [Process counters](results/runs.csv) · [Interval evidence](results/plateaux.json) · [Filtered Windows events](results/phase2-events.csv)

### A shorter, naturally occurring assembly wait

At **10:00:05.714 UTC** a separate VSS start overlapped an unmodified PR #63 control at 9 GHz with 192-column batches. Approximately 0.71 s later its process CPU nearly stopped. The longest exactly flat interval was 0.434 s. Over 0.649987 s the process gained one 15.625 ms tick, the host gained 2.234 s of busy CPU, and process RSS and private commit did not change. The 0.65 s trigger was just missed. Python observations were already running. The table uses local thread numbers within this event.

| Seconds after event | Assembly worker inside the file open | Other assembly workers |
|---:|---|---|
| +0.757 | 3 | 1 and 2 at lock entry, 4 at release |
| +1.020 | 3 | 1 and 2 at lock entry, 4 at release |
| +1.283 | 2 | 1 at lock entry, 3 and 4 at release |

At each observation the worker in [the file open](https://github.com/14cole/20261028_GRIM/blob/cbc136f06309194a1c2d9ae699460232b82f7b63/tools/GHOST/ghost_backend/twod/solver.py#L1485-L1523) was checking a Linux cgroup limit from the Windows memory calculation. Its stack includes the protected call at [construction line 508](https://github.com/14cole/20261028_GRIM/blob/cbc136f06309194a1c2d9ae699460232b82f7b63/tools/GHOST/ghost_backend/execution/memory_budget.py#L490-L515). The same reentrant lock is required to enter or release any other worker's pending reservation. The main thread was waiting for the worker pool. This provides a plausible way for **a slow filesystem operation to stall the assembly workers together**. The owner changed by the third observation, ruling out one continuous lock hold across all three samples.

This was a separate run with no corresponding Volsnap timeout. The stacks cannot distinguish repeated calls from one continuous open, and an OS scheduling delay can also prolong lock ownership. The Windows logs and snapshots identify a specific path to investigate, without proving the cause of B2. The earlier VSS start at 09:18:14.527 UTC fell outside a complete measured process. The interrupted trial provides no usable stack at that time.

[Subsequent events](results/phase2-events.csv) · [Relative counters and anonymized stacks](results/event-matches.json) · [Comparison across assembly samples](results/admission_stacks.csv) · [Memory check timing](results/admission.csv)

[Original counters](results/historic-b2.csv) · [Windows events](results/historic-events.csv) · [Channel availability and volume match](results/event-context.json) · [Stage comparison](results/alignment.csv) · [Telemetry](results/telemetry.csv) · [Stacks and wait states](results/incidents.json) · [Plateau boundaries](results/plateaux.json)

### A distinct file write wait in the 8 GHz dense reference

A later, untimed 8 GHz reference gave direct evidence of what an I/O-related stall looks like on this machine. At 141.546 s after process launch in `audit-mapped-repeat-air8`, about 18:02:09 UTC, **27 readings showed 406.96875 CPU seconds unchanged over 4.68780 s**. Host busy time advanced 2.266 s. RSS stayed at 8,501,932,032 bytes. Private commit grew by 4 KiB. Windows attributed four additional writes totaling 23,280,143 bytes to the process, along with 5,979 page faults and 123 context switches. Fault counts do not distinguish soft from hard faults.

* One gap in process samples reached 1.9745 s. The prestarted observer kept running with a maximum query spacing of 0.195 s over that job. **All 30 complete queries inside the flat period** showed the main thread waiting with the Windows executive wait reason. The sleep control had shown the user-request reason.
* The one Python sample strictly inside that span and nearby samples showed the [original dense residual spool writing its matrix](https://github.com/14cole/20261028_GRIM/blob/cbc136f06309194a1c2d9ae699460232b82f7b63/tools/GHOST/ghost_backend/linalg/residual_spool.py#L54-L62). Eight scheduler queries had a Python frame within 350 ms. Multiple queries can match a single frame. The thread state alone does not identify the kernel wait object.
* The encompassing 6.007 s window accumulated only 31.25 ms of process CPU. Three triggered state queries returned after its end. Launch lag reached 5.82 s. The continuous observer was essential here. There was no matching VSS start or Volsnap timeout in the retained event channels. The dense fields were identical to the earlier independent reference.

This stall occurred in the dense solver's residual storage, distinct from the earlier reference allocator resize. Neither path was active in the historical compressed B2 assembly. These observations support keeping both an independent sampler and an in-process stack trace when investigating future stalls. [Counter samples](results/pause_samples.csv) · [Windows states](results/native-waits.json) · [Observer cadence](results/native_observer.csv)

### Windows memory probes under normal load

Four passive PR #63 processes measured every call at the two lookup sites. Each of **9,030 live construction checks** made two file opens with the lock held. All 18,060 opens resolved on the same drive as the output and returned file-not-found. The original solver handled those failures. Another 28,783 construction checks reused the live observations. The table counts opens inside the construction check only.

| Workload | Live checks | Opens | Sum of open times s | Longest open ms | Enclosing live checks s |
|---|---:|---:|---:|---:|---:|
| 8 GHz, first | 1,944 | 3,888 | 0.499 | 4.48 | 1.271 |
| 9 GHz, width 192 | 2,411 | 4,822 | 0.816 | 8.39 | 1.917 |
| 10 GHz | 2,732 | 5,464 | 0.988 | 5.73 | 2.284 |
| 8 GHz, repeat | 1,943 | 3,886 | 0.467 | 2.13 | 1.244 |

The 283 opens exceeding 1 ms included none above 20 ms. All four field arrays matched the original stock captures. The prestarted scheduler observer recorded 1,845 observations in these runs. No long low-CPU interval was detected. Its separate 4.5 s sleep control gave 29 in-window observations of the sleeping main thread. The diagnostic adds overhead and the enclosing checks include the opens. These call sums cannot be claimed as time savings. The repeated negative lookups are a plausible source of sensitivity to filesystem delay. Retain every memory bound and test any platform-specific change against actual constrained processes.

### What a single slow worker can do

The assembler submits a window of tasks. It waits on the next result in order, consumes it, then submits a replacement. The coordinator can therefore be waiting even while some threads have finished. In six of the 32 ordinary alignment observations, three pool workers were already idle. A single such observation cannot diagnose an abnormal pause.

Four **artificial delays** tested this mechanism at 8 GHz in fresh processes. They are excluded from all performance comparisons. At approximately the B2 CPU progress marker, one cross-approximation worker waited for 4.5 s immediately before the actual memory-limit file open, or immediately after leaving the allocation lock with the reservation still charged. The original open and all checks still ran. The two conditions were repeated in reverse order. [Control method](METHODS.md#controlled-delay-inside-and-outside-the-lock)

| Condition, in order | Delay began at 8 GHz s | Observed span s | Process CPU s | Longest flat s | Peer observations during delay |
|---|---:|---:|---:|---:|---|
| Inside, pilot | 29.72 | 4.464 | 0.0469 | 1.627 | Two at lock release and one idle in 18/18 samples |
| Outside, pilot | 30.01 | 4.457 | 0.1875 | 2.390 | No lock wait, all three idle in 17/18 |
| Outside, remaining tasks | 30.12 | 4.342 | 0.6719 | 1.740 | No lock wait, all three idle in 16/17 |
| Inside, remaining tasks | 29.98 | 4.361 | 0.0156 | 3.491 | Three at lock entry in 17/17 |

The coordinator was at the ordered future wait at **70 of 70** observations. The two in-lock delays left private commit unchanged and changed RSS by zero and 4 KiB. In both outside-lock cases the other workers finished work, freed memory, then waited for assignments. Excluding the first second of each delay, the process accumulated at most 0.046875 s CPU in the remaining samples in **all four** cases. The continuous Windows observer made 29 complete thread-state queries inside each delay. When aligned with the lock frames it reported waiting with an unknown reason. The executor's idle workers were generally waiting with the Windows user-request reason. These categories do not identify a wait object. The four runs reproduced the stock 8 GHz fields exactly.

**Interpretation.** A long open under the lock can stop all peers still trying to acquire it. A worker delayed outside that critical section can also stall useful work as its peers drain the queue. A flat process counter alone cannot distinguish these paths. The actual near-snapshot stacks specifically show the first path, together with the coordinator wait. A filesystem delay amplified by serialization is the leading explanation for B2. Its precise trigger remains unresolved. [Measurements](results/lock_controls.csv) · [Counter and stack observations](results/lock-stacks.json)

## 9. How early can a bad reconstruction be detected?

The original stock diagnostics at 7–10 GHz attempted 2,573 reconstructed columns across both channels. The three suspended 105-column batches have no trial to classify. Retaining the basis after repair exposed all 2,888 columns in a separate process. The retrospective tests below use the unchanged 1e−12 limit. Counts are per incidence. An actual screen can redirect the entire batch on a single flag.

| Error estimate | Stock true flags | Stock false flags | Stock misses | With repair true flags | With repair false flags | With repair misses |
|---|---:|---:|---:|---:|---:|---:|
| Excitation discrepancy divided by the RHS term alone | 47 | 2,278 | 0 | 122 | 2,496 | 0 |
| Excitation discrepancy divided by the actual solution-dependent denominator | 47 | 0 | 0 | 56 | 1 | 66 |
| Propagated basis residual using the actual denominator | 0 | 0 | 47 | 66 | 0 | 56 |
| Sum of absolute weighted basis-error bounds | 0 | 58 | 47 | 75 | 189 | 47 |

The seemingly perfect stock result for the second test is misleading. Computing its denominator requires the basis solutions. Even then it misses the entire 9 GHz failure set exposed in the next batch. The third diagnostic detects those 66 but misses the first mechanism. They are explanatory calculations. None replaces the actual residual or the exact-row check. [Counts by batch](results/prediction.csv) · [Actual decisions and downstream suspension](results/refusals.csv).

### What avoiding a failed attempt actually bought

Each mean below uses one control-first pair and one candidate-first pair. All three screens run after QR. The RHS-only screen and one-column probe act before solving the proposed basis. The late screen has already solved that basis. Each refusal still requires a direct solve and retains automatic suspension.

| Strategy | GHz | Mean process s | Wall change | Mean OS peak change |
|---|---|---:|---:|---:|
| RHS-only bound | 8–10 | 243.91 → 243.38 | −0.21% | +79.9 MiB |
| Late, actual denominator | 8–10 | 228.07 → 236.48 | **+3.69%** | −1.0 MiB |
| Compression off | 8–10 | 227.59 → 226.53 | −0.46% | +77.6 MiB |
| One-column probe | 8–10 | 228.96 → 219.81 | **−3.99%** | −2.8 MiB |
| One-column probe | 1–10 | 405.91 → 397.02 | **−2.19%** | +2.4 MiB |

* The RHS-only method refused each passing first VV batch. The shared hint then prevented further useful compression. Most of the avoided HH work was lost to more direct VV solves.
* The late screen saved 1.14 s of mean angular work yet lost 8.41 s overall. Its second candidate ran 19.02 s slower, including 17.73 s more in assembly **before** screening. The following unchanged control was also slow. CPU kept progressing. This observation is included, and a subsequent reversed block tests all three screens again.
* The one-column probe retained every passing trial and caught each would-be retry in these four pairs. Its high-band HH choices were 243°, 145° and 254°. The first 8–10 GHz trial reached the decisions in 0.58, 0.67 and 0.77 s from angular batch entry. It still lost the second HH batches to suspension. On the nine initial transfer geometries it changed no disposition, reproduced both fields exactly in all 18 comparisons and changed mean time by −0.32% to +0.63% per case.

### Reversed screening repeats

The three methods were tested again over 8–10 GHz in a later AB/BA block. Each row below combines the two original and two later pairs only in the last three columns. All changes use each method's own stock timings.

| Screen | Later mean s | Later change | Wins in four pairs | Combined wall change | Combined mean peak change |
|---|---:|---:|---:|---:|---:|
| RHS-only | 227.27 → 228.49 | +0.54% | 1/4 | +0.15% | +77.0 MiB |
| Late denominator | 227.81 → 225.88 | −0.85% | 3/4 | +1.42% | −1.6 MiB |
| One-column probe | 227.83 → 219.96 | −3.46% | 4/4 | −3.73% | −1.4 MiB |

The late test won both later pairs, yet its earlier regression outweighed those wins. The RHS-only bound again refused each first VV batch. The one-column probe saved a mean 8.87 s of angular work over all four high-band comparisons. Both the probe and the late screen exactly reproduced their respective control fields in every one of these pairs. The incorrect early VV refusals changed the VV fields by up to 2.87e−14 normalized. [Screening blocks in the pair summary](results/paired_summary.csv)

**Conclusion on early detection.** Avoiding a futile attempt can save time. An estimate that rejects good work or depends on having already solved the basis can give most of it back. The one-column method estimates a denominator on the largest leakage numerator only. It cannot be trusted as a certificate, particularly when a propagated solution error controls the result.

### What better orthogonality bought

The reorthogonalized method starts with support-restricted QR. It projects each extension twice and transforms both coefficient blocks. This reduced the combined HH orthogonality defect at 9 GHz from 0.0114 to 4.06e−15. Yet the condition number of the scaled solution basis moved only from 164.33 to 164.32. Maximum potential amplification remained about 151. The large conditioning change had already occurred when restricting support.

| Sensitivity experiment | GHz | Stock → experiment s | Wall change | Mean OS peak change |
|---|---|---:|---:|---:|
| Support restriction + reorthogonalization | 1–10 | 404.68 → 382.32 | −5.53% | +4.4 MiB |
| Support restriction + reorthogonalization | 8–10 | 228.23 → 206.69 | −9.44% | −2.0 MiB |
| Correct and clear retained span | 8–10 | 227.71 → 208.72 | −8.34% | −4.2 MiB |
| Unit row scaling | 8–10 | 227.84 → 208.24 | −8.60% | +0.7 MiB |

Reorthogonalization accepted all 40 batches in each full sweep. Mean changes across the original nine other geometries ranged from −0.55% to +0.91%. Clearing the basis after correction reduced repairs to 73 per high-band sweep, but required second HH ranks of 39, 41 and 44 instead of 22, 24 and 26. Unit scaling sent the final 105 HH incidences at 10 GHz directly to solve. Zeroing inactive rows **after** QR passed these high-band trials, but left a 0.464 orthogonality defect at 10 GHz. These methods were separate experiments against stock. The timings do not prove that an additional projection improves on simpler support restriction.

## 10. What the accepted HH columns look like against dense LU

Fresh dense runs at 8–10 GHz produced identical complex fields to the first references. They checked the original captures again and audited both the one-column probe and extra reorthogonalization. At 7 GHz the separate-channel file-backed repeat differed slightly from the ordinary disk-spooled reference, by 5.96e−15 VV and 2.23e−13 HH normalized, below the existing target. At 1–10 GHz the two additional methods passed all **14,440** captured column checks. Maximum normalized VV and HH changes were 3.68e−12 and 3.47e−12 with extra reorthogonalization, and 3.68e−12 and 4.46e−12 with the probe.

The following are **per-angle relative coefficient L2 differences from dense LU**, distinct from the backward errors used by the solver and from the complex-field target. A correction changes only the failed subset. All other passing columns are left alone. The table separates these populations. Angle ranges include the 360° endpoint.

| GHz | Stock max | Support QR max | Extra projection max | Corrected count and max | Untouched count and max | Worst untouched |
|---:|---:|---:|---:|---:|---:|---:|
| 8 | 5.61e−11 | 6.27e−11 | 6.58e−11 | 5 · 3.53e−11 | 356 · 3.19e−9 | 310° |
| 9 | 1.46e−10 | 1.46e−10 | 1.46e−10 | 91 · 1.47e−9 | 270 · 3.23e−9 | 99° |
| 10 | 6.74e−11 | 7.14e−11 | 7.14e−11 | 26 · 5.71e−11 | 335 · 4.92e−9 | 290° |

**The worst coefficient discrepancy after one-step recovery was on an untouched column at each frequency.** At 10 GHz, 290° is adjacent to the repaired 291°–292° pair. The unchanged tests still passed there. At 9 GHz the hardest corrected column by this metric was 310°. One-step correction is effective against the checked residual, but it preserves the conditioning of the original basis. Support restriction prevents both the rejected work and much of the extra coefficient error. It does not dominate the direct retries on every angle.

[6,498 high-band HH observations](results/hh_airfoil.csv) · [Per-disposition summaries](results/by_action.csv) · [Repeated all-row checks](results/dense_rerun.csv) · [Repeated field checks](results/rerun_fields.csv)

## 11. Full-band confirmation and peak working set

The later, separate AB/BA block ran both leading methods several hours after the primary timings. Each control and candidate reproduced its original complex fields exactly at all ten frequencies. The timing changes below are ratios of matched means for this block alone.

| Method | Pairs won | Wall s | Change | Assembly s | Factorization s | Angular s | OS peak MiB |
|---|---:|---:|---:|---:|---:|---:|---:|
| Exact-support QR | 2/2 | 405.34 → 380.93 | −6.02% | 272.83 → 271.81 | 40.18 → 40.15 | 75.93 → 52.59 | 2,885.6 → 2,886.9 |
| One correction | 2/2 | 405.26 → 385.26 | −4.94% | 272.58 → 272.86 | 40.13 → 40.33 | 76.18 → 55.65 | 2,886.1 → 2,886.2 |

Combining both blocks, **six of six** exact-support pairs improved, 401.86 → 378.33 s (−5.85%), at 2,886.0 → 2,887.0 MiB. For one correction, **four of four** improved, 402.37 → 381.90 s (−5.09%), at 2,885.5 → 2,885.8 MiB. These combinations weight each full process equally. The original and subsequent blocks are kept separate in [the comparison table](results/process_summary.csv). Neither method is credited with a memory saving. The controls ran more slowly later in the day, one reason to keep local controls and reverse the order.

### Does the order change the result?

For the two leading methods, both orders give an improvement. Pooling the pair deltas across the full band attributes 22.93 of 23.53 s saved by exact-support QR to angular work. On average the candidate took 0.016 s longer to reach the first frequency. Startup cannot explain that gain. In contrast, the high-band late screen's sign depends on which process launched first. Its slow assembly observation remains in the comparison.

| Method and band | Wins | Stock first | Experiment first | Both orders | Frequency time only |
|---|---:|---:|---:|---:|---:|
| Exact support, 1–10 | 6/6 | −6.25% | −5.45% | −5.85% | −5.88% |
| Exact support, 8–10 | 4/4 | −9.83% | −9.98% | −9.90% | −9.97% |
| One correction, 1–10 | 4/4 | −5.39% | −4.78% | −5.09% | −5.11% |
| One correction, 8–10 | 2/2 | −8.64% | −8.14% | −8.39% | −8.44% |
| One-column probe, 8–10 | 4/4 | −3.43% | −4.02% | −3.73% | −3.75% |
| Late screen, 8–10 | 3/4 | +3.98% | −1.17% | +1.42% | +1.43% |

Each percentage uses the mean of its own matched stock observations as denominator. The last column excludes time outside frequency boundaries, keeping the same processes. Each subgroup is small. [All workloads and launch orders](results/order_effects.csv)

### The peak occurs before HH recovery

In all 32 primary processes and all eight later full-band confirmation processes, the lifetime high was first observed **after the first 10 GHz VV reconstruction check and by the time that batch returned**. Separate event probes isolated [the relative-residual calculation](https://github.com/14cole/20261028_GRIM/blob/cbc136f06309194a1c2d9ae699460232b82f7b63/tools/GHOST/ghost_backend/compressed/factor.py#L125-L129). That calculation forms a real error estimate, takes column norms of the complex excitation and then takes column norms of the real estimate. It runs before any of the 10 GHz HH batches.

At 10 GHz all 96 timed processes retained the same operator and inverse bytes. VV recorded 716,650,288 and 381,003,424 bytes respectively. HH recorded 704,480,480 and 341,984,072. Each reported 116,334,592 sample bytes. These operators did not report an assembly spool counter. These fields describe parts of a working set and can overlap. The process peak forecast remained **5,893,411,264 bytes** for all 96. No exact allocator-wide high-water measurement of temporary buffers is available. [Memory plans](results/plans.csv) · [Component counters](results/factors.csv)

A 28,402 × 256 array holds 7,270,912 elements. One real array is 55.473 MiB and a complex array is 110.945 MiB. In the two simpler probes the high-water reading after the relative calculation exceeded entry RSS by exactly 277.375 MiB. The separate norm probes give the following readings, all in MiB.

| 10 GHz VV | RSS at relative entry | RSS at complex norm entry | Prior high | High at complex norm return | RSS at relative return |
|---|---:|---:|---:|---:|---:|
| Stock | 2,589.18 | 2,644.68 | 2,755.64 | 2,866.58 | 2,589.21 |
| Exact-support QR | 2,589.75 | 2,645.25 | 2,756.21 | 2,867.15 | 2,589.78 |

The complex norm raised each previous record by **110.945 MiB**. It reached about 221.90 MiB above its own entry RSS. NumPy 2.4.6 forms a conjugate and a product in this code path. Two complex temporaries plus the live real estimate account for 277.36 MiB relative to the outer entry, close to both measured increments. The later real norm did not set a new record.

This is an allocation hypothesis with measured call boundaries. Removing a temporary cannot save its full size if another phase already has a similar peak. Measure bounded column chunks of the same relative-error calculation next, including both norms and the expression that produces the estimate. Require identical decisions, cancellation points, integrity checks, workspace accounting and adversarial scale tests. **No new RAM allowance or forecast reduction follows from these probes.**

[Peak brackets](results/peak.csv) · [Memory events](results/peak_detail.csv) · [Function fingerprints](results/norm-source.csv) · [Tracing method](scripts/peak.py)

## 12. A second correction for genuinely difficult columns

The cambered 9 GHz case poses a stronger test of the failure seen on Linux and on the stock Windows foil. With the original basis, the second HH trial retained 79 vectors and added 24. At 311°, the magnitudes of the retained and new solution contributions were both about 2,022,721 times the magnitude of their sum in scaled coordinates. Basis vector 80 had an individual dimensionless error of 1.05e−15. Its coefficient magnitude was 36.20 and its amplification factor was **2,092,830**. Its realized contribution on row 8,114 was 2.080e−9. The full checked error was 1.897e−9. Individual terms can exceed the total because they cancel.

| 311° HH, cambered | Physical | Dimensionless | Sampled | Checked |
|---|---:|---:|---:|---:|
| Original reconstruction | 1.006e−11 | 1.897e−9 | 5.375e−10 | 1.897e−9 |
| One inverse application | 9.591e−15 | 1.809e−12 | 3.830e−13 | 1.809e−12 |
| Second on remaining failures | 1.502e−17 | 2.261e−15 | 1.166e−14 | 1.166e−14 |

The maxima in this table are for one angle in the two-step diagnostic. The additional application used the original inverse and only the 22 still-failing columns of the first 64. The new checked maximum on those 22 was 1.469e−14. The final five columns in the next chunk all passed on their first correction. The maximum over all 105 angles was **9.908e−13 at 289°**, on a column accepted after one step. The original one-step variant still refused and retried all 105. On the unmodified foil at 9 GHz, the two-step variant found no use for the second correction. Its 25 and 66 first corrections sufficed.

Here again exact-support QR avoided the issue earlier. The combined scaled solution-basis condition number on the cambered foil fell from 3.55 million to 139. Its first and second HH ranks were 78 and 24. The highest checked error in those two batches was 3.16e−14. The second correction is an experiment in **recovery**, independent of the preventive QR change. [Diagnostic summaries](results/diagnostic_batches.csv) · [Every correction step](results/correction_steps.csv) · [Recorded rechecks](results/rechecks.csv)

### Timed comparisons with up to two corrections

Each row uses two new pairs in opposite orders against unchanged PR #63. The retry and repair columns are **time inside the respective numerical recovery path**, included in angular time. A suspended later direct batch is outside the retry duration. The passive recorders and the extra products against dense LU were separate.

| Workload | Wall s | Change | Angular s | Stock retry s | Candidate repair s | OS peak MiB |
|---|---:|---:|---:|---:|---:|---:|
| 1–10 GHz | 405.84 → 385.17 | −5.09% | 75.62 → 55.65 | 18.03 | 1.36 | 2,886.5 → 2,889.0 |
| 8–10 GHz | 229.61 → 209.17 | −8.90% | 52.52 → 32.25 | 18.19 | 1.37 | 2,875.6 → 2,876.3 |
| 9 GHz, width 128 | 78.93 → 73.84 | −6.45% | 16.19 → 11.36 | 3.08 | 0.77 | 2,268.8 → 2,268.7 |
| 9 GHz, width 192 | 79.24 → 73.89 | −6.75% | 16.64 → 11.13 | 4.57 | 0.86 | 2,437.2 → 2,436.9 |
| 9 GHz, cambered | 79.21 → 73.19 | −7.60% | 18.03 → 11.81 | 6.21 | 1.07 | 2,641.7 → 2,641.8 |

The full-band mean changed from 273.53 to 272.62 s for assembly and from 40.28 to 40.47 s for factorization. The two high-band means were 146.87 → 146.86 s and 21.29 → 21.22 s. On the stock geometry, including both different widths, the second correction **never fired** and the fields matched the one-step captures exactly. The first step explains the savings on those grids.

On the cambered foil the second HH batch spent a mean 1.453 s reaching rejection, then 0.870 s repairing, including 0.215 s for the additional pass. Total batch times were 2.362 and 2.374 s. The mean sampled working set peaked at 1,499 MiB during the attempt and 1,555 MiB during the repair, with a separate mean peak of 1,975 MiB in private commit during repair. The earlier one-step tests spent 4.559 s per batch including complete fallback. This is a comparison between blocks. The timing pairs themselves always used stock controls. The maximum change from stock was zero for VV and 3.29e−12 for HH.

Neither correction fired on the first nine short cases or on the two 600 µm cases. Their fields matched stock. Mean process changes ranged from −0.67% on the mixed sheet to +0.60% on the slabs. These controls show the variation when no recovery work is needed. [Stage timings](results/process_summary.csv) · [Factor ranks](results/factors.csv) · [Step timings](results/rechecks.csv) · [Per-batch memory](results/batches.csv)

### What an independent dense solve says about the 22 columns

The new cambered LU reproduced the earlier dense fields exactly. The final capture, the two timed jobs, the instrumented job and the projection-on job all gave identical complex fields. The table follows the **same 22 columns** through all three stages of the capture. Each entry shows a maximum over those columns. It is a different process with a different validation draw from the earlier 311° diagnostic.

| Stage | Solver check | Dense physical | Dense equilibrated | Relative coefficient L2 |
|---|---:|---:|---:|---:|
| Reconstructed | 1.897e−9 | 1.006e−11 | 5.904e−10 | 6.200e−6 |
| After first | **1.809e−12** | 2.770e−14 | 6.146e−13 | 6.067e−9 |
| After second | 1.458e−14 | 2.770e−14 | 8.639e−14 | 6.044e−11 |

Of 84 original rejections across both HH batches, 67 also failed the dense tests. None failed the independent dense tests after a single correction. **The solver still correctly refused 22 of them.** Its dimensionless infinity-norm check and the reference's equilibrated 1-norm check measure different quantities. The extra pass reduced the maximum coefficient discrepancy on that subset by about 100×. The actual solver retained only the accepted results. [Each intermediate and final column](results/trial_errors.csv)

All 722 final columns passed the dense comparison, with peaks of 1.006e−13 physical and 4.335e−13 equilibrated. Maximum field differences were 1.696e−12 VV and 3.311e−12 HH. All 256 first-batch HH coefficient vectors equaled their one-step counterparts. All 105 second-batch vectors differed because the one-step route had retried the whole batch. The largest coefficient difference from dense LU on this two-step path was 3.890e−9 at 340°, an untouched angle next to the rejection range. The equivalent maximum was 6.903e−11 for stock, 1.284e−10 for support restriction and 3.819e−9 for one correction. [HH by angle](results/hh_transfer.csv) · [All-row sample metric](results/hh_metric.csv)

## 13. Independent checks before and after correction

**All 50,540 stock airfoil solution columns for the seven full-band methods passed.** These are ten frequencies, 722 columns per frequency and seven methods including unmodified PR #63. The table consolidates the earlier four primary and two supplementary comparisons with the final two-step capture. It counts a captured solution once, regardless of how many dense jobs checked it. Every recorded excitation matched its dense reference. The full-sweep fields for the two correction variants were byte-identical. Only the 7 GHz reference changed between the original and final dense blocks, with the same small differences reported in §10.

| 1–10 GHz maxima | Dense physical | Dense equilibrated | VV field | HH field | Relative coefficient L2 by block |
|---|---:|---:|---:|---:|---:|
| PR #63 | 2.466e−13 | 1.969e−13 | 3.679e−12 | 4.457e−12 | 1.211e−9 |
| Exact support | 2.466e−13 | 1.152e−13 | 3.679e−12 | 3.468e−12 | 9.836e−11 |
| Reorthogonalization | 2.466e−13 | 1.152e−13 | 3.679e−12 | 3.468e−12 | 9.836e−11 |
| Row weighting | 2.466e−13 | 1.423e−13 | 3.679e−12 | 3.467e−12 | 1.217e−10 |
| One correction | 5.552e−13 | 4.034e−13 | 3.679e−12 | 4.457e−12 | 1.416e−9 |
| Up to two corrections | 5.552e−13 | 4.034e−13 | 3.679e−12 | 4.457e−12 | 1.416e−9 |
| One-column screen | 2.466e−13 | 1.969e−13 | 3.679e−12 | 4.457e−12 | 1.211e−9 |

[Dense summaries](results/dense_summary.csv) · [Reference repeatability](results/dense_repeats.csv) · [Reference definitions](METHODS.md#independent-references)

### What the original rejections caught

The separate two-step capture stored all 122 rejected trial vectors on the stock foil and the results of their first corrections. It needed no second corrections. Counts in the first four numeric columns describe **the original rejected vectors before repair**. A failure in either dense measure counts as a dense miss. The last column shows the largest relative coefficient error among the rejected vectors at each step.

| HH batch | Native rejects | Sample alone over limit | Dense physical misses | Dense equilibrated misses | Max coefficient L2 before → after |
|---|---:|---:|---:|---:|---:|
| 8 GHz, first | 5 | 0 | 0 | 0 | 2.508e−9 → 3.526e−11 |
| 9 GHz, first | 25 | 0 | 0 | 0 | 5.084e−9 → 1.459e−10 |
| 9 GHz, second | 66 | 49 | 33 | 62 | 2.124e−6 → 1.474e−9 |
| 10 GHz, first | 17 | 0 | 0 | 0 | 3.964e−9 → 5.712e−11 |
| 10 GHz, second | 9 | 0 | 0 | 0 | 5.392e−9 → 5.007e−11 |

The native dimensionless check rejected all 122. **All 47 first-batch rejects met the independent dense tests** even before correction. The same was true at 10 GHz in the later batch. Those tests use different equation scales and norms. Replacing the native gate with the dense tests or the sampled result would lose sensitivity to a local excitation error.

In the second 9 GHz batch the situation changed. Only 273°, 274°, 337° and 338° of the 66 passed both dense tests before correction. At 310° the equilibrated dense error was 2.283e−10. The residual on the retained operator alone, evaluated with the same denominator, was 2.283e−10. The operator discrepancy was 9.886e−14. One correction reduced the former to 1.675e−13 while the discrepancy stayed near 9.886e−14. The total dense error became 2.624e−13. This isolates an error in the reconstructed solution that the existing inverse could remove. The operator term limits what that strategy can do on the coating and the separated bodies.

All 122 corrections passed both native and dense tests. The sampled results differ between the diagnostic and the capture because the validation draw changes. The retained-operator checks and failed angle sets agree. [Original and amended vectors by angle](results/trial_errors.csv) · [Final HH sample checks](results/hh_metric.csv)

### Would different sampled equations have changed the result?

At 9 GHz, varying the batch width changed which residual component was large. In the two-step captures using widths 128 and 192, respectively, 56 of 75 and 31 of 87 rejected trials also failed a dense test before correction. The 128-column trials reached **3.695e−12 physical** against only 2.389e−13 equilibrated. The 192-column trials reached **1.704e−12 physical** and **2.009e−12 equilibrated**. Every one of these 162 angles passed all tests after one correction. All seven methods together passed 10,108 captured column checks across the two widths.

For the six workloads below, the capture retained every rejected vector until the independent LU could check it. The 368 initial rejects included 216 that also missed at least one dense target. Of the 368 first corrections, 346 were accepted and 22 required a second correction. The final 2,166 HH columns therefore comprise 1,798 untouched, 346 corrected once and 22 corrected twice. Only the cambered second batch differed from the one-step solution, which had fallen back to a full retry.

The table uses the **same final vector** at each angle. It compares the actual live sample check, the largest reconstructed check among seven validation draws from the same case, and the maximum over **all** rows of the independently evaluated dense residual with the same sample-check scales. Each column gives independent maxima. Draws use the corresponding capture seeds. This test cannot reproduce every floating-point detail of the live products. [Calculation and limits](METHODS.md#is-the-difference-caused-by-sampling)

| HH workload | Corrected once / twice | Live sample | Seven draws | All rows | Angle of all-row maximum |
|---|---:|---:|---:|---:|---:|
| 8 GHz | 5 / 0 | 1.479e−13 | 2.149e−13 | 9.988e−13 | 251° |
| 9 GHz | 91 / 0 | 2.532e−14 | 9.903e−13 | 9.922e−13 | 47° |
| 10 GHz | 26 / 0 | 5.381e−14 | 3.961e−13 | 9.974e−13 | 63° |
| 9 GHz, 128 | 75 / 0 | 4.235e−13 | 7.195e−13 | 9.539e−13 | 7° |
| 9 GHz, 192 | 87 / 0 | 5.539e−13 | 7.872e−13 | 9.914e−13 | 218° |
| 9 GHz, cambered | 62 / 22 | 3.915e−13 | 5.124e−13 | 9.979e−13 | 47° |

All six all-row maxima were on **untouched columns**. At 8 GHz and 251° the live sample gave 1.955e−14. The all-row result was 9.98765e−13 on equation 7, about 0.12% below the limit. At 9 GHz one draw reached 9.903e−13 on the unchanged 25° solution. No final column exceeded the threshold in these calculations. The narrow margins support keeping the full set of original checks. This test on fixed solutions cannot guarantee the same decision with a different BLAS, mesh, QR or newly assembled operator. [2,166 final vectors by angle](results/hh_metric.csv) · [Every intermediate step](results/trial_errors.csv)

### High-band controls checked separately

The final 18 coefficient captures extend the independent check to the remaining six modes at 8, 9 and 10 GHz. Every one of these **12,996 columns passed**. The fresh LUs reproduced the original reference fields exactly for both polarizations. These untimed runs complete the coverage of the earlier measurements without adding performance pairs. The table gives maxima across the three frequencies.

| Additional mode | Dense physical | Dense equilibrated | VV field | HH field | Relative coefficient L2 by block |
|---|---:|---:|---:|---:|---:|
| Mask after QR | 2.466e−13 | 1.135e−13 | 2.809e−12 | 2.179e−12 | 9.836e−11 |
| Unit scale | 2.466e−13 | 1.603e−13 | 2.807e−12 | 2.185e−12 | 9.979e−11 |
| Discard basis after repair | 2.466e−13 | 2.642e−13 | 2.809e−12 | 4.281e−12 | 1.352e−9 |
| RHS-only screen | 2.466e−13 | 1.049e−13 | 2.811e−12 | 2.178e−12 | 9.836e−11 |
| Late screen | 2.466e−13 | 1.049e−13 | 2.809e−12 | 2.178e−12 | 9.836e−11 |
| Angular compression off | 2.466e−13 | 1.049e−13 | 2.811e−12 | 2.178e−12 | 9.836e−11 |

In total, the high band accounts for 28,158 columns from 13 methods. Including 1–7 GHz from the seven full-band methods gives **63,536 distinct stock-airfoil column comparisons** at the original batch cap. All passed the residual and complex-field targets. A small backward error still permits larger coefficient changes. The discard variant is one example. [Dense blocks](results/dense_rows.csv) · [Field maxima and angles](results/dense_fields.csv) · [LU repeats](results/dense_repeats.csv)

## 14. Separation and error concentration

The [600 µm pair](https://github.com/14cole/20261028_GRIM/blob/cbc136f06309194a1c2d9ae699460232b82f7b63/tools/GHOST/scripts/benchmark_geometries/bodies600.geo) and [100 mm pair](https://github.com/14cole/20261028_GRIM/blob/cbc136f06309194a1c2d9ae699460232b82f7b63/tools/GHOST/scripts/benchmark_geometries/bodies100mm.geo) have the same two asymmetric outlines, segment settings and materials. The left body moves 44.7 mm left and the right one 54.7 mm right. The midpoint shifts by 5 mm. Both meshes have 4,348 unknowns. Relative permittivity and permeability are 3.4 − 0.08i and 1 for the left body, 2.2 − 0.18i and 1.1 − 0.015i for the right. Both runs use 1 GHz and P1. Each field comparison is against dense LU on its **own** mesh.

**A narrow gap is unnecessary for this failure.** At 600 µm, 722 of 722 columns missed the equilibrated target. At 100 mm, 713 of 722 still missed it across the stock algorithm, each of the six experimental methods and the direct-compressed control. With angular compression off, the only passing columns in the latter case were HH at 311°–319°. All VV columns failed. Changing separation also changes interactions and can change the hierarchy and compression decisions. Two distances cannot establish a trend or a cause.

### Is the operator error confined to a few equations?

The direct controls use the retained compressed operator with all angular reconstruction turned off. For each angle we subtract the retained residual from the dense residual evaluated on the **same coefficient vector**. The difference estimates the effect of changing the operator. We sort the absolute equation contributions to its dense equilibrated numerator. Columns at right count the smallest number of rows needed to reach the indicated share. Each line uses the worst equilibrated angle for that channel, except for the tilted bridge where it uses the worst field angle. [Full VV rows](results/vv_controls.csv) · [Full HH rows](results/hh_controls.csv)

| Case, polarization and angle | Dense equilibrated | Retained part | Operator difference | Largest row | Rows for 50% | Rows for 90% |
|---|---:|---:|---:|---:|---:|---:|
| Coat HH, 141° | 1.189e−12 | 2.643e−14 | 1.187e−12 | 7.16% | 107 | 574 |
| 600 µm bodies VV, 73° | 1.538e−12 | 2.935e−17 | 1.538e−12 | 0.86% | 308 | 1,332 |
| 600 µm bodies HH, 55° | 1.465e−12 | 1.982e−14 | 1.464e−12 | 0.86% | 372 | 1,367 |
| 100 mm bodies VV, 333° | 1.656e−12 | 4.224e−17 | 1.656e−12 | 0.68% | 292 | 1,248 |
| 100 mm bodies HH, 125° | 1.348e−12 | 2.206e−14 | 1.347e−12 | 1.18% | 293 | 1,238 |
| Tilted bridge HH, 185° | 1.331e−14 | 1.281e−17 | 1.331e−14 | 2.52% | 290 | 2,459 |
| 60 µm bridge HH, 110° | 1.409e−14 | 8.003e−17 | 1.408e−14 | 0.81% | 597 | 2,664 |
| 600 µm bridge HH, 109° | 1.917e−14 | 2.893e−17 | 1.917e−14 | 0.35% | 739 | 2,771 |
| Four slabs VV, 166° | 1.314e−13 | 2.204e−17 | 1.314e−13 | 0.78% | 351 | 1,441 |

The two parts use a common denominator. Their norms need not add. On the separated bodies it takes more than 1,200 rows to account for 90% of the discrepancy in all four examples. The coating is more concentrated but still needs 107 rows to reach half. The broad distribution and the very small residual on the retained operator direct attention to compression error across many equations. These equation counts cannot identify the blocks responsible. The tilted bridge illustrates the additional need for a field check. The relative coefficient difference at 185° was 6.108e−10 with an equilibrated residual of only 1.331e−14.

### Would more validation rows catch the misses?

**Increasing the row count alone would miss every one of these discrepancies on the fixed vectors.** Seven fresh diagnostic processes verified exact equality of each direct excitation, solution and retained residual with the previous capture. They applied the existing physical and dimensionless sample-check ratios to **all rows** of the independent dense residual of each solution. This separates the effect of row selection from the definition of the metric. Nine row selections per case and polarization came from the eight earlier captures and the fresh process. These were replays of row choices on fixed vectors, with no effect on the solver's acceptance decisions.

| Direct case | Max live sample VV / HH | Max using every row VV / HH | Equilibrated misses | Field misses |
|---|---:|---:|---:|---:|
| Coated PEC | 3.65e−14 / 5.05e−14 | 5.42e−14 / 7.95e−14 | 361 HH | 0 |
| 600 µm bodies | 8.10e−14 / 8.18e−14 | 2.24e−13 / 3.53e−13 | 361 VV, 361 HH | 0 |
| 100 mm bodies | 8.79e−14 / 1.07e−13 | 2.30e−13 / 3.70e−13 | 361 VV, 352 HH | 0 |
| Tilted bridge | 1.79e−14 / 5.14e−13 | 3.56e−14 / 5.14e−13 | 0 | 82 HH |
| 60 µm bridge | 2.24e−14 / 3.65e−14 | 1.97e−13 / 1.20e−13 | 0 | 0 |
| 600 µm bridge | 6.30e−15 / 3.88e−14 | 1.12e−13 / 4.75e−14 | 0 | 0 |
| Four slabs | 1.50e−14 / 1.15e−14 | 3.97e−14 / 1.96e−14 | 0 | 0 |

None of **5,054 columns** exceeded 1e−12 using the sample-check formula across every row. None of 45,486 column and row-selection combinations exceeded it either. Yet the independent equilibrated check failed 1,796 of those columns. The 82 field misses occurred on a different geometry. At 185° on the tilted bridge, even the maximum of the two sample ratios over every row was 3.847e−13.

For the same residual and denominators, no subset can exceed the maximum over all rows. A weighted sum can still accumulate small errors across many equations. A small backward error can also coexist with significant forward or field error. Further tests should measure those quantities separately. This experiment does not rule out errors caused by sampling in **other** workloads, or effects of a new draw during hierarchical construction. [Per-vector checks](results/metric_columns.csv) · [Draws and maxima](results/metric_draws.csv) · [Process and field identity](results/metric_controls.csv)

### Timing at the larger separation

The twelve pairs at 100 mm used the same controls and reversal protocol as the earlier tests. There were no rejected angular columns in the 24 runs. Exact support won one of two pairs, 8.724 → 8.645 s on average (−0.91%). Angular work actually increased by 3.3 ms. The other changes ranged from −0.05% with two possible corrections to +0.91% for the one-column probe. No consistent improvement is established. The stock operators reported 331 geometry queries and 6,582,209 coefficients per target, with ranks 33 VV and 32 HH, inverse ranks 69 and 64, and 64 validation rows per channel. The direct-compressed fields were within 8.13e−12 VV and 4.27e−12 HH of dense LU.

## 15. Launch delays at width 128

The first 9 GHz width-128 block contained three long startups (§7). A later block repeated the three affected comparisons, each in both orders with identical settings. Every process in that later block reached frequency entry within 1.46 s. The original three slow starts are included in the combined change.

| Method | Original wall change | Later wall s | Later change | Later angular change | Combined wall | Combined frequency only |
|---|---:|---:|---:|---:|---:|---:|
| Exact support | −8.90% | 78.69 → 73.95 | −6.03% | −5.31 s | −7.48% | −6.78% |
| Row weighting | −3.15% | 78.89 → 73.61 | −6.70% | −5.30 s | −4.93% | −6.09% |
| One-column probe | +0.40% | 78.91 → 77.33 | −2.00% | −1.67 s | −0.80% | −1.86% |

Exact support and row weighting won four of four pairs each. The probe won three of four. When the stock process ran first, the combined probe estimate was +0.57%. With the experiment first it was −2.17%. The probe's earlier regression and later gain are consistent with a small angular saving sensitive to launch delays. No timing observation was removed. These boundaries include interpreter startup, imports and input preparation. The counters do not identify the underlying cause of those three long launches. [Order breakdown](results/order_effects.csv) · [All process boundaries](results/runs.csv)

## 16. Coverage and safeguards

The timing comparisons used 234 matched pairs in 468 isolated native processes. The 107 combinations of workload and method each had equal numbers of stock-first and experiment-first runs, for 117 pairs in each order. The offline audit verifies process order, adjacency, non-overlap, identical instrumentation within each pair and matching geometry work, ranks, retained storage and forecasts for all 912 paired operators, wherever the backend reports those quantities. The reference products and capture overhead never enter these times.

Across **329,232 matched complex values**, the largest normalized changes from each local stock control were 5.548e−14 VV and 9.088e−12 HH. The HH maximum occurred on the coating, even though both the stock and experimental solutions failed its dense residual target. Agreement with an existing implementation is insufficient to qualify a new one on its own.

### From timed fields to independently checked solutions

The [manifest](manifest.json) contains **810 solver processes** and two monitor controls. The 810 comprise 468 timed processes, 200 coefficient captures, 89 independent LU runs including rechecks, 29 projection checks, 16 diagnostics, four memory studies and four admission studies. Together they produced 1,280 frequency records across 25 cases. Four separate worker-delay controls and seven fixed-vector checks bring the total to **821 solver processes**, excluding tests and unsuccessful attempts.

Every capture has its own dense comparison. The 200 captures cover **144,400 columns** with zero recorded RHS difference. Each capture counts once even if an additional LU checked it again. Of these captures, 168 passed all independent targets and 32 had a miss. Those 32 are eight methods on each of the same four workloads.

All **991 frequency records** outside the capture and LU jobs reproduced the exact VV and HH field digest of a separate coefficient capture with the same method and workload. They cover 912 timing records, 42 diagnostic records, 29 projection checks, four memory studies and four admission studies. The 912 timings form 456 matched frequency comparisons. Each comparison includes 361 values per polarization. A digest match establishes identical stored complex fields. The independent coefficient and residual results apply to the named capture. Equality of far fields cannot establish equality of every coefficient in a different process. [Field coverage](results/dense_coverage.csv) · [Frequency records](results/frequencies.csv)

### Independent exceptions

Four workloads produced reproducible misses in the comparisons with dense LU. All four failed in unmodified PR #63, in every one of the six full comparison methods and when angular reconstruction was disabled. The table counts distinct angles per capture. Counts for both polarizations retain the repeated 360° endpoint.

| Case | Failed physical / equilibrated columns | Failed field angles | Where to look |
|---|---:|---:|---|
| Coated PEC | 0 / 361 | 0 | HH, all angles |
| 600 µm bodies | 0 / 722 | 0 | VV and HH, all angles |
| 100 mm bodies | 0 / 713 | 0 | VV and most HH |
| Tilted bridge | 0 / 0 | 82 | HH, worst at 185° |

These four cases account for 14,368 residual misses and 656 field misses over their eight methods. Counts across methods include repeated physical cases. [Each failed block](results/dense_rows.csv) · [Each field comparison](results/dense_fields.csv) · [Warnings](results/warnings.json)

### Verification of the experimental changes

Both solver checkouts remained detached at PR #63. The [opt-in research variants](scripts/candidates.py) load a pinned function by source hash, require unambiguous insertion points and run only in a child process. The original solver files are unchanged. The stock path uses the same timing instrumentation and no experimental dispatch.

* The final validation passed **2,136 test executions**. The original 146-test GHOST suite ran on stock and six variants with projection checking off and on, giving 2,044 executions. A further 46 isolated fault and boundary cases ran under both settings, giving 92. The earlier 1,808 executions overlap these tests and are reported separately. [Final results](results/tests.json) · [Test identifiers](results/test-index.json) · [Earlier results](results/tests-initial.json)
* The tests cover changed operator identity and same-tolerance rebuilds, inverse replacement, nonfinite corrections, an unavailable sample, a rejection one floating-point step over the bound, a failed later chunk, full retry, auto suspension, admission failure, integrity errors and cancellation. They also exercise new support in later batches, rare tiny nonzeros, rank-deficient reorthogonalization and a real sheet check. [Fault cases](scripts/safety.py)
* Ten separate [recorder fixtures](results/recorder-tests.json) passed after the mixed-sheet recording fix. The 29 independent projection-on checks reproduced the corresponding projection-off capture fields exactly. This is a field comparison on selected cases.
* Production acceptance remained unchanged. Each corrected chunk was private until rechecked. A failed chunk invalidated the partial reconstruction. The final complete retry used the original batch on one operator. The same-operator rule applies to retained bases as well as to corrections.

The tests cover the observed modes and injected failures on the pinned solver. They do not qualify concurrent in-process use, every material, arbitrary frequency resolution, all BLAS implementations, different thread budgets, or every cancellation interleaving. The experimental code has no production integration or validated memory forecast of its own.

### Runs excluded from numerical and timing summaries

[Thirteen attempt records](results/attempts.csv) cover the monitor setup, two early diagnostic failures including an access violation, six dense memory refusals, one rejected borrowed mapping, a stopped timing trial and its completed but unpaired control, and the mixed-sheet recorder error. The interrupted pair was rerun in full. A refused run contributes no speed or accuracy claim. Natural stalls, timing outliers, failed reconstructions, internal fallback and independent numerical misses from complete comparisons remain visible. The [chronological log](LOG.md) records the unsuccessful approaches and their resolution.

The [portable audit](REPRODUCE.md#inspect-without-a-solver-installation) distinguishes record consistency from numerical acceptance. Its normal mode verifies the observations, including the misses. `--require-dense-pass` must exit unsuccessfully for this evidence.

## 17. Decisions for independent review

1. **Validate exact-support QR first.** It removed the high-band refusals before any inverse repair, reduced coefficient error and repeated in both process orders. Its eligibility depends only on the projected excitation. Independently repeat on another numerical library and compare every per-angle check, coefficient norm and complex field, especially near a support transition and with tiny nonzero rows. Retain the original path when support is full or too short. Require evidence on dense-support workloads and short transfers before considering any default change.
2. **Investigate the retained operator and field discrepancies in parallel with numerical review.** Reproduce the coating, both sheet-free separations and the tilted bridge with direct angular solves. Attribute the dense-minus-retained product by interaction block on the fixed solution. Test whether an independent check sensitive to accumulated weighted error detects the first three. For the bridge, separate the sensitivity of the solved coefficients from far-field evaluation with the same field operator and fixed vectors. Keep all current validation rows, thresholds and dense comparisons.
3. **Keep checked correction as a separate recovery experiment.** One pass repaired all 122 stock rejects. The second pass earned its cost on the cambered case. Retain complete retry, private provisional results, live memory checks, cancellation, release integrity and generation checks. Test cost and peak memory with several failed chunks, refusal late in a batch, new material combinations and more than two extensions. No cross-version reuse. Neither screening nor correction can repair an inaccurate retained operator by itself.
4. **Target the actual RAM peak.** Measure the existing relative-error expression and both column norms with bounded temporary storage. Check all outputs and branch decisions, including extreme scales, zero RHS, integrity and cancellation. A lower allocation count alone is insufficient. Recheck the OS high water and preserve the forecast and the 1,024 cluster cutoff.
5. **Continue passive Windows tracing on future long runs.** Keep the counter sampler, buffered scheduler observer and stack trace in separate diagnostic processes. If another event occurs, align file operations, lock ownership and ordered-future waits with the host clock. Evaluate whether repeated unsuccessful cgroup lookups can be avoided on native Windows without losing a memory constraint. Do not infer a general speedup from summed open times. No machine-wide change is required for the supplied diagnostics.

The one-column screen can avoid some wasted work but leaves the following batch suspended. The RHS-only and late screens are weaker candidates. Extra orthogonalization greatly improved the orthogonality metric without a corresponding improvement in solution-basis conditioning over exact support. The timing comparisons offer no reason to bundle these changes into a first implementation.

**Review boundary.** This branch records Windows evidence only. It leaves product code and existing PR branches in place. The earlier merge of PR #63 did not include these experiments. Any product implementation requires its own review.
