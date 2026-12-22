# Evidence and independent findings

[RC1 qualification](../RELEASE.md) · [Benchmark package](https://github.com/14cole/20261028_GRIM/tree/b2640f5023bfded8de143ecec1ccf61908214bb5/benchmarks/ghost-2d-rc1) · [Backlog dispositions](../completed/RC1-backlog.md)


[Production integration and merge SHAs](../INTEGRATION.md) · [Branch snapshot](branches.tsv) · [Validation template](../validation/SCORECARD.md)

The links pin exact Git trees. Earlier independent reports share a verified cumulative tip [2be4e6e3](https://github.com/14cole/20261028_GRIM/commit/2be4e6e3ef6aa8237d714d3018f569e488d89654). They address different solver revisions. Use the revision inside each report for reproduction. Redo path substitutions in a disposable copy and inspect every harness before running.

## December 20 full native assembly and scheduling comparison

[Linux study at 75cf5080](https://github.com/14cole/20261028_GRIM/blob/75cf508037fb066acd70e484462b5127968b49d8/README.md) · [Four-arm measurements](https://github.com/14cole/20261028_GRIM/blob/75cf508037fb066acd70e484462b5127968b49d8/tables/sweeps.csv) · [Airfoil timeline](https://github.com/14cole/20261028_GRIM/blob/75cf508037fb066acd70e484462b5127968b49d8/tables/airfoil.svg) · [Source candidate](https://github.com/14cole/20261028_GRIM/blob/75cf508037fb066acd70e484462b5127968b49d8/native-p1.patch) · [Accuracy checks](https://github.com/14cole/20261028_GRIM/blob/75cf508037fb066acd70e484462b5127968b49d8/tables/checks.txt) · [Reproduction](https://github.com/14cole/20261028_GRIM/blob/75cf508037fb066acd70e484462b5127968b49d8/REPLAY.md)

34 sweeps on baseline 9031e3af and isolated candidates. Each covered 1–10 GHz, 361 azimuths and VV/HH. Integrated native assembly plus scheduling took 536 vs 572 seconds in its airfoil pair, with identical fields. The dense-only scheduling rule stayed inactive on the airfoil. Avoiding LU retries gave the largest gains on unequal material bodies and the higher-budget magnetic sweep. RAM savings were inconsistent. Seven coating angles at 10 GHz missed the dense field target on every build. Forced high-contrast compression reproduced the pre-existing [G2D-0020 observation](records/claude/G2D-0020-v001-review.md). Independent review of this candidate and Windows timings remain open. No change to the queue or production.

## December 20 frequency scheduling and near-panel assembly

[Linux research report](https://github.com/14cole/20261028_GRIM/blob/23a9410c12c1d17f378affe3e5945c48d8df6c8a/README.md) · [Worker budgets and times](https://github.com/14cole/20261028_GRIM/blob/23a9410c12c1d17f378affe3e5945c48d8df6c8a/tables/sweeps.csv) · [Numerical checks](https://github.com/14cole/20261028_GRIM/blob/23a9410c12c1d17f378affe3e5945c48d8df6c8a/tables/checks.txt) · [Methods and limitations](https://github.com/14cole/20261028_GRIM/blob/23a9410c12c1d17f378affe3e5945c48d8df6c8a/METHODS.md) · [Reproduction](https://github.com/14cole/20261028_GRIM/blob/23a9410c12c1d17f378affe3e5945c48d8df6c8a/REPLAY.md). Isolated experiments on 9031e3af, independent of the cumulative comparison and PRs 78 and 79. The benchmark includes increased peak memory on the repeated scheduling cases, an unsuccessful width-only policy, and the late grant correction. No change to agent objectives, production or acceptance limits.

## December 20 cumulative comparison

[Results](https://github.com/14cole/20261028_GRIM/blob/c228d43110d13ff2e5d4797e45387257ca7b239c/README.md) · [Linux scorecard](https://github.com/14cole/20261028_GRIM/blob/c228d43110d13ff2e5d4797e45387257ca7b239c/pilot/summary.csv) · [Desktop plan](https://github.com/14cole/20261028_GRIM/blob/c228d43110d13ff2e5d4797e45387257ca7b239c/WINDOWS.md) · [Independent challenge](https://github.com/14cole/20261028_GRIM/blob/c228d43110d13ff2e5d4797e45387257ca7b239c/REVIEW.md). A, B and C are historical production code. D is isolated research.

## December 20 assembly and inner flux studies

[Assembly patch](https://github.com/14cole/20261028_GRIM/blob/b2aa194a1091dd73606156b814e49a0d79326680/touching.patch) · [Linux measurements](https://github.com/14cole/20261028_GRIM/blob/b454c56e4e8c97d6fc1fdc668386565cee56b4f6/README.md) · [Reproduction](https://github.com/14cole/20261028_GRIM/blob/b454c56e4e8c97d6fc1fdc668386565cee56b4f6/REPLAY.md) · [Windows G2D-0017](https://github.com/14cole/20261028_GRIM/blob/b454c56e4e8c97d6fc1fdc668386565cee56b4f6/WINDOWS.md) · [Review G2D-0018](https://github.com/14cole/20261028_GRIM/blob/b454c56e4e8c97d6fc1fdc668386565cee56b4f6/REVIEW.md)

G2D-0015 and G2D-0016 are closed for research purposes. [Independent attribution review](records/claude/G2D-0015-v001-review.md) · [Independent condition review](records/claude/G2D-0016-v001-review.md). Keep the single-HH studies separate from paired assembly. The condition estimate remains a lower bound.

## December 20 material controls

[G2D-0013 research](https://github.com/14cole/20261028_GRIM/blob/b8678b72958ee6792b466c86fb0a0a0cb0c5bf6c/README.md) · [Comparisons](https://github.com/14cole/20261028_GRIM/blob/b8678b72958ee6792b466c86fb0a0a0cb0c5bf6c/scorecard.csv) · [Reproduction](https://github.com/14cole/20261028_GRIM/blob/b8678b72958ee6792b466c86fb0a0a0cb0c5bf6c/REPLAY.md) · [Review scope and conditional Windows study](https://github.com/14cole/20261028_GRIM/blob/b8678b72958ee6792b466c86fb0a0a0cb0c5bf6c/HANDOFF.md). Cloud results only.

## December 20 independent updates

- [PR 78 preflight v2](https://github.com/14cole/20261028_GRIM/blob/52650b6c398d8e6bc9a7c6f99eb3ad99bcd1db14/benchmarks/ghost-2d-frequency-forecast-d946ee12/README.md) · [Independent change request](records/claude/G2D-0008-v001-review.md)
- [Closed TYPE 5 controls and both overlays](https://github.com/14cole/20261028_GRIM/blob/52650b6c398d8e6bc9a7c6f99eb3ad99bcd1db14/benchmarks/ghost-2d-interface-controls-9031e3af/README.md) · [G2D-0007 review](records/claude/G2D-0007-v001-review.md)
- [Frequency sweeps, #78 and #79](https://github.com/14cole/20261028_GRIM/blob/a6a24aa25bc6da72879a763c20c80db3f23afdf2/audits/claude-2026-12-20/ghost-2d-frequency-sweeps-review/REVIEW.md) · [Lead checks](../completed/FREQUENCY-REVIEW.md)
- [Fine-cylinder reference and convergence](https://github.com/14cole/20261028_GRIM/blob/f0f22d8470ad72fe5fd6dd1e75e9cdaecec09ec5/audits/claude-2026-12-20/ghost-2d-g2d-0004-review/REVIEW.md) · [Evidence limits](../completed/REVIEW-CLOSURE.md)

## Cloud follow-up, December 20

- [G2D-0008 recovery changes, matched timings and dense audits](records/cloud/G2D-0008-v001-recovery.md)
- [G2D-0007 seeds, operator error and asymmetric controls](records/cloud/G2D-0007-v001-investigation.md)

## Engineering packages

- [Cloud Phase 4 fitting, rank pilot and SVD experiments](https://github.com/14cole/20261028_GRIM/tree/2644209bf0e2dbc37618da7d3196801affd714a3/benchmarks/ghost-2d-phase4-cloud-9031e3af) · [2644209b](https://github.com/14cole/20261028_GRIM/commit/2644209bf0e2dbc37618da7d3196801affd714a3)
- [Revised QR, recovery, weighting and dense comparisons](https://github.com/14cole/20261028_GRIM/tree/97ecbdcd7ed5645ebf5cfc1ac2c1e7b9e7678c12/benchmarks/ghost-2d-qr-review-34a31872) · [97ecbdcd](https://github.com/14cole/20261028_GRIM/commit/97ecbdcd7ed5645ebf5cfc1ac2c1e7b9e7678c12)
- [Earlier QR and correction evidence](https://github.com/14cole/20261028_GRIM/tree/09e4b381625f73e384ac921a199be70666e70e36/benchmarks/ghost-2d-qr-review-c88ee17c) · [09e4b381](https://github.com/14cole/20261028_GRIM/commit/09e4b381625f73e384ac921a199be70666e70e36)
- [Local retries, scheduling and hosted Windows controls](https://github.com/14cole/20261028_GRIM/tree/3db3a91064e6b43c9718f8504f25b54b462a2c75/benchmarks/ghost-2d-recovery-scheduling-9031e3af) · [3db3a910](https://github.com/14cole/20261028_GRIM/commit/3db3a91064e6b43c9718f8504f25b54b462a2c75)
- [Support QR prototype and Windows fit review](https://github.com/14cole/20261028_GRIM/tree/9253e580a9db8fccbd4b1fd1bb369d9631de5c24/benchmarks/ghost-2d-windows-fit-9031e3af) · [9253e580](https://github.com/14cole/20261028_GRIM/commit/9253e580a9db8fccbd4b1fd1bb369d9631de5c24)
- [Native Windows #63 airfoil sweep](https://github.com/14cole/20261028_GRIM/tree/914625972ced7084a6b8a8b25bb34a8780bdacf0/benchmarks/ghost-2d-windows-pr63) · [91462597](https://github.com/14cole/20261028_GRIM/commit/914625972ced7084a6b8a8b25bb34a8780bdacf0)
- [Native Phase 4 with 136 failure groups](https://github.com/14cole/20261028_GRIM/tree/8124e8c999a16dcb70fcfab50e171e84a5d6abce/benchmarks/ghost-2d-windows-qr-phase4) · [8124e8c9](https://github.com/14cole/20261028_GRIM/commit/8124e8c999a16dcb70fcfab50e171e84a5d6abce)
- [Native angular reconstruction and sweep records](https://github.com/14cole/20261028_GRIM/tree/62c42d35bae5956856ecae67f4eb566c18cd4758/benchmarks/ghost-2d-windows-reconstruction) · [62c42d35](https://github.com/14cole/20261028_GRIM/commit/62c42d35bae5956856ecae67f4eb566c18cd4758)

[Windows failures by group](https://github.com/14cole/20261028_GRIM/blob/8124e8c999a16dcb70fcfab50e171e84a5d6abce/benchmarks/ghost-2d-windows-qr-phase4/failures/INDEX.md) · [Guide through #60](https://github.com/14cole/20261028_GRIM/blob/e6f7486ea1655ed8e5a18b2d578985e2df2d19ea/docs/ghost-2d/README.md)

## Independent reports

- [phase4-review](https://github.com/14cole/20261028_GRIM/blob/2be4e6e3ef6aa8237d714d3018f569e488d89654/audits/claude-2026-12-20/ghost-2d-phase4-review/REVIEW.md) — Fine-grid rank pilot, unstable weights and common offset.
- [multifrequency-efficiency](https://github.com/14cole/20261028_GRIM/blob/2be4e6e3ef6aa8237d714d3018f569e488d89654/audits/claude-2026-12-18/ghost-2d-multifrequency-efficiency/REVIEW.md) — Per-frequency meshes, concurrency and failed reuse ideas.
- [tiled-pr77-policy-review](https://github.com/14cole/20261028_GRIM/blob/2be4e6e3ef6aa8237d714d3018f569e488d89654/audits/claude-2026-12-16/ghost-2d-tiled-pr77-policy-review/REVIEW.md) — Tile weak rows, #77 disk gains and validation policy.
- [qr-recovery-weighting-review](https://github.com/14cole/20261028_GRIM/blob/2be4e6e3ef6aa8237d714d3018f569e488d89654/audits/claude-2026-12-16/ghost-2d-qr-recovery-weighting-review/REVIEW.md) — Revised QR and recovery accepted. Sampling switch rejected.
- [qr-correction-policy-review](https://github.com/14cole/20261028_GRIM/blob/2be4e6e3ef6aa8237d714d3018f569e488d89654/audits/claude-2026-12-16/ghost-2d-qr-correction-policy-review/REVIEW.md) — Support and correction limitations before revised kit.
- [pr74-pr76-review](https://github.com/14cole/20261028_GRIM/blob/2be4e6e3ef6aa8237d714d3018f569e488d89654/audits/claude-2026-12-16/ghost-2d-pr74-pr76-review/REVIEW.md) — Core loss floor, multiple-core veto and scalar check.
- [angular-qr-weighted-review](https://github.com/14cole/20261028_GRIM/blob/2be4e6e3ef6aa8237d714d3018f569e488d89654/audits/claude-2026-12-16/ghost-2d-angular-qr-weighted-review/REVIEW.md) — Support-aware QR audit and actual patch addendum.
- [pr69-pr73-review](https://github.com/14cole/20261028_GRIM/blob/2be4e6e3ef6aa8237d714d3018f569e488d89654/audits/claude-2026-12-15/ghost-2d-pr69-pr73-review/REVIEW.md) — Panel kernels, coating and compact sampling review.
- [pr67-pr68-review](https://github.com/14cole/20261028_GRIM/blob/2be4e6e3ef6aa8237d714d3018f569e488d89654/audits/claude-2026-12-15/ghost-2d-pr67-pr68-review/REVIEW.md) — Passive coating representation resonances and input validation.
- [pr65-pr66-review](https://github.com/14cole/20261028_GRIM/blob/2be4e6e3ef6aa8237d714d3018f569e488d89654/audits/claude-2026-12-15/ghost-2d-pr65-pr66-review/REVIEW.md) — Workspace gains concentrated at high inverse ranks.
- [pr61-rereview-pr63-review](https://github.com/14cole/20261028_GRIM/blob/2be4e6e3ef6aa8237d714d3018f569e488d89654/audits/claude-2026-12-15/ghost-2d-pr61-rereview-pr63-review/REVIEW.md) — Direct flux fixes and #63 bitwise sweep comparison.
- [pr61-pr62-review](https://github.com/14cole/20261028_GRIM/blob/2be4e6e3ef6aa8237d714d3018f569e488d89654/audits/claude-2026-12-14/ghost-2d-pr61-pr62-review/REVIEW.md) — Direct flux eligibility, tile integrity and CI gaps.
- [pr60-review](https://github.com/14cole/20261028_GRIM/blob/2be4e6e3ef6aa8237d714d3018f569e488d89654/audits/claude-2026-12-14/ghost-2d-pr60-review/REVIEW.md) — Preconditioner upgrade swallowed corruption.
- [pr60-rereview](https://github.com/14cole/20261028_GRIM/blob/2be4e6e3ef6aa8237d714d3018f569e488d89654/audits/claude-2026-12-14/ghost-2d-pr60-rereview/REVIEW.md) — Integrity recheck passed. Tiled and permutation gaps tracked.
- [pr56-pr59-review](https://github.com/14cole/20261028_GRIM/blob/2be4e6e3ef6aa8237d714d3018f569e488d89654/audits/claude-2026-12-14/ghost-2d-pr56-pr59-review/REVIEW.md) — Weighted fit costs, nested field discrepancy and fallback ordering.
- [pr54-pr55-review](https://github.com/14cole/20261028_GRIM/blob/2be4e6e3ef6aa8237d714d3018f569e488d89654/audits/claude-2026-12-13/ghost-2d-pr54-pr55-review/REVIEW.md) — Joint rejection and scratch recovery failures.
- [pr54-pr55-rereview](https://github.com/14cole/20261028_GRIM/blob/2be4e6e3ef6aa8237d714d3018f569e488d89654/audits/claude-2026-12-13/ghost-2d-pr54-pr55-rereview/REVIEW.md) — Recovery, spooling and reference-mesh correction confirmed.
- [pr53-review](https://github.com/14cole/20261028_GRIM/blob/2be4e6e3ef6aa8237d714d3018f569e488d89654/audits/claude-2026-12-13/ghost-2d-pr53-review/REVIEW.md) — Contact ordering inflated ranks on four slabs.
- [pr53-rereview](https://github.com/14cole/20261028_GRIM/blob/2be4e6e3ef6aa8237d714d3018f569e488d89654/audits/claude-2026-12-13/ghost-2d-pr53-rereview/REVIEW.md) — Slab reversal resolved. Keep ordering experimental.
- [pr49-pr51-review](https://github.com/14cole/20261028_GRIM/blob/2be4e6e3ef6aa8237d714d3018f569e488d89654/audits/claude-2026-12-13/ghost-2d-pr49-pr51-review/REVIEW.md) — High-permittivity gaps and stable sorting of coincident unknowns.
- [pr48-49-50-review](https://github.com/14cole/20261028_GRIM/blob/2be4e6e3ef6aa8237d714d3018f569e488d89654/audits/claude-2026-12-13/ghost-2d-pr48-49-50-review/REVIEW.md) — Sheet junction exponent, independent FEM and PEC checks.
- [rereview-d2ab8fc](https://github.com/14cole/20261028_GRIM/blob/2be4e6e3ef6aa8237d714d3018f569e488d89654/audits/claude-2026-12-12/ghost-2d-rereview-d2ab8fc/REVIEW.md) — Global admissibility increase caused rank and peak memory regression.
- [final-review-28bd5c9](https://github.com/14cole/20261028_GRIM/blob/2be4e6e3ef6aa8237d714d3018f569e488d89654/audits/claude-2026-12-12/ghost-2d-final-review-28bd5c9/REVIEW.md) — Large-rank limit fixed. Sampled residual limitations remain.
- [accuracy-efficiency-review](https://github.com/14cole/20261028_GRIM/blob/2be4e6e3ef6aa8237d714d3018f569e488d89654/audits/claude-2026-12-12/ghost-2d-accuracy-efficiency-review/REVIEW.md) — Large-kite cache regression, sampling limitations and DLL provenance.

## Evidence policy

Use repository permalinks, never mutable links for acceptance. For a future result publish a short method, inputs or public generators, revisions, summary table, failed cases, checksums and reproducible environment requirements. Keep large arrays and raw traces at the origin. Publish only after checking content, paths and permission. Each independent reviewer controls their own report. The lead indexes links without editing original submissions.

## Coordination studies

- [G2D-0004 cloud report](records/ABLATION.md) and [paired metrics](records/ablation.csv) document three controlled factors on identical mesh and independent dense fields. The current review scope is arithmetic and inference. Public metadata does not supply all source overlays.
- [Disposable ledger rehearsal](../completed/REHEARSAL.md) records the initial seven tests. A subsequent eighth test checks ownership and immutability of new per-agent evidence. Run the current suite with `python3 -B orchestration/tools/test_board.py`.
- [G2D-0009 Windows harness verification](records/cloud/G2D-0009-v001-validation.md) covers local restart, independent dense checks and a disposable evidence handoff. [Compact scorecards](records/cloud/G2D-0009-v001-scores.json) are infrastructure tests only.

## 2026-12-20 · Forecast and compression follow-up

- [G2D-0011](https://github.com/14cole/20261028_GRIM/blob/9297c412e911e7ac553978283a20c6708900c6ed/forecast/README.md) · Price alternatives, false refusals and completed sweep comparisons against #78 d946ee12.
- [G2D-0012](https://github.com/14cole/20261028_GRIM/blob/9297c412e911e7ac553978283a20c6708900c6ed/compression/README.md) · Leaf sampling, rank growth, controlled HH tests and analytical convergence on main 9031e3af with two isolated research overlays.

[December 20 independent corrections and dispositions](../completed/MATERIAL-REVIEW.md) supersede the earlier conditional timing plan. Keep the 192 KiB forecast, hold the compression fit and count 21 eligible primary runs after the condition correction. No Windows clearance for G2D-0014.

[Adjoint sensitivity](https://github.com/14cole/20261028_GRIM/blob/184b439fa98ba7217f4d0a470ec6d482080f5c1f/README.md) · [Condition audit](https://github.com/14cole/20261028_GRIM/blob/184b439fa98ba7217f4d0a470ec6d482080f5c1f/CONDITION.md) · [Replication](https://github.com/14cole/20261028_GRIM/blob/184b439fa98ba7217f4d0a470ec6d482080f5c1f/REPLAY.md). Linux research only.
