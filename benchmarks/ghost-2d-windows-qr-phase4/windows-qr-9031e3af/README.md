# GHOST 2D · Phase 4 Windows engineering review

[Reviewer handoff](HANDOFF.md) · [Reproduce](REPRODUCE.md) · [Field and angle inspector](ANGLE-INSPECTOR.html) · [Data dictionary](DATA.md) · [Research log](LOG.md)

## Decision

**Keep the exact-zero QR change under independent review. Hold a general switch to weighted fitting or a combined automatic default.** The patch fixes an avoidable error in the angular reconstruction of a coated target. On the original airfoil it avoids three complete HH retries. On one P3 high-contrast mesh it lowers the worst weighted field error but adds five HH failures. Direct solving fails at the same angles. Other experiments expose failures in the approximation of the physical operator, including failures with angular compression switched off. A tighter fit helps in some of these cases and fails in others.

Treat the angular change and the operator fit as separate decisions. Testing them only as a bundle would attribute the wrong mechanism to improvements on full-support problems. There is no evidence here for adding a user-facing accuracy choice. See the [independent assessments and next experiments](SELECTION.md).

## What changed on Windows

The primary target is the original `coatLarge` with 5,832 unknowns at 1 GHz, P1, standard coating potential, VV and HH, 0° to 360° inclusive and 256 + 105 directions per channel. Each entry is the count of equilibrated backward errors above 1e−12 out of 722. The two Windows budgets give the same counts. All nine Windows combinations pass the physical and field checks on this target.

| Angular path | Standard fit | Tight fit | Weighted fit |
|---|---:|---:|---:|
| Off | 722 | 0 | 0 |
| Ordinary automatic | 722 | 202 | 245 |
| Automatic with support QR | 722 | 0 | 0 |

* The original tight-auto HH peak is **4.41853e−12 at 74°**. An unmodified replay at the current pin reproduced every prior numerical comparison. The patch removes exactly zero rows before QR on the projected excitation, restores the full row layout for the solve and preserves verification on the original problem. It skipped 1,960 rows on each of four proposals. No nonzero element of the projected input was discarded.
* The source kit gives 722, 28 and 47 ordinary misses on Linux. Reprocessing its numerical records confirms those counts. Peak directions and the number of failures differ across platforms. Both platforms clear all misses on this test with either improved fit and the patch.
* With support QR, **both tight and weighted passed all 4,332 columns** across the six original P1 coatings at each thread budget. These counts cover one frequency, geometry set and ordering. Qualification changes with mesh, material, frequency and polynomial degree.
* The four-path 1–10 GHz airfoil study passes all three limits on **28,880 returned columns per thread budget**. At 10 GHz the one-thread captures match their four-thread counterparts byte for byte. They share the [independent four-thread dense reference](AIRFOIL.md#one-thread-10-ghz-dense-admission) after Windows declined an additional LU on commit headroom. Ordinary automatic QR rejects 5, 25 and 17 first-batch HH directions at 8, 9 and 10 GHz per fit. Both support paths accept those batches. Solved right-hand sides decrease from 2,558 to 1,549 per sweep. Avoiding direct recovery increases some HH coefficient errors in the final 105 directions.

A live random sample hit a row that the all-row dense audit had identified earlier. An exact [replay of the operator rebuild](REBUILD.md) reproduced the changed field. The rebuild cleared 103 physical misses. Ordinary QR still had 25 equilibrated misses in the second batch. On that same draw both the rebuild and support QR were needed for the compressed weighted result to pass.

The [original replay](PRIMARY.md) includes the full fit matrix, the smallest public angle count that triggered the failure, archived fingerprints, causal error attribution, Linux comparison and operator costs. A separate [storage investigation](STORAGE.md) traces a 312.89 MiB increase to far-interaction assembly on the 6 GHz airfoil. The [airfoil investigation](AIRFOIL.md) covers the original retry angles and the accuracy cost of avoiding them.

## Measured cost on the primary target

Each comparison has eight alternating matched pairs of fresh native processes per thread budget. Percentages are medians of the paired solver changes. Time and working set are separate arm medians. The same weighted method has a different sample of processes in each row.

| Threads | Change | Solver seconds | Paired change | Working set MiB |
|---:|---|---:|---:|---:|
| 1 | Standard ordinary → weighted support | 14.775 → 15.332 | +3.85% | 595.6 → 599.5 |
| 4 | Standard ordinary → weighted support | 9.819 → 10.252 | +4.44% | 603.6 → 606.5 |
| 1 | Tight support → weighted support | 25.560 → 15.346 | −39.77% | 627.6 → 599.6 |
| 4 | Tight support → weighted support | 15.706 → 10.247 | −34.77% | 767.7 → 608.3 |

The first two comparisons trade time for accuracy. The last two compare passing alternatives. In all 32 pairs the direction of the time difference agrees with the corresponding Linux observation. At fixed fit the QR change alone shifts the primary median by at most 0.42% in either budget. Assembly accounts for most of the difference between fits. The [cost breakdown](PERFORMANCE.md) includes process wall time, CPU, commitment, stage results, anomalous pairs and repeats.

The [one-thread airfoil sweep](AIRFOIL.md#one-thread-110-ghz-sweeps-in-one-process) saved 5.32% with standard fitting and 5.37% with weighting when only QR changed. The combined change saved 3.51%, with 92.51 MiB more median peak working set. At fixed support QR, weighting took 2.18% longer.

On the [four-thread airfoil sweep](AIRFOIL.md#four-thread-110-ghz-sweeps-in-one-process), the QR change alone saved **5.13%** with standard fitting and **5.63%** with weighting at four threads, winning all eight fixed-fit pairs. The combined change saved 4.35% against standard ordinary, increasing median working set by 94 MiB. At fixed support QR, the weighted time result varied with execution order. Eight more four-thread fit pairs added 0.82% solver time with support QR and 0.88% with ordinary QR. The 6 GHz storage increase reproduced even with a single direction and zero QR calls.

A [separate four-thread QR retest](AIRFOIL.md#four-thread-qr-retest-after-the-timing-alerts) confirmed the direction in all eight new pairs. Solver savings were 4.84% with standard fitting and 5.35% with weighting. About 95.5% of the total seconds saved in this retest came from 8–10 GHz. Across 52 timed sweep pairs, all 1,040 frequency outputs matched the separate accuracy captures. The [timing review](tables/sweep-review.md) retains the original CPU and stage alerts.

## Why a general release is premature

| Case | Result at four threads | Consequence |
|---|---|---|
| Original P1 square, 1 GHz, refined | Weighted support has 21, 0, 361 and 361 HH equilibrated misses at 640, 720, 800 and 960 subdivisions per side. The counts repeat with angular compression off. | The passing 480 grid does not qualify the same material and boundary at higher resolution. |
| `coatLarge` P2 and P3 on the same original mesh | Weighted support fails 361 and 495 columns. Tight support passes P2 and fails 361 P3 columns. | The peak retained HH E at P3 is small with support. The operator contribution is sufficient for failure. |
| `coatSkew` P3, 1 GHz | Weighted has 103 HH physical violations, including with compression off. The worst is 1.19226e−12 at 205°. | A single row escaped the live sample. One rank-24 far block dominates the error. Tight uses rank 24 there too and passes. |
| `coatSkewHigh` P1, 1.350 GHz | Weighted support has 123 VV field misses even though every physical and equilibrated residual passes. Peak F is 1.25233e−10. | All-row backward errors alone cannot certify a field. Nearby frequencies on the same mesh can pass. |
| `coatHighN56` P3, 1 GHz | Weighted support increases HH F misses from 45 to 50. Both backward-error checks pass. The 28 tight support misses are disjoint from those 50. | Ordinary QR partly cancelled the discrepancy at the five angles. Neither whole fit qualifies. |
| `coatHigh` P3, 1 GHz | Weighted and tight support exceed at least one limit on 510 and 500 columns, respectively. All 361 HH columns exceed the equilibrated limit with either fit. | Tight cannot serve as a universal recovery. The two fits also exchange VV passes in both directions. |
| `coatHigh` P1, 1 GHz | Standard support adds 26 HH field misses compared with ordinary QR. | The ordinary angular error partially cancelled the operator error. The new field misses already failed a separate test. |

[Counterexamples](COUNTEREXAMPLES.md) gives the failed row, complex field decomposition and short examples. [Tested reductions](tables/witnesses.md) link the failure groups to the smallest verified requests, including actual reduced QR execution. [Every shortened trial](tables/reduced.md) includes failed minimization attempts.

## What changes under each comparison

The full 361-angle audit has **1,102 captures and 795,644 returned columns**. A further 509 short captures cover 35,136 columns. The [matched comparisons](tables/population.md) use distinct requests within each contrast. A request has 722 columns. The table counts a column once if it exceeds **any** of P, E and F. New counts previously passing columns that fail under the second method. A recovered request must pass all 722. The sets include targeted stress tests and intentionally different thread budgets, widths and orders. They are not a sample of production prevalence.

| Change | Requests | Failing columns before → after | New | Cleared | Whole requests recovered |
|---|---:|---:|---:|---:|---:|
| Standard ordinary → weighted support | 111 | 45,786 → 4,264 | 0 | 41,522 | 57 |
| Standard ordinary → standard support | 91 | 35,085 → 35,085 | 0 | 0 | 0 |
| Tight ordinary → tight support | 64 | 4,965 → 1,952 | 42 | 3,055 | 22 |
| Weighted ordinary → weighted support | 161 | 12,102 → 7,234 | 17 | 4,885 | 30 |
| Tight support → weighted support | 154 | 5,543 → 8,175 | 4,279 | 1,647 | 4 |

No previously clean **whole** request failed on switching QR within a fit. Some previously passing individual directions did. Against standard ordinary, 18 of 111 requests still fail with weighted support. An initially low-quality baseline can hide tradeoffs. Weighted support introduces 206 new physical and 551 new field violations in that comparison, all on columns already outside a different limit. The [six grid controls](tables/boundary.md) test this directly.

**Automatic selection has a measurable limit.** In the matched support comparison, 116 requests pass both fits, 16 pass tight alone, four pass weighted alone and 18 pass neither. Even knowing the answer and choosing the better fit per request leaves 4,279 failed columns. The two fits share 3,896 failing positions. A fit selector by itself cannot guarantee the stated accuracy. These figures count exact input repeats once. The 154 distinct requests include 146 with actual support reductions and eight passing tiled controls. The [all-trials inventory](tables/fit-limits.md) includes eight additional repeats.

## Basis of comparison

| Item | Value |
|---|---|
| Repository | [14cole/20261028_GRIM](https://github.com/14cole/20261028_GRIM) |
| Original Windows pin | `1d5501c38f8ac1cfdad332112dba51587b389874` |
| Unmodified control | `9031e3af37857db4cd78c330b57722d0f03885a4` |
| Candidate | Same commit with [the supplied patch](support-9031e3af.patch) applied only in a detached comparison checkout |
| Kit source | `9253e580a9db8fccbd4b1fd1bb369d9631de5c24` on `benchmarks/ghost-2d-windows-fit-9031e3af` |
| Candidate patch SHA-256 | `cad0915fae5e2c64e47d3956f7b854ab5f154d2ae42d805d9bb441fa8dccf27e` |
| Phase 2 fixtures | `62c42d35bae5956856ecae67f4eb566c18cd4758` |
| Platform | Native Windows 11 Home, Ryzen 7 9800X3D, 8 cores / 16 logical processors, 32 GiB installed, Balanced power plan |
| Runtime | 64-bit CPython 3.13.18, NumPy 2.4.6, SciPy 1.17.1, psutil 7.2.2. One or four assembly and BLAS threads |
| Audit | Physical P ≤ 1e−12, equilibrated E ≤ 1e−12 and peak-normalized complex field F ≤ 1e−10. Both polarizations, including the terminal 360° sample in the original grid |
| Preserved settings | Standard coating potential, original quality and cancellation checks, operator version separation, 1,024 cluster cutoff, original forecasts, unmodified default settings and complete-batch recovery |

Independent dense LU uses the same discretization and all physical rows. The audit retains separate residual contributions from the solved system and the operator approximation. **Same-mesh agreement tests the algebra.** The separate [physical comparison](PHYSICS.md) measures discretization effects. The [method](METHOD.md) defines the norms, instrument boundaries, profile differences, reference controls and sampling limits. [System data](results/host.json) and [runtime details](results/platform.json) identify the executable environment.

## Fresh replay of the documented commands

I ran the [replay driver](scripts/delivery_check.py) from a copy of the harness with an empty output directory. It used the same two detached source checkouts and pinned inputs. I repeated the full primary, mesh and switch controls and the three short commands in the [reproduction guide](REPRODUCE.md#replay-one-finding).

All **89 processes** finished, including 74 H-matrix solves and 15 new dense references. Each H-matrix solve received a different validation seed from its original. All **336 batch fingerprints** and all **30 numerical tables** matched. The uncompressed CSV comparisons cover 43,844 returned columns and 8,794 dense columns. The replay also reproduces 12,818 columns above at least one limit. This is a check of replayability on this host. These cases do not increase the main test population or timing sample size. [Process and seed records](results/replication/jobs.csv) · [Numerical hashes](results/replication/tables.csv) · [Batch identities](results/replication/batches.csv)

## Evidence map

| Review question | Evidence |
|---|---|
| Were the inactive paths identical and the active path exercised? | [Identities](results/identity.csv) · [Robustness and guards](ROBUSTNESS.md) · [QR proposals](results/proposals.csv.gz) |
| Which solutions fail? | [Complete accuracy table](tables/accuracy.md) · [Channels](tables/channels.md) · [Paired changes](results/transitions.csv.gz) · [Budget changes](tables/threads.md) |
| Could either fit cover every case? | [Shared failures and differences](tables/fit-limits.md) · [All matched fits](results/fit_limits.csv) |
| What changed in the live operator rebuild? | [Seed replay](REBUILD.md) · [Triggered checks](results/replay/traces.csv) · [Channel outcomes](results/replay/accuracy.csv) |
| What happened before recovery? | [Original angular checks](tables/recovery.md) · [Pre-retry airfoil records](tables/attempts.md) |
| What does it cost? | [Cost assessment](PERFORMANCE.md) · [Accuracy and cost together](tables/joint.md) · [Timing](tables/timing.md) · [Stage times and storage](tables/stages.md) · [Order effects](tables/stability.md) · [Isolated frequencies](tables/air-costs.md) · [Four-thread sweeps](tables/series.md) · [One-thread sweeps](tables/series-one.md) · [Four-thread repeats](tables/series-follow.md) · [Cost interaction](tables/cost-interaction.md) · [Four-thread QR repeats](tables/series-recheck.md) |
| Which runs were unusual? | [Per-run review](tables/deviations.md) · [Within-sweep counters](tables/sweep-review.md) · [Independent repeats](tables/retests.md) · [Chronological record](LOG.md) |
| Can it be checked offline? | [Reproduction commands](REPRODUCE.md) · `SHA256SUMS.txt` · [Verifier](scripts/verify.py) |

This is a local research package. It contains the supplied experimental patch, source harness, input definitions, reduced numerical records and reproduction instructions. The original captured arrays remain outside the portable package. No product branch, default or threshold was changed.
