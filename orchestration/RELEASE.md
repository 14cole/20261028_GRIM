# GHOST 2D · Release decision

**RC1 is under test. No merge requested.** [Code](https://github.com/14cole/20261028_GRIM/compare/9031e3af37857db4cd78c330b57722d0f03885a4...bd2e6563600aaa0f3db27dfc3a260e74fa3f165f) · [Live ledger](../README.md) · [Inbox](https://github.com/14cole/20261028_GRIM/issues/80)

## One candidate

[RC1 bd2e6563](https://github.com/14cole/20261028_GRIM/commit/bd2e6563600aaa0f3db27dfc3a260e74fa3f165f) combines native linear-panel integration, nested construction of distant interactions, shared assembly and the refined protection for weak transmission equations. [Main 9031e3af](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4) is the comparison. Existing numerical limits apply. Scheduling, condition estimation and solver controls stay unchanged.

## Decision checks

- **Cloud 0073** · [Frozen comparison](assignments/G2D-0073-v001.json) in progress on Linux. All 188 existing tests passed. Await paired timings, dense and physical comparisons, release and recovery checks.
- **Windows** · [0070](assignments/G2D-0070-v001.json) measures earlier versions. Its results cannot certify this build. Exact RC1 validation waits for a separate idle window after that report.
- **Independent review** · Required on the actual code and the evidence. [Opus 0069](progress/claude/G2D-0069-v001-004.json) submitted a separate condition study for cloud review. Its prototype is outside RC1.
- **Owner** · No action until the outstanding checks have a disposition. Main and deployment require explicit authorization.

## Parked

- [PR 79](https://github.com/14cole/20261028_GRIM/pull/79) and [Windows 0006](progress/windows/G2D-0006-v001-005.json) remain on hold for shutdown reliability. 0024 remains dependent on that decision. No retry requested.
- [All open PRs](https://github.com/14cole/20261028_GRIM/pulls) remain separate. Other draft work is not a dependency of RC1.
- [18 backlog dispositions](completed/RC1-backlog.md) preserve reviews, unapproved alternatives and adverse evidence. [Earlier engineering decisions](DECISIONS.md) · [Validation standards](validation/SCORECARD.md)
