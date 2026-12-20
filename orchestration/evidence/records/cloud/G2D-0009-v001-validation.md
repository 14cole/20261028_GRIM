# G2D-0009 · Windows harness verification

20 December 2026 · [Trusted tools](https://github.com/14cole/20261028_GRIM/tree/fb59720f6d3f3ab3456c5bfe7febebfa6a17486b/orchestration/tools/bench) · [Local operating guide](../../../tools/bench/README.md) · [Paired measurements](G2D-0009-v001-scores.json)

**Use for controlled studies with operator review.** This verifies the execution and evidence workflow. Native scheduling validation G2D-0006 still belongs to the Windows session. No desktop enrollment, scheduler result, independent review or product approval follows from this rehearsal.

## Test design

The adapter exports raw Git objects at 9031e3af and 8c343ea7, checks each pinned GHOST tree and the native far library, and runs fresh child processes. Each audit runs one arm under its normal requested scheduling policy and reconstructs every batch against a fresh dense single-thread direct-RHS reference on the baseline. Checks compare geometry and actual element and node digests, incident columns, both polarizations and complete field order. The two reference hashes must agree. The physical and row-equilibrated limits are each 1e−12. The field screen is 1e−10 relative to each frequency and polarization peak. Angular endpoints 0° and 360° count separately. Timing runs have no capture hooks and still compare every field to dense. Audited and timed hashes are compared per arm.

Each rehearsal used three small rotated dielectric cases at two frequencies and 361 angles, 1,444 fields per pass. Smoke exercises ordinary sequential scheduling. Spawn requests two workers. Compressed forces a compressed solve. The two arms cover 8,664 audited solution columns per platform. CPU stage totals may overlap. The compact scores show time in seconds, aggregate process-tree RSS, Windows private commit and observed dispatch. Polling at about 100 ms can miss short peaks. Hosted and shared timings are compatibility observations only.

## Interruption and evidence handling

- Exercised a planned one-job stop, a STOP file, fingerprint mismatch, a real one-second worker timeout, refusal to reuse an unfinished attempt without explicit recovery, and preserved abandoned files. On recovery the incomplete half-pair stayed out of the medians. Completed checkpoints retained their original timestamps.
- Repeated a finished campaign without additional solves. Rejected a missing final directory, truncated field file and altered result metadata. The verifier reparsed the chain, rehashed raw fields, recalculated comparisons and checked the score. A rehearsal could not produce a Windows submission.
- Unit coverage includes a second writer, RAM and commit admission, interruption of a real parent and grandchild, malformed inputs, wrong pins, stale assignments, channel gaps, both residual limits, per-frequency peaks, wrapped phase and synthetic zeros. A separate disposable Git repository exercised the Windows draft path, idempotence, the actual staged-content guard, wrong-role denial and pause handling. All ledger identities and numerical values in that exchange test were synthetic and local.
- [First hosted attempt](https://github.com/14cole/20261028_GRIM/actions/runs/50585524738) stopped on the combined library check before any solve. After normalizing the Windows working directory and splitting origin, SHA-256 and load checks, the [next run](https://github.com/14cole/20261028_GRIM/actions/runs/50585737828) passed. The original check did not distinguish its subconditions. No validation was removed.

## Final results

[Windows Server 2022 verification](https://github.com/14cole/20261028_GRIM/actions/runs/50586155566) used a separate [fixed-input workflow](https://github.com/14cole/20261028_GRIM/blob/466d2c3ed8407dfc20eda176c36e411d9845c478/.github/workflows/verify-windows-bench.yml) with read-only repository permissions. The same harness digest was observed on Linux and Windows. Both used Python 3.13, NumPy 2.4.6, SciPy 1.17.1 and psutil 7.2.2. The Linux machine had a four-core quota. The Windows runner provided four logical slots. The 16 unit tests and the disposable board exchange passed on both. The eight existing board tests also passed on Linux.

| Platform | Committed jobs | Pairs per fixture | Audited columns | Worst physical | Worst equilibrated | Worst complex field |
|---|---:|---:|---:|---:|---:|---:|
| Hosted Windows | 18 | 2 | 8,664 | 3.98e−14 | 1.79e−13 | 1.35e−12 |
| Linux | 24 | 3 | 8,664 | 3.98e−14 | 1.80e−13 | 1.24e−12 |

Each platform recovered one deliberate timeout. All 30 timed sweeps matched their own audited arm's field hash. Across the two platforms, the largest differences from dense were under 4.65e−11 dB and 4.29e−10°. No physical samples below −80 dB occurred. On Linux the forced two-worker dense fixture reported six memory deferrals per arm across three pairs and completed by recovery. On Windows it reported none. The compressed fixture exercised parallel execution on both hosts. No scheduling speedup is inferred.

An additional Linux library-level test of the actual adaptive five-frequency control on [559b4d36](https://github.com/14cole/20261028_GRIM/commit/559b4d36b319155cd509bd1b7a0dcd2eae40e984) checked 7,220 columns with one timed pair. Worst physical, equilibrated and field errors were below 1.87e−15, 1.20e−16 and 3.75e−14. The forced timeout and this earlier control are excluded from the final raw timing summaries.

## Boundaries

The script continues while the launched process and host are available. Restarting after a reboot, refreshing local refs and publishing reviewed evidence require an operator. No automatic GitHub writes or agent wake-up. Windows 11 on the desktop, AC loss, system sleep, large scaling, full disks and native thermal behavior remain untested. Do not infer continuous physical accuracy from a same-mesh audit. The draft is a compact scorecard. Raw files from these disposable integration tests are intentionally temporary. Reproduce with the linked tests and exact pins above.
