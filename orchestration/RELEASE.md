# GHOST 2D · RC1

**Linux checks passed · release on hold**
[Qualification report](https://github.com/14cole/20261028_GRIM/blob/b2640f5023bfded8de143ecec1ccf61908214bb5/benchmarks/ghost-2d-rc1/README.md) · [Code diff](https://github.com/14cole/20261028_GRIM/compare/9031e3af37857db4cd78c330b57722d0f03885a4...bd2e6563600aaa0f3db27dfc3a260e74fa3f165f) · [Live ledger](../README.md) · [Inbox](https://github.com/14cole/20261028_GRIM/issues/80)

[RC1 bd2e6563](https://github.com/14cole/20261028_GRIM/commit/bd2e6563600aaa0f3db27dfc3a260e74fa3f165f) against [main 9031e3af](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4). Native linear-panel quadrature, nested far interactions, bounded partner sharing and correction for weak interface equations. No scheduling change or new control.

## Measured on Linux · 22 December

| 16 cases, eight families | Main | RC1 | Time saved |
|---|---:|---:|---:|
| Automatic, all dense | 108.43 s | 91.13 s | 15.95% |
| Forced compression | 154.11 s | 118.60 s | 23.04% |

Three fresh pairs per case and policy, 96 of 96 faster. These totals sum the per-case medians on one worker. Median compressed peak RSS decreased 4.01%. Retained operator storage increased 10.26% at the median. [Individual timings](https://github.com/14cole/20261028_GRIM/blob/b2640f5023bfded8de143ecec1ccf61908214bb5/benchmarks/ghost-2d-rc1/q/results/pairs.csv)

- **Accuracy** · RC1 cleared 49,096 columns in 68 all-row audits including repeats. Across the 36 core cases, main missed the equilibrated criterion on 5,934 columns and the field criterion on 2,113. These counts can overlap. Both passed the physical residual check. Series convergence, 603 deep-null samples, reciprocity, memory and cancellation checks are in the report.
- **Scope** · Largest audit 5,436 unknowns. The separate 1–3 GHz continuous sweeps covered two asymmetric material assemblies. No full 1–10 GHz desktop result on RC1. The current Windows study uses different code.

## Remaining decisions

1. **Cloud 0073 complete** · [Pinned measurement](progress/cloud/G2D-0073-v001-003.json). Keep this exact candidate fixed. A new code SHA requires new evidence.
2. **Independent qualification pending** · No active assignment for RC1. Challenge the eccentric high-contrast margin, recovery and native fallback, then review retained RAM and correctness on additional shapes. [Opus 0069](evidence/records/cloud/G2D-0069-v001-review.md) is closed as separate research. Its estimator stays out.
3. **Windows pending** · Let [0070](assignments/G2D-0070-v001.json) finish uninterrupted. Only a later, separate assignment should load the RC1 DLLs and measure desktop Automatic, controlled P1, higher orders, broadband and concurrent commit. Check the ledger for last reported activity.
4. **Owner** · No merge requested. Wait for review and Windows results. Only the owner can authorize production integration.

## Parked

- [PR 79](https://github.com/14cole/20261028_GRIM/pull/79) and [Windows 0006](progress/windows/G2D-0006-v001-005.json) remain on hold for shutdown reliability. 0024 depends on that decision. No replay requested.
- [Open PRs](https://github.com/14cole/20261028_GRIM/pulls) remain separate. [18 backlog dispositions](completed/RC1-backlog.md) retain negative results and incomplete reviews. [Decision log](DECISIONS.md) · [Standards](validation/SCORECARD.md) · [Reproduction](https://github.com/14cole/20261028_GRIM/blob/b2640f5023bfded8de143ecec1ccf61908214bb5/benchmarks/ghost-2d-rc1/REPRODUCE.md)
