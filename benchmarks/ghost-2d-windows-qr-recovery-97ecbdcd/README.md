# GHOST 2D on Windows · QR, correction and recovery

Independent review of the first patch in [evidence 97ecbdcd](https://github.com/14cole/20261028_GRIM/commit/97ecbdcd7ed5645ebf5cfc1ac2c1e7b9e7678c12). The work is local. No existing branch, PR or solver default was updated.

**Recommendation.** Retain the exact-support QR and checked correction work for review. Hold general adoption pending an explicit decision on operator consistency across a request and a review of the remaining operator errors. Keep automatic recovery subject to the existing memory, integrity and cancellation checks. Keep weighted fitting experimental. The most useful next work is to improve operator accuracy and its verification, especially for asymmetric, high-contrast and high-order coatings.

| Question | Windows result |
|---|---|
| Does the new patch resolve the primary failure? | Yes with tight or weighted fitting, as did Phase 4. All 722 columns still fail the equilibrated audit with the standard fit. |
| Does the new patch add value beyond Phase 4? | Yes on the nested and tiled examples. It cleared 515 remaining backward failures per thread budget across the four admissible Linux examples. On three larger forced tiles it cleared another 306 failures at four threads. |
| Does it resolve the prior Windows failure catalogue? | No. All 136 groups reproduced, including all 17 priority labels. On 63 distinct full settings Q and R failed exactly the same columns. |
| Is there an accuracy regression? | Yes. On the standard nested εᵣ 100 grid R added 17 VV field errors and removed two relative to Q. Every column was already failing the equilibrated check with that fit. Relative to B, the failure-selected coating set had 61 newly failing and 1,465 newly passing columns. |
| Is the airfoil faster? | R reduced solver time by 4.826–5.195% against B at fixed fit and was 0.074–0.182% slower than Q in paired medians. All airfoil columns passed. I measured no airfoil RAM saving. |
| What merits a release decision? | A real in-place refit correctly discarded a numerically passing reconstructed batch. Previously completed batches stayed in the returned sweep on the old operator. The public exception path replayed whole requests in the separate fault tests. |

[Handoff](HANDOFF.md) · [Full numerical tables](results/NUMERICS.md) · [Clean timing tables](results/COST.md) · [Cases and mechanisms](FINDINGS.md) · [Interactive angle review](REVIEW.html) · [Evidence map](DATA.md) · [Reproduction](REPRODUCE.md) · [Research log](LOG.md)

## Experimental contract

| Arm | Revision and source |
|---|---|
| B | Unchanged `9031e3af37857db4cd78c330b57722d0f03885a4` |
| Q | Same base plus the earlier Phase 4 support-only QR patch from `8124e8c999a16dcb70fcfab50e171e84a5d6abce`, enabled in its own processes |
| R | Clean detached base plus only [01-qr-correction-recovery.patch](01-qr-correction-recovery.patch) from `97ecbdcd7ed5645ebf5cfc1ac2c1e7b9e7678c12` |

R's patch SHA-256 is `adc9357c1b5b7fb8abdc1903a0c15d20c5bae1977afca9c24756feb42fc9ba7c`. All 15 before/after file pairs, the earlier patch, four source revisions and 255 kit entries were verified. The native suites passed 188, 193 and 204 tests respectively. See [pins](results/pins.json), [unit results](results/unit.json) and [host](results/host.json).

- Windows 11 Home 10.0.26300.10251, Ryzen 7 9800X3D, 8 physical and 16 logical processors, 31.1 GiB visible memory. CPython 3.13.18 x64, NumPy 2.4.6, SciPy 1.17.1, psutil 7.2.2, OpenBLAS builds 0.3.31.188.0 and 0.3.30.
- Native double-precision CPU. Matching assembly and BLAS limits of one or four threads. Standard coating potential, 1,024 cluster cutoff, no symmetry shortcut, original admission policy, live checks and fallback limits. The main controls use P1, 1 GHz, both polarizations, 0° through 360° inclusive in 1° steps. Width 256 yields 256 + 105 columns. The half-frequency example uses 128 + 128 + 105. Higher orders and reduced configurations follow the original requests.
- An independent B process assembled the full dense operator and solved with LU and RHS compression off. The audit requires identical discretization and RHS, evaluates every delivered row and column and separates the retained residual from the operator contribution. At the higher airfoil frequencies a mapped reference was charged in full. Both physical and equilibrated limits are **1e−12**. The peak-normalized complex field limit is **1e−10** per channel. All three limits and the native checks must pass for a successful request.
- Clean children use ordinary validation draws. Instrumented runs use reproducible draws and preserve RHS, delivered coefficients, residuals and solver events. The two costs are kept separate. Negative percentages below indicate less time or memory. A paired median is the median of the six within-repeat changes. It need not equal the ratio of the two displayed medians.

Read [METHOD.md](METHOD.md) for equations, thresholds, sampling and scope. The [run inventory](results/runs.csv) includes each actual backend, thread setting and resource counter. Across the 74 main plans, 2,520 processes completed and 14 strict invocations were rejected as expected. The 1,428 captures provided 689,982 solution columns and 318 LU audits supplied 129,698 reference columns. These totals include 17,328 diagnostic solution columns and 2,888 diagnostic reference columns on εᵣ 400. All 24 diagnostic captures kept a failed quality verdict. The 774 clean processes produced 1,422 public calls and 1,026,684 complex field values. The 31 specialist diagnostics, 11 stack probes and 54 worker replays are separate. The [independent offline verifier](scripts/offline.py) recomputes the quotients, fields, acceptance masks, paired differences and order checks. A [separate index](raw-sha256.csv.gz) identifies the local raw files by relative name, size and SHA-256.

## Accuracy

### Primary case and the five Linux examples

The following Windows counts apply at **each** thread budget. There are 722 columns per full case. The entries in the middle are equilibrated failures. Physical failures were zero in these rows. Field errors are separate and can overlap. The Linux column reports the independent re-evaluation of the supplied baseline arrays and residual records.

| Input | Fit | Linux B | Windows B | Q | R | Windows field and acceptance |
|---|---|---:|---:|---:|---:|---|
| coatLarge P1 | Standard | — | 722 | 722 | 722 | Fields passed, equations failed |
| coatLarge P1 | Tight | — | 202 | 0 | 0 | Q and R passed |
| coatLarge P1 | Weighted | — | 245 | 0 | 0 | Q and R passed |
| 0.5 GHz coating | Weighted | 300 | 282 | 0 | 0 | Q and R passed |
| Nested εᵣ 100 | Weighted | 44 | 43 | 43 | 0 | Fields passed on all arms |
| Nested εᵣ 200 | Weighted | 303 | 301 | 301 | 0 | B and Q missed 112 at one thread and 111 at four. R passed |
| Nested εᵣ 400 | Weighted | 348 | 351 | 351 | 0 | **Rejected** on every arm including LU. B and Q had 310 diagnostic field misses. R had zero |
| 1 GHz forced tiles | Standard | 15 | 171 | 171 | 0 | All fields passed. Only R passed every equation |

For coatLarge at 5,832 unknowns, tight B peaked at **4.41853e−12 HH at 74°**. Weighted B peaked at 4.61630e−12 at the same angle. With tight and weighted R the worst equilibrated values fell to 2.70007e−13 and 5.38662e−13. No correction was invoked on those two successful primary runs. Q and R returned the same solution and field bytes. Angular compression off also cleared these B misses. The standard-fit error persists in the operator.

Of the five Linux examples, four met the strict condition requirement. Across these 2,888 columns per thread budget, B/Q/R missed **797/515/0** backward checks. The new VV correction on weighted εᵣ 100 and 200 updated batches of 33 and 7 basis vectors. Without angular compression, B and Q still missed 96 and 301 respectively, and R again passed. The original half-frequency issue needed only the support change. The tile correction count on the 1 GHz example was zero. R extends the support treatment to tiles.

The fifth example has a condition estimate of about 1.15 million against the original 1 million limit. All 14 strict attempts failed, including both dense controls. The [diagnostic comparison](results/linux_pairs.csv) is informative because Windows and Linux disagree. The corrected weighted VV field peaked near 5.5e−11 on Windows and 4.78e−10 on Linux with 328 Linux misses. Maximum VV ranks were 93 and 96. Even the 15 and 171 baseline tile misses had no common angle. Neither platform’s count is a universal prediction. No diagnostic result overrides [the strict rejections](results/strict_rejections.csv).

### Prior Windows cases and asymmetric controls

All 136 labels reproduced on the full grid, the archived shortest request and the active QR request. These are 408 checks across 168 distinct requests. The full labels collapse to 43 grids and 63 tested fit/grid configurations. The 17 requested F labels cover seven full grids and ten fits. The table counts unique failed columns within each configuration. Across budgets and fits there can be multiple observations of the same physical angle. This is a failure-selected population.

| Full archive, 45,486 columns per arm | B | Q | R |
|---|---:|---:|---:|
| Physical misses | 206 | 206 | 206 |
| Equilibrated misses | 16,530 | 14,951 | 14,951 |
| Field misses | 7,478 | 7,398 | 7,398 |
| Missed at least one test | 19,757 | 18,353 | 18,353 |
| Requests passing native gate | 63 | 63 | 63 |
| Requests passing all independent tests | 0 | 0 | 0 |

Of R's 61 additions to the B failure union, 58 persisted under the independent compensated sensitivity probes. The official count remains 61. F032 HH 68–69° and F046 VV 295° were reference-sensitive. The latter flipped even between identical-seed fresh four-thread processes. [The catalogue](results/CATALOGUE.md) and [case findings](FINDINGS.md) identify all priority inputs and their smallest tested witnesses.

F005 has 103 HH physical errors linked to one asymmetric P3 coating. F013 has 123 VV field errors despite passing both backward checks. F019 retains 361 HH weighted equilibrated failures. For F020–023 even one 198° incidence without QR reproduces the P3 failures. F032, F053–055 and F093–098 still have high-contrast failures. The operator and field decomposition indicates that further refinement against the same retained operator cannot reliably recover these cases.

On the separate set of 26 controls per budget, seven standard H-matrix configurations failed. Each arm had 2,781 equilibrated and 82 field misses. The two body-pair cases contributed 722 and 713 equilibrated violations. Tilted60 contributed the 82 HH fields. The magnetic and skewed coating controls improved with weighting. All 13 nominal weighted controls passed, including cases on tiles where that switch has no effect. This result alone cannot justify a weighted default.

Three larger forced-tile controls at four threads added 20, 39 and 247 B and Q equilibrated misses on the asymmetric P3, nested εᵣ 100 and larger 7,752-unknown coating. R cleared all 306 and passed all 2,166 columns. The sampled-row cost and timing appear below.

## Stock airfoil from 1 through 10 GHz

Both fits, both budgets and all three implementations passed all **86,640** delivered columns in the accuracy measurements. R's maximum physical, equilibrated and field errors were 2.47e−13, 3.07e−13 and 4.23e−12 or less. Q and R produced identical coefficients and fields across this sweep. All 160 historical B and Q channel checks reproduced their mesh, excitation, solution and field hashes.

At 8, 9 and 10 GHz, B rejected 5, 25 and 17 proposed columns in the first HH batch and retried **all 256** each time. Across both fits and budgets, 188 failed proposals caused 3,072 retry columns. Both QR runs avoided those retries. The total number of solved columns dropped from 10,232 on B to 6,196 on Q and R, including differences in later basis reuse and suspension. R required no retained correction on this sweep. [Exact rejected angles](results/airfoil/rejected.csv) and [per-channel numerical results](results/airfoil/channels.csv) are included.

The clean comparison used 72 fresh processes, each making ten public calls in ascending GHz order. Each setting used all six B/Q/R permutations. The table shows median solver seconds followed by paired changes. All 1,440 clean channel fields matched their corresponding audited captures.

| Threads | Fit | B s | Q s | R s | R vs B | R vs Q | R vs B peak MiB |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | Standard | 611.65 | 579.76 | 580.00 | −5.125% | +0.074% | +0.27 |
| 1 | Weighted | 633.08 | 599.40 | 600.45 | −5.195% | +0.138% | +0.48 |
| 4 | Standard | 465.72 | 443.12 | 443.62 | −4.826% | +0.162% | +1.92 |
| 4 | Weighted | 470.39 | 445.92 | 447.49 | −4.972% | +0.182% | +0.43 |

R was faster in 24 of 24 comparisons against B and slower in 24 of 24 comparisons against Q. The angular stage fell by 29–30% relative to B. R's weighted fit added about 91–93 MiB versus its standard fit and cost 2.13% at one thread and 0.68% at four. There were no airfoil acceptance failures for weighting to clear. At the highest frequency the separate 28,402-unknown reference reached about 13,325 MiB working set. That audit is excluded from the timings.

**Timing anomaly.** The last three four-thread rounds were about 12% faster than the first three on all arms. The largest change was in operator assembly. CPU time fell as well. The direction of both paired contrasts held in both halves, with stable solver work and fields. The earlier 9.85-second pause did not recur in these 72 sweeps. The longest flat CPU-counter interval was 0.437 s before the first frequency. There is no evidence here to attribute the common shift to a particular operating-system event. All observations were retained. See [time variation](results/timing/VARIATION.md) and [frequency, stage, process, RSS and commitment tables](results/COST.md).

## Single-case time and storage

The clean design adds six permutations at each of 39 settings, 702 processes. Table values are median solver seconds and the median paired changes for R with the fit held fixed. The last column is the **solver process** working-set difference. The tiled four-thread process pools require separate accounting.

| Case | Threads | Fit | B s | Q s | R s | R vs B | R vs Q | R vs B MiB |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| coatLarge P1 | 1 | Standard | 15.03 | 15.07 | 15.13 | +0.94% | +0.43% | −0.55 |
| coatLarge P1 | 1 | Weighted | 15.64 | 15.67 | 15.71 | +0.47% | +0.08% | −1.50 |
| coatLarge P1 | 1 | Tight | 25.98 | 25.98 | 26.00 | +0.10% | +0.10% | +0.47 |
| coatLarge P1 | 4 | Standard | 11.39 | 11.37 | 11.35 | −0.56% | −0.07% | +0.33 |
| coatLarge P1 | 4 | Weighted | 11.92 | 11.88 | 11.89 | +0.05% | +0.22% | −0.78 |
| coatLarge P1 | 4 | Tight | 18.84 | 18.72 | 18.78 | −0.35% | +0.39% | +7.51 |
| 0.5 GHz coating | 4 | Weighted | 11.59 | 11.63 | 11.69 | +1.00% | +0.71% | −0.19 |
| Nested εᵣ 100 | 4 | Weighted | 6.40 | 6.40 | 6.48 | +0.98% | +1.35% | −1.05 |
| Nested εᵣ 200 | 4 | Weighted | 6.66 | 6.67 | 6.70 | +0.68% | +0.62% | −0.24 |
| Forced tile 1 GHz | 1 | Standard | 28.80 | 28.87 | 30.19 | +4.57% | +4.49% | +27.99 |
| Forced tile 1 GHz | 4 | Standard | 19.20 | 19.20 | 20.61 | +7.23% | +7.20% | +31.12 |
| Tiled asymmetric P3 | 4 | Standard | 12.85 | 12.85 | 14.00 | +8.82% | +8.88% | +30.60 |
| Tiled nested εᵣ 100 | 4 | Standard | 9.34 | 9.38 | 10.30 | +10.11% | +9.85% | +15.52 |
| Tiled 7,752 unknowns | 4 | Standard | 29.56 | 29.52 | 31.12 | +5.28% | +5.41% | +42.42 |
| Tiled mixed coating | 4 | Standard | 4.79 | 4.78 | 5.41 | +13.20% | +13.21% | +10.55 |

On the primary P1 case, changing **both** solver and fitting from standard B to weighted R cost 4.61% at one thread and 4.53% at four. Weighted R took 39.66% and 36.64% less solver time than tight R, calculated using tight in the denominator for each pair. At four threads R weighted versus tight requested 12.04 vs 20.86 million geometry coefficients, reached maximum operator rank 40 vs 118, and used 7.75 vs 14.48 s median assembly time. Factorization was 1.11 vs 1.13 s. Median working sets were 607 vs 775 MiB. Both passed this P1 case.

The added tile checks have a visible cost even for passing controls. The 1 GHz forced-tile run requested 1,866,240 extra logical coefficients and retained 28.66 MiB more validation data. Its forecast rose by 45.82 MiB. The three larger tile tests added 16.32–38.09 MiB of channel payload. They use the actual `cpu_compressed` backend. The H-matrix fit switch has no effect on their coefficients.

### Memory forecasting

All 942 recorded matched forecast comparisons kept or increased memory and scratch estimates. No forecast discount was applied. These are admission estimates, and a live budget check remains necessary. The tight P3 coatLarge example was the strongest warning. The following rows give the four-thread medians on R, at 17,496 unknowns. The working set and commitment cover the solver process. The reported payload sums both channels.

| Fit | Forecast MiB | Retained MiB | Working set MiB | Commitment MiB | Requests | Max operator rank | Solver s | Remaining errors |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Weighted | 2,573.57 | 1,211.82 | 1,762.51 | 2,182.38 | 53,473,260 | 33 | 47.68 | 495 equilibrated, 15 fields |
| Tight | 2,573.57 | 2,733.26 | 4,180.60 | 4,623.79 | 205,256,099 | 385 | 142.84 | 361 equilibrated |

For tight R, VV operator storage alone reached about 3.43 times its component estimate. The same issue was present on B and Q. The forecast is not a cap on process RSS. The retained payload alone exceeded the estimate here. Check the [measured memory](results/timing/observed_memory.csv) and [component records](results/timing/component_memory.csv.gz) before treating tighter fitting as a recovery strategy.

### Timing anomalies and worker accounting

The first four-thread standard B primary process took 16.39 s versus 12.94 s for the median of its other five. About 1.86 s of this difference was in the solver and 1.59 s outside it. Its CPU time also increased. The original run stays included. Omitting this entire triplet as a sensitivity check moves the standard B to weighted R change from +4.53% to +4.62%. The conclusion is unchanged.

Twenty of the 702 single-case processes differed from the corresponding capture in field bytes. All were four-thread F053. Both channels were affected, with a maximum change below 3.93e−14 of the corresponding dense peak. No field acceptance mask changed. Earlier fixed-draw trials reproduced small differences on four threads. [Individual changed values](results/timing/changed_fields.csv.gz) permit exact restoration of each timed field. All others can be copied from the numerical capture.

Among the original clean processes, 54 had a parent CPU counter flat for 1.09–2.62 s. All used four separate tile workers. No other process met the half-second flag threshold. Nine dedicated Python stack probes observed the main thread waiting for tile futures. The two controls without worker processes had no such samples.

All 54 matched **additional** process-tree runs measured 3.53–3.97 average descendant CPU cores during the longest parent-flat interval. No measured whole-tree flat interval exceeded 0.126 s. For the 7,752-unknown R example, the repeat medians were 30.48 CPU s in the parent and 82.67 CPU s in the observed tree, with 1,846 MiB sampled total working set and 2,317 MiB sampled total private memory. The pooled workers explain the apparent parent pause in these runs. This observation cannot diagnose the older airfoil pause. See [worker traces, replay costs and attribution](results/timing/WORKERS.md).

## Recovery and operator consistency

None of the 3,168 completed main-plan calls reported a backend fallback or a sheet-specific correction. In 48 numerical captures the solver corrected 74 batches, all VV. Those batches contained 5,255 columns, including basis directions, of which 2,352 triggered correction. Nine controlled late-failure tests exercised public recovery. Six successful replays returned 56 columns, all passing independent numerical checks. A failed dense allocation caused a fresh tiled replay. A failure after five completed batches replayed both frequencies. The other three tests propagated explicit compression failure, user cancellation or final tile failure. They returned no partial field. Integrity recovery state cleared after use and the failed factor was no longer live by the first replay solve. Separate QR and tile probes exercised very small nonzero entries, full support, allocation refusals, cancellation, corruption and generation changes. The [replay table](results/replay.csv) retains the reasons, transitions and costs.

**One limitation needs a policy decision.** The public failure path and an in-place numerical refit have different behavior. In the real weighted F005 width-27 test the first HH batch retained 13 directions. The next six-direction solve changed the operator generation. The patch formed a tentative cross-generation proposal, measured a passing 7.79e−13 and then rejected it because the version had changed. It discarded the span and directly solved all 27 angles again. No such combined proposal was delivered. The earlier 27 columns stayed on the first operator. This reproduced at both budgets. Including short requests routed to direct solves, six R sweeps returned HH batches belonging to different operator generations. All 2,166 HH vectors agreed with their expected direct control to within 8.05e−15 in relative coefficient norm. The version distinction is measurable despite the passing audit.

Move the generation test ahead of the tentative product if even temporary mixing is prohibited. If the invariant requires a single generation over a complete polarization, replay the earlier angles as well, with the existing admission checks. Use [plan 25](plans/25-small.json), [the batch traces](results/version_batches.csv.gz) and [the interpretation](FINDINGS.md) as concrete review inputs. Q also exhibits the transition.

## Decision and next research priorities

1. **Retain the accuracy benefits of support QR, checked correction and full retry.** Require version safety before further integration. Keep all three numerical limits, strict condition checks, cancellation and recovery protections. Avoid adding a user-facing accuracy setting.
2. **Address the operator approximation.** Prioritize F005 sampling and refit behavior, F013 field sensitivity and F020–023 high-order HH errors. Evaluate independent, memory-accounted operator error checks. Measure on unseen asymmetric and high-contrast cases. A native sample pass can coexist with all-row and field failures.
3. **Keep fitting policy separate.** Weighted is a useful candidate for qualifying problems. Tight is useful as a comparator and passed F019, but still failed P3 cases. Neither is a reliable universal fallback. The standard εᵣ 100 VV counterexample reproduced 17 additions and two removals even though its peak decreased. The 60-angle and 64-angle cases in [plan 24](plans/24-nested.json) isolate that effect.
4. **Price validation, refits and transient storage before changing automatic selection.** Maintain the conservative admission behavior. Do not extrapolate the airfoil advantage over B to a speed or memory benefit over Q, or to a tile-heavy workload.

### Limits of the evidence

The LU comparison tests the discretized equations with the same kernels. It cannot establish continuum accuracy. On the primary P1 geometry the difference between dense results at subdivision inputs 480 and 960 was 5.10e−7 VV and 1.83e−7 HH, much larger than the same-mesh weighted errors. The finer mesh is still finite. See the [mesh study](results/mesh_study.csv).

Performance applies to one native Windows host, the pinned libraries, these ordered frequency steps and these thread budgets. The clean field checks do not recover hidden coefficient vectors. Every reported backward check comes from a separate capture with an independent LU or a named diagnostic. The failure-selected catalogue and deliberately chosen validation draws test specific mechanisms. They cannot estimate failure rates in general use. Operating system scheduling, temperature and effective clocks were not controlled. No machine-wide settings were changed. Results should be independently reviewed on the pinned revisions before any integration decision.
