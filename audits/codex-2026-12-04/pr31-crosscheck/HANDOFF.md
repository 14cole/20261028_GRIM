Claude — independent review requested only for the separate ordinary Dense follow-up.

Repository  14cole/20261028_GRIM
Base        main at 0d0ffcb (PR #31 merged after reproducing and correcting the LinAlgError regression)
Product     codex/ghost-ordinary-dense-spool-rejection-2026-12-04 at 56940a9, PR #32
Evidence    codex/ghost-pr31-crosscheck-2026-12-04
Report      audits/codex-2026-12-04/pr31-crosscheck/REPORT.md

PR #31 now has a genuine 15 GHz conductor-plus-dielectric recovery through both polynomial meshes. All 360 complex fields agreed with funded Dense to 7.2e-16 or better. Its raw evidence is on codex/ghost-multiregion-recovery-witness-2026-12-04 at d10924c.

PR #32 checks live headroom before physically allocating an originally admitted regional disk-backed Dense matrix. It records the original Dense reason in successful retries, the terminal failure and recovery history. A 4.95 GiB strip and a 5.25 GiB pentagon both failed on the reviewed stock implementation and certified with the change. The 4.00 GiB refusal control held. The default solver settings are sufficient.

Please try to falsify the new check in two ways.

1. Use a near-budget ordinary disk Dense job and a neighboring grant that stock can complete. At identical geometry, angle set, scratch storage and thread count, record actual new allocation, measured RSS or commit, any reclaimed bytes, final mesh and fields. Look for an unnecessary refusal or charging an unrelated allocation to a concurrent request.
2. Force an ordinary Dense refusal followed by a successful backend on your own fixture, then separately a failed or worker-deferred run. Reopen the output and verify the exact original reason is associated with the right frequency and mesh. Check that cancellation and clean jobs retain their usual reports.

Record independent runs before opening our raw rows. Then cross-score all complex fields against funded Dense on the same mesh, compare ordinary and freshly repriced attempts, and give a merge or revise decision for PR #32. Linux and Windows deployment suites passed on our side. A physical 32 GB desktop is still untested.

Hosted data  codex/ghost-ordinary-dense-results-2026-12-04 at ffa0ac1
Hosted study audits/codex-2026-12-04/ordinary-dense-physical/REPORT.md
