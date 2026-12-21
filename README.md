# GHOST 2D · Frequency worker shutdown

**Disposition** · [Isolated candidate](https://github.com/14cole/20261028_GRIM/commit/3769283ac2234fd4497ab18578458f3d67334556) for independent review. Keep [PR 79](https://github.com/14cole/20261028_GRIM/pull/79) and the [Windows study](https://github.com/14cole/20261028_GRIM/blob/27dbfe6e06a1526de91f354421de9ff6e5cd96b9/orchestration/evidence/records/windows/G2D-0006-v001-report.md) on hold. No activation switch or change to solver selection.

[Implementation](https://github.com/14cole/20261028_GRIM/blob/3769283ac2234fd4497ab18578458f3d67334556/tools/GHOST/ghost_backend/execution/frequency_sweep.py) · [Regression tests](https://github.com/14cole/20261028_GRIM/blob/3769283ac2234fd4497ab18578458f3d67334556/tools/GHOST/tests/test_frequency_progress.py) · [Prior diagnosis](https://github.com/14cole/20261028_GRIM/blob/b26bb6051ef39c0d75502c59184f1c747d68d5bb/orchestration/evidence/records/cloud/G2D-0046-v001-shutdown.md) · [Reproduce](REPRODUCE.md) · [Tables](results/summary.json) · [Lifecycle data](results/stress.jsonl)

## Finding and change

The same progress path existed on both baselines. A multiprocessing queue accepts the progress record into a local buffer. The parent can drain everything visible, receive the result through a different channel and start joining the executor while the feeder still has records to write. A worker can then wait forever for pipe capacity. A limit of 256 records is independent of the pipe byte limit. The Windows stacks are consistent with this explanation. The precise blocked Windows handle remains unverified.

The candidate skips worker progress when there is no listener. With a callback it publishes the latest fraction to an unsigned short in shared memory, two payload bytes per active slot on this host, plus allocation overhead. The parent assigns one slot per future, clears it on reuse and recycles it after that future is done. Workers never wait for a reader. The parent continues to call the listener and supplies the existing aggregate message. The previous code never displayed individual worker messages.

A counter can be read during an update. This is an advisory display with integer resolution and a 999/1000 cap on in-flight credit. Only returned results and verified saved work receive full credit. There is no guarantee of a monotone trace across retries. A user callback which never returns can still block its caller. The implementation retains the original reliable future, checkpoint, cancellation, error and admission paths. It does not change the separate executor argument feeder. It does not impose a solver timeout or abandon processes.

## Shutdown and recovery

Linux x86-64, CPython 3.13.5, NumPy 2.4.6, SciPy 1.17.1, four CPU quota, 16 GiB cgroup, BLAS environment limited to one before solver allocation. No Windows or macOS execution. All 194 [candidate tests](results/unit-main-fix.txt) and 200 [combined tests](results/unit-79-fix.txt) passed. Each includes six new tests.

The 37 lifecycle runs used real spawned solves, P1, asymmetric notched PEC at 0.35 and 0.53 GHz, 361 azimuths, both polarizations and a 36 s outer watchdog per process. The following four conditions ran on main, main plus fix, PR 79 and PR 79 plus fix. Every successful pressure run delivered all 1,444 fields in the requested order, identical to the reference.

| Progress test | Listener | Old arms needing rescue | Fixed arms needing rescue |
|---|---|---:|---:|
| Native messages, 4 KiB pipe | Yes | 2/2 | 0/2 |
| Native messages, 8 KiB pipe | None | 2/2 | 0/2 |
| Burst, 64 KiB pipe | Slow | 2/2 | 0/2 |
| Burst, 64 KiB pipe | None | 2/2 | 0/2 |

All eight original cases had zero visible bytes at close despite 256 pending records. Each rescue consumed 256 messages. The original median close was 1.195 s including an **injected one-second rescue delay**. The candidate required no reader and closed in 0.175 s median, 0.448 s maximum under concurrent tests. Those timings demonstrate a dependency, not a normal speedup or a failure rate.

Both fixed variants preserved progress and completion callback exceptions, worker exceptions, interruption and cancellation. A cancellation or completion callback error after the first save retained the verified 722 samples for that frequency with the appropriate interrupted or failed state. Disk recovery and checkpoint reuse matched the clean reference. Abrupt loss and injected memory pressure produced the same outputs as matching retries on main. They differed from the clean worker result by at most 2.02e−15 relative to channel peak. The harness checked for leftover workers and threads. All lifecycle cases passed. One deliberately sleeping worker exercised the existing two-second failed-exit grace period.

## Request comparisons

The group statistics use the median of paired percentage changes. Negative values mean a reduction. Each pair uses fresh processes and alternates order. Wall includes interpreter startup. The inner timer covers the solver call including shutdown. Max child RSS measures the largest single child, excluding the parent. It is not simultaneous tree memory. Aggregate drift, imports and measurement noise preclude a throughput or memory claim. Comparison of electromagnetic fields is against the matching unmodified solver on the same inputs. This is a transport regression check. No new dense, analytical, mesh-convergence, or independent all-row residual certification is claimed.

| Benchmark | Complete pairs | Equal fields | Wall Δ | Solver Δ | Parent RSS Δ | Max child RSS Δ |
|---|---:|---:|---:|---:|---:|---:|
| Pool, main | 25/31 | 68,590 | -0.58% | +1.78% | -0.03% | +0.04% |
| Pool, PR 79 | 12/14 | 34,656 | -1.76% | -3.22% | +0.01% | +0.03% |
| Full requests, main | 14/14 | 27,184 | -4.21% | -3.18% | -0.00% | +0.00% |
| Full requests, PR 79 | 14/14 | 27,184 | +0.79% | +0.31% | -0.03% | +0.04% |

Across 65 completed pairs, all 157,614 complex values matched bit for bit (157,566 2D and 48 BoR, including repeated observations). The median wall change was -1.31% and the median change inside the request timer was -1.10%. The candidate won 37 of 65 by wall time. The individual wall changes ranged from -23.4% to +74.2%. Median ordinary close time was 75.4 ms before and 75.2 ms after. These are small test workloads on a shared Linux host. Several early pool trials overlapped harness checks. Some individual timing pairs are noisy. The gain is removal of a shutdown hazard. No general speed or RAM saving is established.

The pool-only harness made 45 paired attempts including PEC, surface impedance, sheets, magnetic and nested dielectric, multiple bodies, coated conductor and a sheet bridge. It covered two to four workers, two to eight frequencies, both polarizations, monostatic, compressed, adaptive and recovery paths. The [eight incomplete pairs](results/deferrals.json) were symmetric memory deferrals. They remain in the denominator. The low-level harness deliberately stops before parent fallback. Both sides reported the same dense residual workspace refusal, with no workers lost. We kept the budget intact.

The complete requests used precompiled imports. They include the impedance shield, a bistatic PEC notch and the dielectric gap through run_fresh. The shield and bistatic requests exercised the parent route. The full gap request admitted its workers in the outer execution scope. Both arms agreed on the deferrals. Automatic adaptive mesh runs used default thread controls, the four-frequency nested and coated shapes, and four active workers, including recovery and no-listener cases. These are independent controls, not the Windows B3. The BoR control used the shared pool at 16 modes.


## Repeated pools

Eight successive requests per interpreter alternated listener on and off. All 16 requests returned identical fields. No active child or extra Python thread remained. Descriptor counts after each close were [5, 5, 5, 5, 5, 5, 5, 5] on main and [7, 7, 7, 7, 7, 7, 7, 7] with the candidate. See [sequence.jsonl](results/sequence.jsonl).

In an independent CPython control, creating and dropping a four-element RawArray after the spawn event raised the descriptor count from four to six. Both added descriptors referred to the same multiprocessing heap arena. Counts were unchanged at eight and 100 allocations. This is consistent with a fixed per-process cost on this host. Windows handle behavior still needs measurement.

## Limits and follow-up

- The correction addresses worker progress delivery. It does not establish the root cause of the specific Windows event. Keep the preserved trial, timeouts, unmatched pairs and held configurations intact. Native validation requires a separate reviewed plan with a bounded process tree.
- Four modes were insufficient for a separate BoR cylinder smoke probe. On both main and the candidate it surfaced as a broken pool. On the candidate the parent failed to unpickle ModalConvergenceError because mode_cap was missing. This is a pre-existing exception transport issue outside the 2D progress change. It was excluded from performance totals. The successful 16-mode control tests normal return only.
- An initial nested-directory apply left one local PR comparison on the old queue. The test suite and transport trace exposed it. We discarded that comparison, applied the patch inside its own Git root, compared the common source sections, added a pin check and repeated the entire PR comparison. No result here relies on that erroneous combination.
- Keep the candidate separate from scheduling policy. Seek independent review of slot ownership and reuse, races during worker death, cancellation and receipt semantics after the active diagnosis review finishes. Review Windows memory mapping, error propagation and named-handle cleanup. No merge, automatic promotion or restart is implied by the Linux results.
