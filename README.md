# GHOST 2D · Operator consistency, high contrast and dense retries

**Research only.** Keep production defaults and release criteria unchanged. All studies start at [main 9031e3af](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4). The scheduling study runs that revision directly. The angular and high-contrast studies use the [reviewed correction overlay](correction.patch) whose SHA-256 starts with adc9357c. Each prototype was evaluated separately.

[Reproduction](REPRODUCE.md) · [Review request](REVIEW.md) · [Offline checks](src/check.py) · [Results](tables) · [Prior research](https://github.com/14cole/20261028_GRIM/blob/876793169bad078cf49594c46871fb395aac7e2d/README.md) · [Windows observation](https://github.com/14cole/20261028_GRIM/blob/ac6f387b67f8db7ac34d4f6d4c9b615a02f22504/benchmarks/ghost-2d-windows-qr-recovery-97ecbdcd/FINDINGS.md)

## Decisions

1. Prioritize preventing unnecessary dense retries on machines without admissible disk scratch. Check Windows separately before changing a worker grant.
2. Request independent review of a single-operator rule for buffered angular sweeps. It protects previously returned directions within a polarization when a later batch triggers a rebuild. It cannot detect a missed residual on an unsampled row.
3. Separate solve error from fit error. An earlier correction can be a low-cost way to clear a solve-dominated exception. It leaves the underlying operator and the condition gate unchanged. No universal fit or new accuracy profile is proposed.

## 1 · Why a successful dense forecast still led to compressed retries

The automatic planner assigned the magnetic sweep to four workers. The dense worker needs both a factorization and a copy for residual checks. Admission subtracts live resident memory and retained worker allocations and includes a copy margin and workspace. With RAM-backed scratch, no disk discount was available. Initial reservations could be only a few MiB short after the first polarization. Later jobs could inherit much higher resident memory from a prior solve.

For example, in the first 6 GiB control, the 10 GHz worker started near 73 MiB RSS. Its copy headroom moved from +11 MiB to −4 MiB. The 6 GHz job began near 190 MiB, then missed the check by 40 MiB. A failed check can cause another backend to assemble and solve the same frequency. This explains why CPU width and average resident memory alone do not predict time.

**Two separate interventions** kept every copy, worker, cancellation and allocation safeguard in place.

* **Reserve** uses up to 256 MiB more per dense job from unused capacity. [The trial](src/slack.py) sums the largest feasible number of grants, including possible partner costs, leaves at least 25% of the remaining slack untouched and charges every additional byte to the parent. It declines to add anything when that worst group does not fit or any planned job needs temporary disk. This was tested only on complete, fresh, uncertified, automatic schedules.
* **Trim** calls glibc malloc_trim(0) only after a real refusal, then repeats the original admission check. This Linux experiment tests whether already freed allocator pages contribute to the refusals. It makes no request for more RAM. There is no assumption of equivalent Windows behavior.

All timed requests used 361 azimuths and both polarizations. These deliberately compact fixtures isolate the dense-worker issue. All frequencies were *planned* dense. They do not measure the mixed-backend estimator, whose earlier speedups [Claude attributed mainly to worker width](https://github.com/14cole/20261028_GRIM/blob/867ce35fc9cd34f58df9cfb9f23b1225d2266f82/orchestration/evidence/records/claude/G2D-0022-v001-review.md). In this test width stayed at four workers with one CPU each.

| Sweep | Intervention | Median wall seconds | Median peak tree RSS MiB | Total failed dense attempts |
|---|---|---:|---:|---:|
| Magnetic 1–10 GHz, 6 GiB | Reserve | 21.01 → 9.60 | 954 → 1,116 | 17 → 0 |
| Same magnetic controls | Trim | 21.01 → 10.28 | 954 → 1,069 | 17 → 0 |
| Magnetic 1–10 GHz, 4.3 GiB | Trim | 19.63 → 10.45 | 852 → 908 | 13 → 0 |
| Two unequal lossy bodies, 1/3/5/7/8 GHz, 6 GiB | Reserve | 14.67 → 5.80 | 879 → 881 | 4 → 0 |
| Impedance 1–6 GHz, 6 GiB | Reserve | 7.29 → 5.74 | 710 → 764 | 0 → 0 |

Two runs per arm in reversed order except impedance, which had one pair. The magnetic 6 GiB control is shared. The controls with no retries establish no reliable speed benefit. Results depend on the usable scratch disk, allocator, job order and machine. On the 6 GiB magnetic sweep, extra reservation eliminated retries while increasing the reservation peak from 4.505 to 5.505 GiB. At 4.3 GiB the padding rule would be inactive and the trim trial kept the same grants. Worst reservations remained within the respective budgets. RSS is sampled and can double-count shared pages. See also PSS in the tables. On the repeat of the unequal pair, wall fell from 13.90 to 5.55 s and RSS went from 876 to 886 MiB.

**Verification.** Every timed intervention returned exactly the same complex fields as its corresponding capture run. Candidate currents in the four capture sweeps passed all 22,382 physical and equilibrated column checks against separately assembled dense LU. These include two budgets for the same ten frequencies. Worst physical 1.01e−14, equilibrated 2.98e−15, candidate complex field 8.20e−14, control field 6.85e−11. Candidate magnitude and phase differences from dense were at most 1.25e−11 dB and 1.13e−10 degrees. None of the reference samples reached −80 dB. Timed currents were not separately captured. All gates passed. [Magnetic 6 GiB](tables/roomy-accuracy.json) · [Magnetic 4.3 GiB](tables/tight-accuracy.json) · [Lossy pair](tables/pair-accuracy.json) · [Impedance](tables/ibc-accuracy.json).

**Decision.** Investigate spare grant capacity as a cross-platform prototype. A glibc call in a solver would be platform-specific. Keep it as a diagnostic experiment. Test on Windows with normal and disk-constrained scratch, measuring total private commit, whole-tree peaks, worker grants and actual refusals. Compare with unchanged main at two and four workers. Do not infer a general 2× speedup from this fallback-heavy sample.

[Whole sweeps](tables/sweeps.csv) · [Per-frequency decisions and stage seconds](tables/jobs.csv) · [Copy checks in bytes](tables/capacity.csv) · [Field comparisons to the first control](tables/fields.csv)

## 2 · One operator version per buffered polarization

The [Windows study](https://github.com/14cole/20261028_GRIM/tree/ac6f387b67f8db7ac34d4f6d4c9b615a02f22504/benchmarks/ghost-2d-windows-qr-recovery-97ecbdcd) identified a change in HH during the second 27-angle batch of a P3 asymmetric coating. We replayed the real input at 1 GHz with weighted compression, 4,500 unknowns and both 361-column channels. The validation draws were 4301725588168052841 and 4318624578852667525. On this Linux build the draw sampled row 2842, yet the maximum physical error occurred on row 2819. All 48 HH misses persisted with direct RHS, widths 27 and 256 and one or four threads in the tested controls. The worst physical error was 1.042e−12. The solver gate passed.

We located the worst row with the dense oracle **after** solving. Then we chose the first positive seed that included it, 101. With no injected error the actual solver tightened its operator during batch 7. This is a directed counterexample, with no inference about the rate under random sampling. Two additional controlled runs returned 2e−12 from one sampled check in batch 2 or 10. Both exercised the ordinary rebuild and solve.

The [prototype](consistency.patch) rejects stale saved QR directions before forming a mixed proposal. The original correction overlay already guards the final proposal. The further change replays an affected buffered polarization from its first angle once, resetting its basis, restoring adaptive scores, clearing cached loads and keeping progress monotone. It rejects a subsequent change during replay. Once a streaming consumer has seen data it stops with an explicit discard error. A caller with external side effects must handle that failure. There is no transactional rollback of streamed rows.

| HH scenario | Original physical misses | Replay misses | Original peak-normalized field error | Replay error | Angles replayed |
|---|---:|---:|---:|---:|---:|
| Recorded validation draws | 48 | 48 | 8.21e−12 | 8.21e−12 | 0 |
| Directed draw, batch 7 | 0 | 0 | 8.21e−12 | 1.88e−13 | 189 |
| Forced sampled refusal, batch 2 | 0 | 0 | 1.88e−12 | 1.88e−13 | 54 |
| Forced sampled refusal, batch 10 | 48 | 0 | 8.21e−12 | 1.88e−13 | 270 |

All three replayed results had the same field digest, with just generation 1 in HH. The original results retained columns from both generations. VV remained at 7.49e−11 against dense. No equilibrated miss was found here. Validating one polarization against its final operator does not guarantee that the operator approximates every row of the intended matrix.

On two alternating repetitions per arm, four-thread solver wall time without capture was 20.20 → 20.17 s on the clean path and 30.81 → 32.32 s after the batch-10 trigger. The latter cost about 4.9% extra to recompute the affected angles. Median peak RSS on the triggered case moved from 441 to 447 MiB. All eight timed outputs matched the corresponding audit digests.

[Generation decisions](tables/generations.csv) · [Validation draws, checks, digests and event traces](tables/generations.json) · [204 solver tests](bench/regression.txt) · [9 focused tests](bench/targeted.txt)

## 3 · High-contrast error attribution

Use the dense system A, retained operator H and delivered currents x. The signed residual is b−Ax = (b−Hx) + (H−A)x. A correction using H addresses the first term. Better compression is needed when the second term dominates. Maxima over columns can occur at different angles, and the norms of the terms do not add linearly.

The [experiment](src/contrast.py) compares the existing weighted fit W, stronger row weighting R and two-sided buried-interface weighting I. L, E and F apply the same earlier correction to W, R and I respectively. For non-sheet solves the trial triggers a single retained correction above 1e−13, preserving the 1e−12 post-correction check. No rule chooses a candidate from its dense answer.

Eighteen audited configurations cover displaced, lobed, oval and concentric interfaces, electric and magnetic contrast, loss, multiple mesh sizes, P2 and fit-seed variation. These are related tests. Four are new held-out configurations. All have 361 directions and both polarizations. Historical W and I rows come from [the pinned previous study](https://github.com/14cole/20261028_GRIM/blob/876793169bad078cf49594c46871fb395aac7e2d/tables/contrast.csv), joined only after matching all 14 overlapping dense reference digests. Repeated current measurements take precedence. All R, E and F audits are local to this study.

| Fit and correction | Physical misses | Equilibrated misses | Field misses |
|---|---:|---:|---:|
| W · weighted | 0 | 618 | 1,405 |
| R · stronger rows | 0 | 0 | 379 |
| E · stronger rows, earlier correction | 0 | 0 | 96 |
| I · buried interfaces | 0 | 0 | 281 |
| F · buried interfaces, earlier correction | 0 | 0 | 0 |

Counts are per 12,996 columns per arm and include diagnostic returns. F reached at worst 3.44e−14 physical, 1.07e−13 equilibrated and 8.23e−11 channel-peak field differences. Fourteen of the 18 configurations overlap the earlier study. Two cases failed the condition gate in every method, including dense. The separate resonance challenges in section 4 defeat the apparently clean F result. R was cheaper in the worst case. Its largest storage premium over W was 10.6%, versus 68.4% for I. The median premiums were only 0.18% and 0.58%. The relative cost on the most demanding interfaces matters more than the median.

**Mechanism on the 4,800-unknown irregular core.** Under R, the maximum retained-system contribution to equilibrated error was 7.11e−13. The operator term was 1.22e−13. E corrected 49 solved columns before reconstruction. The retained contribution fell to about 2.2e−14 and the operator term set the error floor. The VV field error fell from 4.81e−10 to 3.68e−11, eliminating 283 field misses at the same 27,994,012 coefficient requests, maximum rank 221 and 305.34 MiB of retained operators. Two reversed-order timings per method gave 25.42 s versus 26.01 s, 618 versus 616 MiB peak. F reached 2.96e−11 but required 463.62 MiB of operators. **The condition estimate was 3.02e6. The strict gate still fails, even for dense LU.** This is a diagnostic comparison only.

**Concentric control.** For a 768-sided coating with core permittivity 400, W missed the equilibrated target on 361 columns. Its operator contribution reached 2.84e−12. R reduced the total to 7.35e−14 at 137.8 MiB retained versus 136.7 MiB for W and 230.1 MiB for I. The [previous dense mesh series](tables/previous-series.json) gave VV errors 7.49e−4, 1.87e−4 and 8.29e−5 at 256, 512 and 768 sides, consistent with second-order convergence. The 768-side dense digest was reproduced here. Across the fits on that mesh the independent cylindrical series discrepancy was about 8.29e−5 VV and 7.51e−5 HH, essentially the same as dense at that mesh. Matching LU addresses numerical error within a discretization. It does not remove faceting error.

[Aggregate residuals and fields](tables/contrast.csv) · [Batch decomposition and series](tables/contrast.json) · [Historical controls](tables/prior.csv) · [Isolated timings](tables/timing.csv)

## 4 · Directed follow-up to Claude's independent counterexamples

The [independent review of G2D-0022](https://github.com/14cole/20261028_GRIM/blob/867ce35fc9cd34f58df9cfb9f23b1225d2266f82/orchestration/evidence/records/claude/G2D-0022-v001-review.md) identified field errors on requests that passed the condition gate. We tested two of those requests and nearby controls, separately from the 18-configuration set. These are forced compressed solves. Automatic ordinarily chooses dense for these sizes.

| Case | I field misses | F field misses | A field misses |
|---|---:|---:|---:|
| 1.88 GHz, 1,200 unknowns | 0 | 0 | 0 |
| 1.90 GHz, same mesh | 150 | 83 | 0 |
| 1.90 GHz, fit seed 7 | 151 | 85 | 0 |
| 1.92 GHz, same mesh | 0 | 0 | 0 |
| εr 900, 1.13 GHz, 1,040 unknowns | 32 | 32 | 32 |

**Solve-dominated.** A applies one correction to every nonzero retained solve residual on I, including the solves feeding the angular basis. At 1.90 GHz, condition 995,508, the I residual was under the 1e−12 check. F corrected 39 VV directions and left a 9.94e−14 first-batch error, enough to miss 83 fields. A lowered the retained contribution from 1.07e−13 to 9.72e−17. The full error plateaued at 1.10e−14 due to the operator term. Peak-normalized field error fell from 3.27e−10 to 1.11e−11. The same fix worked with a second seed. This does not establish that every compressed solve should pay for a correction.

**Fit-dominated.** At εr 900 the 32 field misses survived direct RHS and A. The operator contribution reached 1.11e−13. Z retained the ordinary correction behavior of I and changed only its hierarchical fit tolerance to 1e−13. It reduced the operator term to 4.71e−15 and cleared the 32 misses with both direct and automatic RHS. Peak field error fell from 1.65e−10 to 1.89e−11, coefficient requests rose from 2,431,692 to 2,500,136, retained memory from 33.45 to 33.96 MiB and maximum rank from 56 to 81. This is a diagnostic tightening inside an experiment, with no relaxed acceptance checks.

Two alternating timings per arm gave 5.29 s for I, 5.42 s for F and 5.54 s for A at 1.90 GHz. At εr 900 the I and Z medians were 4.62 and 4.69 s. All timed field digests matched their audits. This small fixture cannot bound the cost on large systems.

[Directed results](tables/resonance.csv) · [Full component breakdown](tables/resonance.json). No new finding is asserted for the third, nested exception from Claude's review. The reference decomposition uses a full dense matrix. It cannot serve as a low-cost automatic selection rule. The next question is whether a bounded check of sensitive interfaces distinguishes solve error from operator error before a full rebuild.

## Boundaries

One Linux x86-64 container, Xeon Platinum 8573C, 4 CPU quota, 16 GiB memory limit. Python 3.13.5, NumPy 2.4.6 and SciPy 1.17.1. Tests used independent processes, OpenBLAS, the [shipped native libraries](bench/host.json) and no mirror LU. Timing comparisons are small samples. The solver test suite and untimed correctness work ran concurrently. Timed jobs ran sequentially. During the initial pair-control sweep, local scratch briefly filled while checking an archive. The published solver fields, solver telemetry and timing files were intact, the sweep already had no eligible disk scratch, and we repeated the pair in reverse order. Treat the first pair time as potentially confounded. No Windows, macOS or GPU run, no network-backed spool, no large multi-socket scaling, no claim of general physical accuracy or speedup. The native Windows session remains the desktop reference.

The studies preserve the 1e−12 physical, 1e−12 equilibrated and 1e−10 complex-field comparison limits. Diagnostic calls permit collection after a condition-gate failure and report that failure explicitly. No solver settings, production defaults or resource forecasts on main were modified.
