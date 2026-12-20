# Native Windows validation · G2D-0017

**Queued for the desktop owner. No job has been launched by this record.** Check current assignment, dependencies and revision token on the [board](https://github.com/14cole/20261028_GRIM/tree/ghost-2d/orchestration). Finish enrollment, coverage inventory and the scheduler assignment first. Reuse existing evidence where the complete case matches. Preserve running work. This task does not use the scheduler-specific adapter.

## Question

Does the P1 adjacent-panel change improve time to completion on Windows at matched numerical accuracy and resource headroom? Distinguish time in the integration kernel from the cost of the whole assembly and the whole solve. A small decrease in integration cost may not translate to an observable end-to-end gain.

## Review before running

- Baseline [9031e3af](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4) and candidate consisting solely of [touching.patch](https://github.com/14cole/20261028_GRIM/blob/b2aa194a1091dd73606156b814e49a0d79326680/touching.patch) applied to a second disposable copy. Candidate evidence commit b2aa194a1091dd73606156b814e49a0d79326680 is an independent tree. Never check it out on top of product work. The patch SHA-256 is `f019cf83c833e87898cd765b477c3271c9c76013ed88261e57b4fcd0e4727eee`. Use Git blob bytes without newline conversion. Verify the only changed product file is `tools/GHOST/ghost_backend/twod/operators.py`. The runner also checks both LF-normalized hashes.
- [Pinned scenes and model](https://github.com/14cole/20261028_GRIM/tree/fe7e8ce8558a247f0a89e960c19ed14eec9f1263/src) supply synthetic geometries and sampling. [Batch comparison](https://github.com/14cole/20261028_GRIM/blob/b2aa194a1091dd73606156b814e49a0d79326680/src/mono_test.py) captures all coefficients, directions and excitations for direct comparison. The stored artifacts contain digests and fields only.
- [One-process driver](src/large.py) is a reference implementation. Independently inspect all inputs and implementation. Windows compatibility code has only been inspected on Linux. The Win32 branch reads peak process working set through GetProcessMemoryInfo. Independently monitor process-tree commit, paging and free headroom with existing desktop tools. Record the DLL path origin without personal paths, manifest verification, library actually used, processor, BLAS and software versions.
- There are no commands in the queue to execute. Use a separate local runner and existing approved dependencies. Stop and report drift or missing dependencies instead of installing anything or reducing resource protection.

## Matched cells

| Fixture | Chords per loop | GHz | Unknowns |
|---|---:|---:|---:|
| metal | 4096 | 2.15 | 4096 |
| pair | 1024 | 1.45 | 4096 |
| magnet | 2560 | 1.56 | 5120 |

P1, two polarizations, 0 to 360 degrees inclusive, 256 + 105 columns, global mesh, double precision, mirror LU disabled, one and four workers. Compare compressed standard with automatic angular compression to same-thread dense LU with direct RHS. Add an unrelated higher-order control if feasible. Check near-coincident corners as in [the original review plan](https://github.com/14cole/20261028_GRIM/blob/b2aa194a1091dd73606156b814e49a0d79326680/REVIEW.md). Stress one additional larger asymmetric shape only if safe. Keep existing RAM and commit protections.

For the optional local driver the positional inputs are case, arm (base or fast), method (standard or dense), worker count, then audit or a positive repetition number. In a new private directory per worker count, create mono and time subdirectories. Supply G as the absolute tools/GHOST path for the current arm, R as private temporary storage for that cell, and the module search path in the order G, scenes/model src, batch-comparison src. Use a fresh interpreter for each process. First audit standard base, standard fast, dense base and dense fast in this order. Do not count capture passes as timings. Keep the numerical arrays local. For timings run four fresh matched pairs, alternating AB, BA, AB, BA. Avoid overlap with other desktop benchmarks. Interrupt safely between processes.

## Submission

Verify fields and solution/excitation digests, all-row physical and equilibrated errors, channel-peak error, dB and phase, conditioning and any fallbacks. Report divergences including small last-bit changes. Record peak process-tree working set and private commit separately, elapsed and CPU seconds, stage time, ranks, requests and retained bytes. Give all matched durations, median, spread and wins by cell. Preserve slow trials. Follow the [scorecard](https://github.com/14cole/20261028_GRIM/blob/ghost-2d/orchestration/orchestration/validation/SCORECARD.md). Use an append-only role-owned record, with exact pins and exceptions. Avoid personal paths, large arrays or a product PR. An open statistical question is an acceptable outcome.
