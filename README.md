# GHOST 2D · Assembly, inner flux and numerical checks

**Linux research · 20 December 2026 · [Product baseline 9031e3af](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4)**

**Next decision** — continue native validation of the adjacent-panel patch. The condition and compression experiments have identifiable costs. They remain research. No change to the production solver, thresholds, forecasts or interface is proposed in this record.

[Windows assignment](WINDOWS.md) · [Independent review](REVIEW.md) · [Methods, source pins and replay](REPLAY.md) · [Scorecards](tables/) · [Inventory](SHA256SUMS.txt)

## Larger asymmetric assembly

The [touching-panel patch](https://github.com/14cole/20261028_GRIM/blob/b2aa194a1091dd73606156b814e49a0d79326680/touching.patch) evaluates Cartesian components separately and reuses basis values. Input quadrature and operation order are unchanged. Each validation cell covers 361 integer azimuths and both polarizations. Dense and compressed results each matched their own baseline bit for bit across all three cases, including every right-hand side and solution batch. All 2,166 compressed columns passed both independent residual limits. [188 unit tests passed.](bench/p1-suite.txt)

| Body | Unknowns | Threads | Field vs dense | Physical | Equilibrated | Operator / inverse max rank |
|---|---:|---:|---:|---:|---:|---:|
| Skewed PEC | 4,096 | 1 | 3.47e-13 | 3.39e-13 | 4.96e-14 | 17 / 38 |
| Disjoint lossy dielectric pair | 4,096 | 1 | 1.00e-11 | 1.59e-13 | 6.11e-13 | 32 / 50 |
| Lossy magnetic body | 5,120 | 4 | 7.92e-12 | 8.23e-15 | 2.29e-13 | 31 / 67 |

These are maxima. Field error is relative to each channel's peak. Condition estimates ranged from 541 to 68,434. Coefficient requests, retained operator bytes and maximum ranks matched. The four-thread magnetic solve was an accuracy check. [Validation files](mono/)

### Time to completion

Four alternating pairs of fresh processes per row. Times are medians in seconds. RSS is process peak in MiB. Each comparison uses standard hierarchical compression and automatic angular compression.

| One worker | Wall before → after | Change | Faster pairs | Assembly before → after | Peak RSS before → after |
|---|---:|---:|---:|---:|---:|
| PEC | 19.82 → 17.52 | −11.6% | 3/4 | 13.24 → 11.53 | 363.0 → 362.9 |
| Pair, loaded host | 26.06 → 26.61 | +2.1% | 1/4 | 17.35 → 18.00 | 381.6 → 382.7 |
| Pair, lighter load | 14.77 → 13.25 | −10.2% | 4/4 | 10.26 → 8.58 | 382.6 → 382.2 |

The loaded run shared CPU quota with flux studies. The repeat used the normal affinity and fewer other jobs. The factorization stage, outside the patch, varied by +10.2% even on the repeat. These numbers cannot predict a desktop percentage or establish a memory saving.

The most repeatable effect was local. On identical incoming quadrature batches with execution order reversed, adjacent integration used 32.5% less thread CPU time on the PEC and 36.1% less on the pair. The candidate was faster on 68 of 68 and 70 of 72 calls. The two kernels returned identical bytes for all 18,024 panel pairs. This component is only part of assembly.

[Main pairs](tables/timing.csv) · [Lighter repeat](tables/repeat.csv) · [Matched kernel calls](tables/panel.csv)

## High-contrast HH sensitivity

Two asymmetric nested dielectrics with relative permittivity 400 in the core. The outer material is 3.4 − 0.08i. Each shape received 20 distinct fit seeds and 361 HH fields per seed. All runs in this section use isolated experimental fitting code. The default fit has separate controls below.

| Native single-HH path | Petal, 0.85 GHz | Offset ellipse, 1 GHz |
|---|---:|---:|
| Unknowns | 3,008 | 8,832 |
| Actual median peak-normalized field error | 2.01e-11 | 2.80e-11 |
| Actual worst error | 3.67e-11 | 7.45e-11 |
| Projected median after exact inner flux rows | 3.96e-12 | 3.18e-12 |
| Projected median after exact inner flux self-blocks only | 3.98e-12 | 3.23e-12 |
| Projected median, rank cap 4 on those blocks | 1.44e-11 | 2.13e-11 |
| Projected median, rank cap 12 | 6.98e-12 | 1.51e-11 |
| Rank 12 worsened the projection | 0/20 | 3/20 |

The self-block links the inner flux rows to source coefficients with the same interface and side. Its exact replacement improved the **projected** peak in 40/40 runs. All 14,440 actual unmodified HH results on this path passed the comparison. The largest physical and equilibrated errors were 2.01e-14 and 5.18e-14 respectively. This single-channel experiment cannot rule out a failure in paired assembly.

A second screen used the dense coefficient matrix as a cached oracle. It also isolated the self-block. Attempting rank 12 across *all* inner flux sources raised the projected peak on 5/20 petal and 3/20 ellipse seeds. The dense replay changes the kernel and the fitted blocks. It is a separate sensitivity study.

[Single-channel runs](tables/native.csv) · [Dense coefficient replay](tables/flux.csv)

### Solving with an actual correction

The rank-12 prototype queries only selected strips of the inner flux self-blocks. It applies the estimated operator defect to the computed HH solution and runs one extra inverse action per angular batch. The measurements below use the returned electromagnetic fields and fresh all-row checks. No dense coefficients or reference fields enter the correction. Each paired comparison checks that the original solution hashes agree.

| HH configuration | Seed | Before | After | Misses before → after | Extra CPU s | Peak MiB before → after |
|---|---:|---:|---:|---:|---:|---:|
| Ellipse, paired | 32 | 1.16e-10 | 1.49e-11 | 46 → 0 | 4.28 | 911 → 1013 |
| Ellipse, paired | 33 | 1.57e-10 | 3.21e-11 | 83 → 0 | 4.64 | 911 → 979 |
| Ellipse, paired | 34 | 1.18e-10 | 1.61e-11 | 51 → 0 | 4.27 | 912 → 1013 |
| Ellipse, paired | 36 | 2.34e-11 | 1.02e-11 | 0 → 0 | 4.63 | 912 → 1006 |
| Petal, single | 33 | 1.81e-11 | 4.52e-12 | 0 → 0 | 2.31 | 290 → 314 |
| Petal, single | 36 | 2.31e-11 | 3.42e-12 | 0 → 0 | 1.58 | 290 → 315 |
| Petal, single | 47 | 3.39e-11 | 9.02e-12 | 0 → 0 | 2.22 | 290 → 314 |

The intervention reduced the maximum field discrepancy on all seven pairs. Across 2,527 HH comparisons, the count above 1e-10 fell from **180 to 0**. Three seeds were selected for prior failures, so this is a regression set. Both all-row residuals already passed before intervention. The paired run assembles VV and HH together and uses automatic angular reconstruction. The separate path assembles HH alone with direct angular solves. Because both factors change, the difference between these two studies cannot be attributed solely to pairing. Seed 33 here gave 83 misses against the single-channel dense reference versus 82 in the earlier two-channel study. Treat the near-threshold count as reference-dependent.

**Hold the correction.** The ellipse required 5.9–6.1% extra coefficient requests, 7.25 MiB of added factors and indices, 68–101 MiB more peak RSS and 4.27–4.64 CPU seconds of extra work. Petal needed about 3.1% more requests, 24–25 MiB more peak RSS and 1.58–2.31 extra CPU seconds. Each seed had one matched pair. The extra stage is real even when whole-job timings fluctuate. The next test should fold the strips into assembly with bounded workspace and no additional inverse action, then challenge the result on paired unseen shapes. A blind global correction is not justified.

[Intervention data](tables/correction.csv) · [Per-run diagnostics](correction/)

## Coated PEC · fitting versus angular reconstruction

One eccentric coating, seven controls including a thread repeat. Sweep P1 from 512 to 928 chords per loop at 1.55 GHz, include 0.90 and 2.10 GHz, a P2 comparison and four threads. The original 704-chord four-thread field digests match the [previous assembly controls](https://github.com/14cole/20261028_GRIM/tree/b2aa194a1091dd73606156b814e49a0d79326680/mono).

| Fit, automatic RHS | Equilibrated misses / 5,054 | Worst equilibrated | Worst field | Field misses |
|---|---:|---:|---:|---:|
| Standard | 2,166 | 5.29e-12 | 1.10e-10 | 24 |
| Weighted | 0 | 7.67e-13 | 3.36e-11 | 0 |

Turning angular compression off reproduced both miss counts. All 2,166 standard residual misses were HH. Six controls lost every HH column. The maximum retained-system contribution was 2.19e-13, while the operator contribution reached 5.29e-12. All physical checks passed. At 928 chords the standard fit also missed the field criterion on 24 angles. Weighting raised retained bytes by 0.3–1.6% and changed requests by approximately −0.1% to +5.5%. These cases do not justify universal weighting.

In the dense P1 study, changing the 1.55 GHz mesh from 512 to 704 chords changed peak-normalized VV/HH by 9.51e-5 / 7.26e-5. From 704 to 928 the differences were 4.54e-5 / 3.45e-5. Shape and discretization still matter much more here than the iterative or compression errors. This comparison does not establish a continuum solution. The weakest sampled coating value was about −37 dB, so these cases provide no test of a −80 dB null. The exploratory magnitude and phase budgets remain outside the production rules.

[All coating runs](tables/coat.csv) · [Residual split by batch](coat/)

## Condition probe width

For every dense LU, evaluate all scaled inverse columns in blocks. Compare the product estimator at the fixed seed using six balanced orderings per system. Ten of 32 systems exceeded the 1,000,000 cutoff. The seven misses at width 2 come from related petal and weak-loss families. They are deliberately selected challenges.

| Probe columns | Fixed-seed misses / 10 | Misses on weak-loss control / 64 streams | Sum of per-system median CPU seconds |
|---:|---:|---:|---:|
| 2 | 7 | 25 | 2.72 |
| 8 | 0 | 1 | 3.28 |
| 16 | 0 | 0 | 4.72 |

The weak-loss VV case has full-column condition 1,012,459. Width 2 estimated 956,644 and passed. Widths 8 and 16 failed the gate with the normal seed. Width 8 missed again at stream offset 16, confirmed on the actual LU. The wider widths increased aggregate estimator CPU by 21% and 73%, respectively. These percentages concern only estimation. All three widths produced identical fields on three 361-angle controls. A wider probe changes which results qualify. Any finite lower-bound estimate may still miss. Keep this separate from a speed proposal and avoid a threshold-based recheck band until its blind spots are understood.

[Conditions](tables/condition.csv) · [64 streams](stream/streams.csv) · [Probe repetitions](conditions/)

## Limits

Linux CPU only, one machine. The largest full operator had 8,832 unknowns. This work does not validate Windows, all geometries, independent analytic electromagnetic fields, energy balance, bistatic reciprocity, true deep nulls or automatic fallback under memory pressure. Existing evidence for those subjects retains its original scope. No experimental selector, tolerance level or backend was added. External review applies only when posted against this revision.
