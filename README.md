# GHOST 2D • Mixed frequency scheduling and high-contrast compression

**Research disposition — keep testing the scheduler. Hold all fitting changes.** This is an isolated Linux experiment on [main at 9031e3af](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4). No production edits, Windows results, policy changes or approvals are implied. See the [reproduction guide](REPLAY.md), [paired costs](tables/timing.csv) and [review request](REVIEW.md).

## Mixed sweeps

Each trial used four available cores and the same public Automatic solver with a fresh mesh per frequency. The new planner offered two workers with two cores each in place of four one-core workers. Timings include planning, startup, fallback and output in memory. They exclude geometry file loading. Peak memory is the sampled sum of parent and child RSS. Per-channel peak-normalized field comparisons are against the unchanged sweep on the same mesh. The results below are single measurements per arm.

| Sweep | Main → candidate, s | Peak MiB | Largest complex difference | Gate |
|---|---:|---:|---:|---|
| Stock airfoil, integer 1–10 GHz | 563.6 → 484.9 (−14.0%) | 7,793 → 4,902 (−37.1%) | 9.90e−13 | All pass |
| Asymmetric magnetic body, 2/4/6/8/47/48 GHz | 74.3 → 67.6 (−8.9%) | 2,665 → 2,400 (−10.0%) | 9.58e−13 | All pass |
| Asymmetric impedance body, 1/2/3/4/42 GHz | 64.3 → 48.2 (−25.1%) | 1,336 → 1,265 (−5.3%) | 1.74e−14 | All pass |
| Unequal lossy bodies, 2/4/6/8/39/40 GHz | 180.8 → 92.1 (−49.1%) | 2,818 → 3,164 (+12.3%) | 2.61e−11 | Both fail at 39 and 40 GHz |

All 27 matched frequencies returned 361 azimuths per channel (19,494 complex comparisons, zero over 1e−10). The two failing frequencies on the unequal bodies had identical fields and estimated condition numbers of 8.59e6 and 9.09e6, above 1e6. Exclude them from qualification. The first baseline on this fixture overlapped other tests and is labeled pair-main. The table uses pair-main2. See [all 11 runs](tables/sweeps.csv), [all 75 jobs](tables/jobs.csv), [per-frequency comparisons](tables/fields.csv) and [airfoil bounds](tables/air_bound.csv). The estimated bound versus earlier dense LU is 1.24e−11 through 4 GHz on the airfoil. At higher frequencies the reference is a schedule control.

### What changed and what failed

[The experimental patch](mixed.patch) targets fresh, uncertified, monostatic P1 global sweeps with automatic worker count and backend, double precision, exactly four available cores, 3–32 points, no recovery directory, no temporary-disk forecasts and a full set of funded jobs. It retains the original on a missing job, a changed predicted backend, changed angular batch, incompatible CPU grant or reforecast refusal. It keeps live memory admission, parent retry and the original backend selection. Neither native assembly nor the QR overlay is included.

The planner simulates the existing first-fit dispatch using work estimates. It skips even trying the second plan if an ideal two-team run at 1.5× speed cannot beat the original by 10%. It reprices every job, caps the assumed gains at 1.2× compressed and 1.5× dense, and requires an estimated 10% improvement. The model does not predict measured seconds. It also gives dense jobs at most 256 MiB extra for copies from 75% of the remaining headroom divided across the two workers. It reserves this only if every concurrent pair containing a dense job can still fit. A compressed pair exceeding the budget still waits. The live dispatcher also accounts for retained output.

* Airfoil illustrates the benefit of team width. With four workers, at most three ran and the largest pair could not overlap. Two workers could overlap 10 and 8 GHz. Simply requesting two on unchanged main took 497.5 s and 4,653 MiB. The 2.5% gap to the new candidate is too small to attribute to the padding.
* The extra allowance failed to prevent dense RAM refusals. Counts on main → candidate were 2 → 3 airfoil, 1 → 3 magnetic, 2 → 4 unequal bodies and 0 → 0 impedance. On airfoil and the pair every proposed dense job on the candidate finished compressed. On the magnetic case one of four remained dense. A fixed planning contract does not guarantee an identical realized backend.
* The impedance control kept four dense and one hierarchical job on both trees. A [separate refusal](tables/replay.csv) injected before the 2 GHz worker solve caused one parent replay in 50.5 s total, within 1.52e−14 of the successful candidate. Four unaffected frequencies remained bit-identical.
* [Five planner tests](bench/policy.txt) include 3,000 randomized grants (1,229 proposed, 1,771 unchanged), CPU caps, failed repricing, cancellation, backend and batch changes. [188 regression tests](bench/regression.txt) passed on the scheduler tree.

**Next scheduler trial.** Remove the copy padding as an isolated ablation. Measure residual allocation headroom immediately before dense LU in a reused worker. Compare dense-first dispatch with starting the expensive compressed jobs first under both spare and constrained memory. Include main with an explicit two-worker count. Require fewer wasted attempts, matched gate status, and repeated native Windows evidence before considering selection. Do not weaken the forecasts.

## High-contrast transmission

The [driver](src/sample.py) builds two dielectric interfaces, checks 722 returned columns per configuration against one independently assembled dense LU with direct angular right-hand sides on that mesh, and retains separate defect terms. For solution x, exact discrete operator A and retained operator H, the residual b−Ax equals (b−Hx) + (H−A)x. Each term uses the same physical and equilibrated denominators. The maxima of the two terms may occur at different angles. Same-mesh agreement measures algebraic accuracy. It cannot establish continuum accuracy.

Two trees isolate the effects. g400 uses unmodified main with in-memory fitting hooks. q400 and the supplemental grid use the independently reviewed QR and correction patch. The latter contains multiple changes, including correction and recovery. These tests do not isolate a QR-only speedup. The buried dielectric has relative permittivity 400, with shell 3.4−0.08i and unit permeability. The reference grain at 1.13 GHz has 1,040 unknowns, an off-center irregular core, and estimated condition 568,466. Forced compression is intentional. Small cases will commonly use dense LU under Automatic.

| Asymmetric grain | Worst equilibrated | Equilibrated misses | Worst field | Field misses |
|---|---:|---:|---:|---:|
| Main, standard | 3.52e−11 | 657 | 1.55e−8 | 496 |
| Main, weighted W | 1.43e−11 | 32 | 5.46e−9 | 201 |
| Main, interface I | 1.43e−11 | 32 | 5.66e−9 | 32 |
| Correction, standard | 3.26e−11 | 657 | 1.55e−8 | 496 |
| Correction, W | 2.50e−13 | 0 | 4.88e−10 | 180 |
| Correction, I | 8.81e−15 | 0 | 1.20e−12 | 0 |

On main with I, the retained solve contributed 1.43e−11 while the operator contributed 8.68e−15. With correction the largest solve term fell to 2.41e−15. Standard fitting still left 3.26e−11 of operator error after correction. The two interventions address different errors.

### What was tested

[In-memory fitting rules](src/contrast.py) apply during far-list construction. They read only solver information. No reference field or case name enters the rule.

* W is the existing weighted experiment. R squares its extra row multiplier. T uses W with global fit tolerance 1e−13 on the grain as an expensive comparator.
* I adds a multiplier on both source and test unknowns at a buried interface. Take the larger magnitude ratio across the two materials for permittivity and permeability. For a jump of at least eight, use the fourth root capped at six. Exterior interfaces keep W. J adds R to I. These are empirical choices. The threshold has no physical certification.
* P applies a row-only multiplier in the corresponding flux channel. Q applies both row and column multipliers there. TE uses the permittivity jump and TM the permeability jump. Shared cross samples can make a change to one channel visible in the other. [Four tests](bench/boost.txt) cover orientation-independent ratios, permutation, threshold, caps, support and polarization.
* The grid includes magnetic interchange, a rotated oval core, a lobed core, a lossy magnetic core, P2, mesh refinement, four workers, direct RHS, fit-seed changes and cylindrical controls. [Cases](src/cases.py) use chords per loop, core contrast, shape, GHz, fit seed (zero retains product seed), degree, threads and RHS mode. [Compact audits](tables/contrast.csv) and [batch-level results](tables/contrast.json) include every case and exception.

### Matched results

| Same 17 corrected requests, 12,274 columns per fit | Physical misses | Equilibrated misses | Field misses |
|---|---:|---:|---:|
| Standard | 0 | 8,904 | 5,766 |
| W | 0 | 618 | 1,351 |
| I | 0 | 0 | 281 |

These are correlated requests, including seed, angular and worker variants. On the 15 condition-passing requests I cleared all 10,830 columns. W had 361 equilibrated and 1,075 field misses in that subset. The 17-case intersection excludes the uncorrected g400 and the two extra seeds with no stock run. Additional seeds 1 and 3 on the original grain passed with I as well. Seed 33 reached 8.22e−11 field error. P failed 291 field comparisons on the grain and 183 at P2. Thresholds stay 1e−12 physical and equilibrated, 1e−10 complex error relative to each channel peak, and 1e6 conditioning. The external audit is broader than the product's checks.

**Counterexample.** On the 4,800-unknown refined grain the condition estimate reached 3.02e6. I reduced the equilibrated discrepancy to 7.16e−13 but missed 281 field checks, worst 5.07e−10. W missed 276. The dominant term with I was the retained solve, about 7.11e−13. Further fitting cannot remove that term. Even though R, P and Q passed the residual limits, they missed 283, 286 and 279 field checks. The 2,304-unknown refinement also failed the condition gate. No failed result qualifies for automatic selection.

**Physical control.** A [separate cylindrical expansion](src/series.py) matches the scalar trace and its material-scaled derivative at radii 45 and 100 mm, using outgoing Hankel functions of the second kind at 1 GHz. Orders 32 and 48 agreed within 1e−13. Worst relative complex differences for I were 7.49e−4, 1.87e−4 and 8.29e−5 at 256, 512 and 768 chords per loop, consistent with second-order mesh convergence. At 768 chords the complex discrepancy against dense LU was only 1.84e−12. The phase and magnitude targets under study are numerical comparisons. There is no new continuum accuracy guarantee, especially near nulls.

### Fit costs and recommendation

All **38** timed runs produced the same field digest as their corresponding audit. They exclude extra dense products and captures. Values below are medians of two corresponding runs in reversed order on the small grain and cylinder. The 4,800-unknown stress case is a single timing per method. Time includes the solver call with condition estimation. RSS is the process high-water mark and retained MiB sums both channel operators. They measure different quantities.

| Corrected request | Method | Solve s | Peak MiB | Retained MiB | Maximum rank |
|---|---|---:|---:|---:|---:|
| Grain 1,040 | W | 4.27 | 181 | 33.3 | 42 |
| Grain 1,040 | I | 4.32 | 182 | 33.4 | 48 |
| Cylinder 3,072 | W | 13.52 | 366 | 136.7 | 61 |
| Cylinder 3,072 | I | 15.80 | 463 | 230.1 | 111 |
| Grain 4,800, condition fail | W | 26.78 | 620 | 306.3 | 226 |
| Grain 4,800, condition fail | I | 30.19 | 785 | 463.6 | 274 |
| Grain 4,800, condition fail | R | 25.44 | 610 | 305.3 | 221 |

On the cylinder I fixed 361 equilibrated misses but required 18.37 million coefficients compared with 11.73 million for W. The one-channel Q variant retained 224 MiB and cost 15.27 s. Its saving was modest. The grain changed little at 1,040 unknowns, then grew sharply at 4,800. Keep all variants in research. Next, measure rank growth per interaction list and separate solve refinement from operator error on the failing mesh. Use fresh holdouts and independent convergence references. Avoid an automatic fit switch based on a sampled residual alone.

### Scope and provenance

Linux only. No new Windows, macOS or GPU measurements. The scheduler and fit experiments are independent. Savings cannot be multiplied. Dense references for the fit study cover the same numerical assembly and mesh. The cylinder series independently checks the physical formulation only for the concentric family. No new energy, reciprocity, below −80 dB guarantees, broad mesh-convergence or real out-of-memory claims. Angular errors, low signal counts and dB diagnostics are included where measured. No accuracy requirement was relaxed. See [offline verification](bench/check.txt) and [review scope](REVIEW.md).
