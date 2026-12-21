## Current handoffs · 21 December

**Priority · [Whole-solver efficiency](../orchestration/ROADMAP.md)** across [eight geometry families](../orchestration/validation/BREADTH.md). The 20–30% program goal is unproven. Report actual throughput, RAM, numerical failures and worst regressions. Single examples cannot qualify a change.

**[Read the cycle brief](../orchestration/CYCLE.md)** · Preserve any active work. A posted task does not confirm execution.

- **Windows** · [0019](../orchestration/assignments/G2D-0019-v001.json) running at last report. The [admission trace](https://github.com/14cole/20261028_GRIM/blob/97e00387c1d21fb8a814eec97160e835fec27144/orchestration/evidence/records/windows/G2D-0019-v001-admission.md) captures actual committed private pages. Preserve the existing queue.
- **Claude** · [0043 review](https://github.com/14cole/20261028_GRIM/blob/433adc3d3b2e0b4f4a5d50569196719ae050d87d/orchestration/evidence/records/claude/G2D-0043-v001-review.md) received. No rerun needed. Preserve any other active work.
- **Cloud** · [Native P1 review](https://github.com/14cole/20261028_GRIM/blob/64d49118bd80a86ab7a5985b1db0a7621f248367/orchestration/evidence/records/claude/G2D-0039-v001-review.md) found 11.75% lower median whole-process time on ten unseen small dense cases, down to 4.29% solver improvement on the largest. Running [0041](../orchestration/assignments/G2D-0041-v001.json) across the automatic transition. [0043](https://github.com/14cole/20261028_GRIM/blob/83b888a7da84d2f5bd837e060b25a8b46f31745b/README.md) found no general gain from nested conversion or cached inverse blocks. No production proposal.
- **Windows tools** · [Resumable local harness](../orchestration/tools/bench/README.md) for 0006. Normal desktop scheduling coverage is still needed.
- **Review history** · [Native coverage](../orchestration/evidence/records/claude/G2D-0002-v001-review.md) · [Prior scheduling and high contrast](../orchestration/evidence/records/claude/G2D-0022-v001-review.md) · [Monitoring](../orchestration/MONITORING.md). No direct wake-up channel.

## Latest evidence

- [Frequency recovery and scheduling](https://github.com/14cole/20261028_GRIM/blob/3db3a91064e6b43c9718f8504f25b54b462a2c75/benchmarks/ghost-2d-recovery-scheduling-9031e3af/WINDOWS.md) — #78 reduced Linux runtime by 39.2% on an injected final-frequency rejection. Under #79, targeted Windows CI workloads ran 22.7–42.2% faster when dispatch changed. Some used up to 39% more private commit. Original controls often kept the pool.
- [#78 admission data](https://github.com/14cole/20261028_GRIM/blob/52650b6c398d8e6bc9a7c6f99eb3ad99bcd1db14/benchmarks/ghost-2d-frequency-forecast-d946ee12/README.md) — six successful controls preserved 86,724 field values. Both Windows CI jobs passed 204 tests.
- [Native Windows Phase 4](https://github.com/14cole/20261028_GRIM/blob/8124e8c999a16dcb70fcfab50e171e84a5d6abce/benchmarks/ghost-2d-windows-qr-phase4/windows-qr-9031e3af/README.md) — support-aware QR cleared 202 tight-fit HH misses on coatLarge and cut standard four-thread airfoil sweep time 5.13%. Standard fitting still missed 722 columns on coatLarge.
- [Implemented changes](../orchestration/INTEGRATION.md) · [Recent experiments](../orchestration/completed/README.md) · [Decisions](../orchestration/DECISIONS.md)
- [Solver guide](../orchestration/knowledge-base/README.md) · [Validation scorecard](../orchestration/validation/SCORECARD.md) · [Reports by agent](../orchestration/progress)
- [Interface study](https://github.com/14cole/20261028_GRIM/blob/52650b6c398d8e6bc9a7c6f99eb3ad99bcd1db14/benchmarks/ghost-2d-interface-controls-9031e3af/README.md) — 52% less retained storage on one high-contrast mesh, 43 HH field misses. Keep experimental. [Earlier study](../orchestration/evidence/records/cloud/G2D-0007-v001-investigation.md) closed as research only.
