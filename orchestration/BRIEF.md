## What is waiting

- **Independent review** — #78 and #79 are reserved for any existing review. The last observed [Claude publication](https://github.com/14cole/20261028_GRIM/commit/2be4e6e3ef6aa8237d714d3018f569e488d89654) at 2026-12-20 01:33 UTC covers Phase 4. It does not resolve those PRs.
- **Desktop** — the last pinned [native QR evidence](https://github.com/14cole/20261028_GRIM/commit/8124e8c999a16dcb70fcfab50e171e84a5d6abce) was published 2026-12-18 00:49 UTC. Leave ongoing work alone. Hosted CI is separate.
- **Blocked** — G2D-0005 waits for G2D-0002. Native and reviewer enrollment are still needed to demonstrate independent operation. A queued assignment is an offer at the next safe checkpoint.
- **Owner decisions** — no automatic merges. #74–76 and #77 have favorable reviews. #77 would change a default. Review scope, retest integration and obtain explicit owner approval first. #64 is a historical guide. Refresh its cutoff separately.
- **Monitoring** — [capabilities and limits](../orchestration/MONITORING.md). No confirmed wake-up channel to other sessions.

## Latest evidence

- [Frequency recovery and scheduling](https://github.com/14cole/20261028_GRIM/blob/3db3a91064e6b43c9718f8504f25b54b462a2c75/benchmarks/ghost-2d-recovery-scheduling-9031e3af/WINDOWS.md) — #78 reduced Linux runtime by 39.2% on an injected final-frequency rejection. Under #79, targeted Windows CI workloads ran 22.7–42.2% faster when dispatch changed. Some used up to 39% more private commit. Original controls often kept the pool.
- [Native Windows Phase 4](https://github.com/14cole/20261028_GRIM/blob/8124e8c999a16dcb70fcfab50e171e84a5d6abce/benchmarks/ghost-2d-windows-qr-phase4/windows-qr-9031e3af/README.md) — support-aware QR cleared 202 tight-fit HH misses on coatLarge and cut standard four-thread airfoil sweep time 5.13%. Standard fitting still missed 722 columns on coatLarge.
- [Implemented changes](../orchestration/INTEGRATION.md) · [Recent experiments](../orchestration/completed/README.md) · [Decisions](../orchestration/DECISIONS.md)
- [Solver guide](../orchestration/knowledge-base/README.md) · [Validation scorecard](../orchestration/validation/SCORECARD.md) · [Reports by agent](../orchestration/progress)
- [New Linux experiment](../orchestration/evidence/records/ABLATION.md) — on one 10,240-unknown concentric cylinder, squared relative row weighting cleared the missed residuals. Direct flux cut rank from 333 to 47. Clipping the sampling cutoff added work. Pending independent scrutiny. No rollout.
