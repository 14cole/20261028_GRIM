# GHOST 2D · Real workload check of frequency worker shutdown

21 December 2026 · Cloud Linux · [Original Windows incident](https://github.com/14cole/20261028_GRIM/blob/27dbfe6e06a1526de91f354421de9ff6e5cd96b9/orchestration/evidence/records/windows/G2D-0006-v001-report.md) · [Independent attribution](https://github.com/14cole/20261028_GRIM/blob/2200c4ecf78a45babaeb3e37dad9b54094cc7c42/orchestration/evidence/records/claude/G2D-0046-v001-review.md) · [Candidate and prior regression kit](https://github.com/14cole/20261028_GRIM/blob/628b18ba32b607d3b5a12a696e147abfee880c05/README.md) · [Procedure and proposed native pilot](REPRODUCE.md)

**Disposition** · Submit the [isolated repair](https://github.com/14cole/20261028_GRIM/commit/3769283ac2234fd4497ab18578458f3d67334556) for independent review. Hold [PR 79](https://github.com/14cole/20261028_GRIM/pull/79) and the original Windows campaign. No Windows execution here. No solver defaults, recovery semantics, forecasts or thresholds changed.

## Findings

All 40 five-frequency requests returned identical ordered data including four returns after intervention. The unmodified arms needed a progress reader four times in 20 trials. The repaired arms needed none in 20. All five units were already delivered before the delay in each affected run. This reproduces the mechanism observed in [Claude’s independent experiments](https://github.com/14cole/20261028_GRIM/blob/e933fa2030310a8ba6332d1b0851c7e1cb1c74ea/audits/claude-2026-12-20/ghost-2d-g2d-0046-review/REVIEW.md) with automatic allocation included. The available Windows stacks are consistent with this mechanism. We have no direct observation of the original pipe occupancy.

| Version | Needed intervention | Median inner | Median wall | Median close | Slowest close | Median peak parent / largest child, MiB |
|---|---:|---:|---:|---:|---:|---:|
| main | 2/10 | 10.19 | 11.25 | 0.084 | 8.137 | 88.7 / 209.4 |
| #79 | 2/10 | 10.04 | 11.03 | 0.083 | 8.096 | 89.1 / 208.8 |
| Repair on main | 0/10 | 9.29 | 10.25 | 0.078 | 0.084 | 88.9 / 209.9 |
| Repair on #79 | 0/10 | 9.55 | 10.48 | 0.077 | 0.142 | 88.9 / 209.3 |

Rescue IDs 2, 28, 30 and 39 drained 154, 154, 154 and 103 messages respectively. IDs 2 and 30 used automatic workers without a listener. ID 28 used automatic workers with slow progress. ID 39 used two explicit workers without a listener.

Times in seconds. Each row covers 10 fresh processes. Inner time includes pool close. Wall time includes Python startup and process exit. The eight-second observation threshold is specific to this harness. The controls include the wait and any rescue latency. Medians combine three listener conditions. Differences in wall time are descriptive. Run order, low counts, an artificial observation boundary and intermittent hangs preclude a speed or reliability estimate. Individual maxima and per-process memory measurements are in [trials 1–24](runs.jsonl) and [additional controls 25–40](controls.jsonl). Never sum process maxima as a simultaneous peak.

## Workload and method

- Linux x86-64, four CPU quota, CPython 3.13.5, NumPy 2.4.6, SciPy 1.17.1. Fresh processes run one at a time. BLAS environment limited to one before solver allocation. Automatic threads, 3.2 GiB budget, strict quality, P1, rotated80 sizing 94, adaptive request, 0.70, 1.00, 1.25, 1.45 and 1.65 GHz. Global meshes selected, 1,554 unknowns then 1,550 for each remaining frequency. Each frequency returns 361 angles times VV and HH.
- [Main](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4), [PR 79 head](https://github.com/14cole/20261028_GRIM/commit/8c343ea738e8a641ecd64e946611808c2e3b58e6), [repair](https://github.com/14cole/20261028_GRIM/commit/3769283ac2234fd4497ab18578458f3d67334556) and local overlay of the [verified patch](https://github.com/14cole/20261028_GRIM/blob/628b18ba32b607d3b5a12a696e147abfee880c05/frequency-progress.patch) on #79. All four got two active workers with two CPUs each on Linux, peak reservation 2.243 GiB. Original Windows grants were four CPUs each.
- Each pin had five automatic and five explicit two-worker runs. For each allocation there were two without a listener, two with a normal listener and one with a 25 ms delay per progress callback. Normal and absent listeners have no injected delay. No synthetic messages. The initial series ran four original controls and 20 repaired cases. The second block adds 16 original controls to match coverage. A preliminary smoke check and separate audit and launcher checks are outside the table.
- [Instrument](incident.py) sets the old advisory pipe to 8,192 bytes, leaves the reliable result path alone, verifies 256 queue entries as the count limit and starts a rescue reader only if the original close still waits after eight seconds. This models a small transport buffer. The actual Linux default and Windows driver behaviour can differ. Neither new path has a pipe. A separate process watchdog allows 105 seconds. All runs checked final callback credit where applicable, ordered complete return, quality, no lost or deferred units and no remaining worker or helper threads. [First block](series.py) · [Additional controls](controls.py).
- [Earlier work](https://github.com/14cole/20261028_GRIM/blob/628b18ba32b607d3b5a12a696e147abfee880c05/README.md) covers cancellation, loss, callback failure, persistence, monostatic, bistatic, BoR and multiple materials. Those observations are separate. The present study isolates the incident.

## Numerical audit

The SHA-256 of every vector of 3,610 little-endian complex doubles was `8aca97352af264261fc95424ddff4399315028d62e214e58afbbb0edc7aa71fb`. All 144,400 returned values across the 40 trials matched that one Linux reference vector byte for byte. The original Windows comparison uses its own digest.

[Independent dense comparison](audit.json) · [Adapter](dense.py). We captured one additional automatic #79 plus fix run using the pinned original harness and checked the 3,610 columns against main with direct dense LU, RHS compression off and one thread. Matching meshes, geometry, operator library and RHS checks. Worst physical backward error 1.865 × 10⁻¹⁵ or lower, equilibrated 1.193 × 10⁻¹⁶ or lower. Maximum field difference relative to each frequency and polarization peak was 3.75 × 10⁻¹⁴ VV and 2.26 × 10⁻¹⁴ HH or lower. Magnitude and phase differences were below 2.29 × 10⁻¹² dB and 2.48 × 10⁻¹¹ degrees. No sample fell below −60 dB. These results establish same-mesh agreement for a CPU dense control. They do not establish convergence, deep-null accuracy or general compression accuracy.

## Operational boundary

The repair removes the progress queue when no listener exists. With a listener it uses bounded advisory counters. Results and completion stay on the reliable path. Adding a second reader, timeout termination or shutdown drain to this design would reintroduce complexity without a progress pipe to service. Review the actual code for stale slots, callbacks, worker failure and trustworthy completion before native testing.

[Guarded launcher](pilot.py) · [Synthetic guard tests](test_guards.py) · [Linux rehearsal](rehearsal.json) · [Final Linux rehearsal](recheck.json). The original harness returned the same digest twice, with sampled process-tree RSS near 0.5 GiB. The launcher is manual, pins code and patch bytes, and accepts no task-provided executable. Windows use is held for independent review and separate release. A single native return would be a smoke test, insufficient to clear a rare stall or to replace B3. Keep the original 3,600 s failure, unmatched A3 and all deferred settings intact.

[Offline verification](verify.py) · [File inventory](SHA256SUMS)
