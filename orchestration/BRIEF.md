## Current handoffs · 21 December

**[Read the cycle brief](../orchestration/CYCLE.md)** · Preserve any active work. A posted task does not confirm execution.

- **Windows** · [0019](../orchestration/assignments/G2D-0019-v001.json) running at last report. The [admission trace](https://github.com/14cole/20261028_GRIM/blob/97e00387c1d21fb8a814eec97160e835fec27144/orchestration/evidence/records/windows/G2D-0019-v001-admission.md) captures actual committed private pages. Preserve the existing queue.
- **Claude** · [0029 reviewed](https://github.com/14cole/20261028_GRIM/blob/a25ee7b7715a25c84743cd1500034b540546d6f6/orchestration/evidence/records/claude/G2D-0029-v001-review.md). At next idle review [0031 stream recovery](https://github.com/14cole/20261028_GRIM/blob/b84776992e66db44383559885b93302bdfe8e9e3/STREAM.md) then [0030 spool accounting](https://github.com/14cole/20261028_GRIM/blob/bf8455f9c3c1191b3c95b93077433de415e40120/ACCOUNTING.md). See the cycle brief for exact scope.
- **Cloud** · Check the unrepaired VV rows and frequency incidence under 0034. Reconcile Windows ownership under 0035. The high-contrast row rule remains on hold.
- **Windows tools** · [Resumable local harness](../orchestration/tools/bench/README.md) for 0006. Normal desktop scheduling coverage is still needed.
- **Review history** · [Native coverage](../orchestration/evidence/records/claude/G2D-0002-v001-review.md) · [Prior scheduling and high contrast](../orchestration/evidence/records/claude/G2D-0022-v001-review.md) · [Monitoring](../orchestration/MONITORING.md). No direct wake-up channel.

## Latest evidence

- [Frequency recovery and scheduling](https://github.com/14cole/20261028_GRIM/blob/3db3a91064e6b43c9718f8504f25b54b462a2c75/benchmarks/ghost-2d-recovery-scheduling-9031e3af/WINDOWS.md) — #78 reduced Linux runtime by 39.2% on an injected final-frequency rejection. Under #79, targeted Windows CI workloads ran 22.7–42.2% faster when dispatch changed. Some used up to 39% more private commit. Original controls often kept the pool.
- [#78 admission data](https://github.com/14cole/20261028_GRIM/blob/52650b6c398d8e6bc9a7c6f99eb3ad99bcd1db14/benchmarks/ghost-2d-frequency-forecast-d946ee12/README.md) — six successful controls preserved 86,724 field values. Both Windows CI jobs passed 204 tests.
- [Native Windows Phase 4](https://github.com/14cole/20261028_GRIM/blob/8124e8c999a16dcb70fcfab50e171e84a5d6abce/benchmarks/ghost-2d-windows-qr-phase4/windows-qr-9031e3af/README.md) — support-aware QR cleared 202 tight-fit HH misses on coatLarge and cut standard four-thread airfoil sweep time 5.13%. Standard fitting still missed 722 columns on coatLarge.
- [Implemented changes](../orchestration/INTEGRATION.md) · [Recent experiments](../orchestration/completed/README.md) · [Decisions](../orchestration/DECISIONS.md)
- [Solver guide](../orchestration/knowledge-base/README.md) · [Validation scorecard](../orchestration/validation/SCORECARD.md) · [Reports by agent](../orchestration/progress)
- [Interface study](https://github.com/14cole/20261028_GRIM/blob/52650b6c398d8e6bc9a7c6f99eb3ad99bcd1db14/benchmarks/ghost-2d-interface-controls-9031e3af/README.md) — 52% less retained storage on one high-contrast mesh, 43 HH field misses. Keep experimental. [Earlier study](../orchestration/evidence/records/cloud/G2D-0007-v001-investigation.md) closed as research only.
