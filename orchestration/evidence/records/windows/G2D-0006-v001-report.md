# G2D-0006 · Native Windows review of PR 79

**Disposition · Blocked on process-pool shutdown. Hold integration.** The proposed scheduler makes the selected uneven dense sweeps substantially faster on this desktop. The unchanged parallel path can still prevent a request from returning. The memory cost also varies strongly by shape. Preserve all numerical checks and resource forecasts.

21 December 2026 UTC · Windows owner · [Assignment v1](../../../assignments/G2D-0006-v001.json) · [Main 9031e3af](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4) · [PR 79 at 8c343ea7](https://github.com/14cole/20261028_GRIM/commit/8c343ea738e8a641ecd64e946611808c2e3b58e6)

[Methods and exact pins](G2D-0006-v001-methods.md) · [Data index](G2D-0006-v001-index.md) · [Live stall report](G2D-0006-v001-stall.md) · [Incident data](G2D-0006-v001-incident.json)

## What matters for a decision

1. **Four requested threads.** All 24 paired sweeps on four short and four original lists switched from a process pool to sequential use of the parent CPU team. All 24 were faster on B. The median of the four shape medians improved by 45.10% for short lists and 46.75% for original lists. Omitting any one shape retained the direction. The original airfoil used a planned pool of three but reached only two simultaneous workers, each assigned one CPU. Giving the parent four CPUs reduced median wall time from 99.071 to 50.838 s.
2. **Automatic desktop allocation.** The 16 logical slots, 8 BLAS cores and existing caps yielded two completed comparisons. The short airfoil improved by 27.93% and the short rotated pair by 47.17%. Private commit increased 45.27% and 41.74% respectively. Both gains are conditional on successfully returning the complete sweep. The automatic adaptive control stalled during worker shutdown. Its partial data remain separate.
3. **Scheduling explains the speed difference.** The single-worker control on main reproduced the complete fields of automatic B on both primary four-thread lists. Median main times with one, two and four requested workers were 23.512, 40.885 and 40.601 s on the airfoil and 8.264, 10.576 and 15.196 s on the rotated pair. Automatic B took 24.065 and 8.563 s. No new accuracy setting is indicated.
4. **Numerical comparisons passed for all delivered outputs.** The 21 complete configurations provide 63 matched pairs plus two separate audit arms each. All 127,072 audit columns passed both backward-error limits. All 508,288 complex fields passed the per-channel peak limit. A separate 7,220 audited columns and 25,270 fields passed in the interrupted control. The missing final arm produced no scoreable field. It counts as a failed delivery.

## Blocking result

Automatic desktop threads and workers, adaptive rotated control, 3.20 GiB. Both audits and five clean timed returns used two workers with a four-CPU grant each. All seven delivered field hashes match. The two complete pairs took 6.4065/6.3771 and 6.2943/6.2371 s on A/B. Third A returned in 6.4325 s. The last candidate solve stalled on exit. The [partial records](G2D-0006-v001-partial-cost.csv) include the unmatched A. No third timing ratio or replacement result is reported.

**The 3,600 s watchdog expired.** The pending solve log was created at 08:47:12.855 UTC. The invocation ended at 09:47:12.988 after automatic containment cleanup. The failed process tree consumed 3,600.117 s through timeout handling and 19.75 s of sampled CPU. Its 34,553 complete polls measured 497.99 MiB maximum summed working set and 1,103.38 MiB maximum private commitment. Minimum available RAM and commit headroom were 17,853 and 15,982 MiB. The time guard fired with substantial resource headroom. One timeout alone cost more wall time than the combined 2,765.19 s of cold process time for all 126 clean timed returns in the 21 complete studies. There is no valid estimate of expected time to an accepted result from a single failure.

Five observations of thread locations across 3,071 s showed the same stacks. Five Windows wait and process-counter observations over 3,123 s showed zero additional CPU or I/O on the parent solver and remaining child, unchanged context-switch counts on the four identified threads and 15 additional page faults per process. The scratch folder returned to empty. All identified benchmark processes exited. The pending directory retains its empty solve log. There is no numerical record for that arm. The standard harness handled termination. There was no manual kill, timeout extension, recovery or replacement run.

The solver waited for the executor manager to join a spawned worker. The worker was in the queue finalizer waiting for its feeder. That feeder was inside the infinite wait for a pending Windows pipe write. The same instruction locations appeared repeatedly. Static checking of all 26 active frame offsets with CPython 3.13.18 distinguishes two calls at [line 602](https://github.com/14cole/20261028_GRIM/blob/8c343ea738e8a641ecd64e946611808c2e3b58e6/tools/GHOST/ghost_backend/execution/frequency_sweep.py#L600-L604). Offset 5018 follows the normal completion assignment of false to the failure flag. Exceptional cleanup uses offset 6584. The observed call was 5018. This establishes the normal cleanup path. It does not establish that every frequency completed numerically or that a valid sweep could have been returned.

The strongest explanation is a late progress-queue write after the last nonblocking drain. The parent cannot make progress while waiting for a worker that must finish the write to exit. The result channel is a SimpleQueue and the executor task queue is fed from the parent. GHOST installs a separate worker-fed progress Queue even without an external progress callback. The exact handle and pipe occupancy were not measured. Windows reported a process wait but no kernel wait-chain cycle. The user-space finalizers and feeder explain how such a wait can persist.

**Attribution.** Only B stalled in these observations. Main and B have byte-identical progress delivery, pool loop and shutdown sections. The new preference had kept the existing pool on both pins. There is insufficient evidence to assign a failure rate or to blame the PR for introducing this path. Treat it as a shared reliability risk. The historical high-frequency 8 GHz operator error is a separate issue.

## Performance by shape and schedule

Signed changes are the median of three adjacent B/A percentage changes within each configuration, then the median over the four families in each row. Negative changes lower cost. The four shapes are each repeated under two schedules. They are not eight independent geometries.

| Four-thread automatic lists | Solver | Cold process | Sampled CPU | Working set | Private commit | Solver without airfoil |
|---|---:|---:|---:|---:|---:|---:|
| Short | −45.10% | −41.69% | −0.83% | +8.29% | +15.21% | −47.33% |
| Original | −46.75% | −45.17% | +4.50% | +8.02% | +14.79% | −44.81% |

The sums of the case medians were 102.869 → 55.676 s on the short lists and 192.544 → 101.145 s on the originals. Omitting one shape at a time put the median solver change between −47.33% and −42.88% on short lists and between −48.68% and −44.81% on originals. Working-set direction changed when omitting the airfoil. No second member per family or separate held-out set was tested. The [sensitivity rows](G2D-0006-v001-sensitivity.csv) show the full range.

### All completed configurations

A and B are median solver seconds for the named setting. Active shows the maximum simultaneous workers, with 1 meaning sequential parent execution. The five delta columns are paired medians. Wins counts lower solver wall time on B. The case keys use t4 for four requested threads and ta for host automatic. The w suffix gives explicit worker count or a for automatic. The four-worker requests never attained four simultaneous workers at the catalog caps.

| Configuration | Active A→B | A s | B s | Solver | Cold | CPU | Working set | Private | Wins |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| blob-t4-wa | 3→1 | 44.224 | 21.463 | −51.51% | −49.96% | −10.95% | +24.42% | +29.41% | 3/3 |
| blob-tail-t4-wa | 3→1 | 29.995 | 14.017 | −53.27% | −50.86% | −7.27% | +24.83% | +27.19% | 3/3 |
| control-t4-w1 | 1→1 | 6.534 | 6.485 | −0.05% | +1.01% | +1.49% | −1.19% | −0.39% | 2/3 |
| control-t4-w2 | 2→2 | 7.625 | 7.512 | −0.73% | −1.31% | −0.66% | −1.27% | −0.79% | 3/3 |
| control-t4-w4 | 2→2 | 7.702 | 7.622 | −1.03% | +0.02% | −1.91% | +0.70% | +0.54% | 2/3 |
| control-t4-wa | 2→2 | 7.591 | 7.643 | −0.35% | +2.24% | +1.17% | −0.23% | −0.04% | 2/3 |
| foil-t4-wa | 2→1 | 99.071 | 50.838 | −48.68% | −48.06% | +3.39% | +30.72% | +39.49% | 3/3 |
| foil-tail-t4-w1 | 1→1 | 23.512 | 23.429 | −0.50% | −0.40% | −0.37% | +0.42% | +0.89% | 2/3 |
| foil-tail-t4-w2 | 2→2 | 40.885 | 41.103 | +0.03% | +0.02% | +0.23% | +0.33% | +0.15% | 1/3 |
| foil-tail-t4-w4 | 2→2 | 40.601 | 41.282 | +0.44% | +0.45% | +0.80% | −0.04% | −0.46% | 1/3 |
| foil-tail-t4-wa | 2→1 | 40.764 | 24.065 | −41.10% | −39.67% | −16.72% | +29.25% | +32.45% | 3/3 |
| foil-tail-ta-wa | 2→1 | 25.022 | 18.033 | −27.93% | −26.23% | −8.83% | +28.42% | +45.27% | 3/3 |
| pair-t4-wa | 3→1 | 23.112 | 14.387 | −37.53% | −35.13% | +5.62% | −17.04% | −6.64% | 3/3 |
| pair-tail-t4-w1 | 1→1 | 8.264 | 8.165 | −0.54% | +0.20% | −2.39% | −0.28% | −0.29% | 2/3 |
| pair-tail-t4-w2 | 2→2 | 10.576 | 10.596 | +0.21% | −0.02% | +0.18% | +0.14% | +0.15% | 0/3 |
| pair-tail-t4-w4 | 3→3 | 15.196 | 15.085 | −0.37% | −0.03% | −0.73% | −0.18% | −0.02% | 2/3 |
| pair-tail-t4-wa | 3→1 | 14.964 | 8.563 | −42.88% | −38.95% | +5.62% | −9.15% | +3.23% | 3/3 |
| pair-tail-ta-wa | 3→1 | 13.449 | 7.130 | −47.17% | −42.32% | −13.59% | −8.10% | +41.74% | 3/3 |
| pair32-t4-wa | 1→1 | 5.593 | 5.619 | +0.45% | +0.25% | −0.48% | +0.25% | +3.73% | 1/3 |
| trap-t4-wa | 3→1 | 26.138 | 14.457 | −44.81% | −42.28% | +8.20% | −8.39% | +0.17% | 3/3 |
| trap-tail-t4-wa | 3→1 | 17.147 | 9.032 | −47.33% | −43.71% | +13.36% | −8.25% | +2.82% | 3/3 |

Full pair ranges, elapsed time and memory measurements are in [matched pairs](G2D-0006-v001-matched.csv), [arm summaries](G2D-0006-v001-arms.csv) and [per-run records](G2D-0006-v001-costa.csv) with [continuation](G2D-0006-v001-costb.csv). Pool and parent timing methods are identical. The automatic desktop timings are separate from the four-thread panel. Three pairs are a small screen. Near-zero and order-sensitive comparisons cannot establish a speed difference.

### Cost, memory and regressions

- Stage profiles support a larger effective team on expensive dense frequencies. On the original airfoil, the median accumulated operator stage fell from 54.36 to 11.20 s and factorization from 43.87 to 17.79 s. On the original asymmetric PEC they fell from 33.14 to 6.32 s and 8.59 to 3.43 s. Work across concurrent frequencies can overlap. Stage totals do not sum to sweep latency.
- The original airfoil's peak timed private commit rose from 2,223 to 3,121 MiB. On the automatic-thread short airfoil it rose from 2,392 to 3,463 MiB, or 78.64% of the 4.30 GiB budget. The original rotated pair reduced private commit by 6.64%. In the automatic-thread short rotated case, working set fell 8.10% even as private commit rose 41.74%. One metric cannot stand in for the other.
- The short magnetic case reduced elapsed time 47.33% but increased sampled CPU by 13.36%. The automatic four-thread adaptive control showed a paired solver change of −0.35% and a cold-process change of +2.24%. On unchanged main, one worker there took 6.534 s and 533 MiB maximum private versus automatic at 7.591 s and 917 MiB. This separate manual comparison suggests another opportunity. A directly interleaved comparison is still needed.
- The 126 timed returns in completed configurations have 25,989 successful tree polls and six incomplete polls. Three more polls were incomplete across the separate audit and reference runs. Minimum timed RAM and system commit headroom were 15,631 and 13,682 MiB. Maximum timed tree working set was 2,663 MiB. The largest pool reservation was 4.498 GiB against 4.50 GiB on the original airfoil. Across timed pool runs, the median ratio of measured private peak to peak reservation was 39.9% and the largest 61.1%. Different accounting and transient peaks preclude reducing forecasts from these observations.
- No retry, worker loss, scratch deferral or memory deferral was recorded on completed timed sweeps. Reported pool scratch reservations were zero. Parent paths lack the corresponding counter. Actual scratch high-water usage is unavailable. The harness's private temporary folder returned to empty between invocations. Host busy time outside sampled workers and the observer was estimated at a median 3.15% of machine capacity across the 24 invocations completing full studies. This includes Git export, OS work, sampling error and other applications.

## Accuracy and thread sensitivity

All comparisons used automatic selection, the CPU dense backend, the original condition gate and double precision. Independent main references were admitted separately at one thread with direct RHS. Both channels used all 361 integer azimuths. Audits compare every solution column against every dense row. Clean timing checks every complex field and repeats the respective audited field bytes in all 126 completed timing arms. No per-column matrix check is inferred from a timed hash alone. Across the 21 complete configurations, all 11 unchanged-plan controls produced identical A/B field bytes. All 10 plan switches changed some field bytes. Their measured differences still passed the same limits. Including the separate partial audits, the retained maxima cover 372 first batches of 256 columns and 372 final batches of 105.

| Metric on complete configurations | Worst observed | Limit | Location |
|---|---:|---:|---|
| Physical backward error | 1.44660e−14 | 1e−12 | 32 GHz HH, first 256, two-CPU grants |
| Equilibrated backward error | 1.74469e−13 | 1e−12 | Short airfoil, automatic B, 2.45 GHz HH, final 105 |
| Channel-peak complex difference | 4.35554e−11 | 1e−10 | 32 GHz VV at 185°, four-thread parent |
| Magnitude | 2.08824e−8 dB | 1e−5 dB supplemental | Rotated pair 32 GHz HH, 175° |
| Wrapped phase | 1.43459e−7° | 1e−5° supplemental | Rotated pair 32 GHz HH, 175° |
| Raw condition estimate | 814,452 | 1,000,000 screen | Rotated pair 32 GHz |

There were 72 repeated field values below −60 dB relative to their reference channel peak, all from the magnetic shape, none below −80 dB. The weakest relative amplitude was 1.66937e−4. No deep-null phase claim is possible. This was an algebraic comparison on the same discretization. It did not establish independent physical or mesh-convergence accuracy.

The [32 GHz evidence](G2D-0006-v001-32ghz.csv) includes 56 returned 722-value slices with one common reference hash. The 4,192-unknown rotated pair gives four distinct output hashes by CPU allocation.

| Allocation | Returned slices | VV maximum | HH maximum |
|---|---:|---:|---:|
| One CPU per pool unit | 16 | 0 | 0 |
| Two CPUs per pool unit | 12 | 3.553e−11 | 1.911e−11 |
| Four-thread parent | 24 | 4.356e−11 | 2.267e−11 |
| Automatic parent, BLAS budget eight | 4 | 2.695e−11 | 2.081e−11 |

Both pins' isolated four-thread runs and explicit single-worker controls reproduce B's four-thread short-list slice byte for byte. More threads do not imply monotonic movement toward or away from the one-thread reference. The isolated four-thread path used automatic RHS, numerically comparing both pins at matched threads. The fixed harness did not force direct RHS at four threads.

## Scope and next decision

The plan listed 48 configurations. Twenty-one completed, one is partial and 26 were held without launch. The missing rows include one- and two-thread sweep requests, the rest of desktop automatic scheduling and separate cap probes. One-thread references and reduced per-worker grants do not fill those gaps. A four-worker request was measured, but a four-active-worker case remains open. The fixed catalog lacks the full mixed/compressed production sweep and a native 36 GHz refusal. Preserve the [prior refusal](https://github.com/14cole/20261028_GRIM/blob/7f11ba18cd40e2d63115e7c49eb3a1981fb83e21/orchestration/completed/FREQUENCY-REVIEW.md). The earlier 1–10 GHz historical comparison does not measure this scheduler.

1. Independently review the shared progress-queue lifecycle before deciding on integration. Ensure a worker can exit when no external progress consumer is present and when final messages arrive late. Preserve reliable result transfer, cancellations, exceptions and bounded shutdown. Require a deterministic delayed-consumer test and a native Windows regression with a watchdog. No solver change is included here.
2. Retain the current gates, live admission, forecasts and caller overrides. Treat the scheduler as promising for fully eligible dense requests where memory limits concurrency. Avoid inferring a general default win or an accuracy advantage. No new user-facing accuracy control is justified.
3. Reconcile the interrupted comparison under an approved follow-up before filling coverage gaps. Preserve the original failed arm and seven checkpoints. Compare near-boundary caps and explicit widths under matched CPU limits. Require broader geometry, independent physics and mixed-backend coverage before a program-wide claim.

[Data checksums and coverage](G2D-0006-v001-index.md) · [Earlier Windows record](G2D-0006-v001-four.md) · [First live checkpoint](G2D-0006-v001-first.md)
