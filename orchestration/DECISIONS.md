# Decision history

[Exact merge and PR ledger](INTEGRATION.md) · [Reports](evidence/README.md) · [Roadmap](ROADMAP.md)

| Period | Decision and evidence | Revisit when |
|---|---|---|
| Dec 12–13 | #47 capped relaxed admissibility at 1,024 and removed a sample cache. Wider pairs and cache overhead regressed large cases. Keep general asymmetric testing primary. | New benefit survives 20k–30k and multiple densities. |
| Dec 13 | #48–52 fixed combined-field consistency, junction handling and tied ordering. #53 kept near-contact and weighted modes opt-in. A crossing-only split harmed slabs. | Check rotations, long faces, stacked slabs and multi-region controls. |
| Dec 13–14 | #54–59 improved correction, shared assembly, topology warnings and recovery. Pairing stays separate by default. | Reproduce real memory, commit and scratch behavior at scale on Windows. |
| Dec 14–15 | #60–66 improved integrity, geometry lookup and inverse workspace. Retain strong checks and require field-preserving measurements. #61 enabled experiments on fine dielectric loops only. | Verify unsupported cases, scalar and vector builds, all reconstruction and replay paths. |
| Dec 15 | #67–73 incorporated validation, panel integration and two opt-in experiments. Standard coating potential and standard sampling still form the comparison point. | Owner decision after independent review and integration checks. |
| Dec 16–20 | Retain per-frequency meshes. Review compact sampling separately from weighted fitting, recovery and scheduling. Support-aware QR and exact retained-error correction warrant independent attention. | No global fit or scheduling change on one benchmark. |
| Current | Keep existing numerical limits and forecasts. Investigate engineering phase and dB criteria without changing release tests. Preserve one ordinary user workflow. Require approval for defaults and merges. | Physical, numerical, failure and scaling evidence plus explicit approval. |

## Deferred and rejected directions

- No global admission discount. Overprediction on ordinary cases coexists with underprediction at near-contact cuts. Keep one solver with internal choices subject to proof.
- No highest-frequency mesh for speed. On an airfoil sweep own meshes took 959 s on four threads, the top mesh took 2,083 s, and a three-band plan took 1,483 s. A fine mesh can worsen conditioning, increase ranks and change fallback. Geometry/partition reuse represented roughly 1–7% of work. Previous-frequency LU, matrix interpolation and unverified field interpolation have insufficient benefit or accuracy coverage.
- No automatic fit selected solely from conditioning, sampled validation or matrix size. A retained correction cannot fix weak-row operator error. Fixed row/column powers and tight fits can inflate rank or fail on alternate seeds. A rank pilot was inert on standard fitting in the latest independent study.
- No symmetry-first roadmap. Preserve existing eligible optimization. Use arbitrary asymmetric geometry, material contrast and independent physical tests to decide general changes.
- No blanket reversal of all coating faces. Weak-loss and multiple-core cases require explicit controls. Mesh refinement changes the threshold near the perimeter floor.
- No silent partial output, threshold relaxation or suppressed integrity failure. A marked incomplete request remains a failure.

Append a dated entry for each decision with baseline, candidate, scope, accepted evidence, counterexamples, reviewer, owner approval if needed, rollback and follow-up. Never rewrite measurements to make a later decision appear pre-approved.

## 2026-12-20 · Independent review reconciled

On main 9031e3af, retain existing behavior while [#78 and #79 recommendations](completed/FREQUENCY-REVIEW.md) are pending. The review covers heads 65cfab47 and 8c343ea7. Confirm input and resource handling for #78 and native desktop memory for #79. [G2D-0004](completed/REVIEW-CLOSURE.md) is exploratory only. No rollout, merge or threshold change authorized.

## 2026-12-20 · Recovery correction and compression controls

Cloud advanced [#78 to dfc321fc](evidence/records/cloud/G2D-0008-v001-recovery.md) for independent review. Parent 65cfab47 remains the comparison and rollback point. [#79 desktop validation](assignments/G2D-0006-v001.json) is assigned after safe enrollment and coverage inventory. The [compression controls](evidence/records/cloud/G2D-0007-v001-investigation.md) support further testing only. Reject automatic promotion given the high-contrast condition failure and increased field discrepancies on the asymmetric tests. No solver changes are present on main.

## 2026-12-20 · Local benchmark execution

Use [reviewed, pinned jobs](tools/bench/README.md) with local start and explicit recovery. Preserve the Windows owner's authority over real submissions. Keep the assignment queue free of commands. A hosted rehearsal verifies compatibility only. It grants no native performance, solver selection or deployment approval. See [G2D-0009](evidence/records/cloud/G2D-0009-v001-validation.md).

## 2026-12-20 · Budget and interface checks

Retain live admission and full merge space. Price each prior pair by its planned backend on [draft 78](evidence/records/cloud/G2D-0008-v002-forecast.md). The new estimate catches the reported compressed sweep. It does not predict all allocation refusals. Keep #79 native validation separate.

Close [G2D-0007](evidence/records/claude/G2D-0007-v001-review.md) as a research record. Keep direct flux on nested interfaces out of production. [G2D-0010](evidence/records/cloud/G2D-0010-v001-controls.md) found 43 field misses despite lower storage. Check mesh sensitivity before any promotion. Keep all thresholds intact.

## 2026-12-20 · Follow-up research only

Close G2D-0008 v2 and G2D-0010 within the independent reviews. Hold integration. A uniform increase in hierarchical diagnostic estimates caused false refusals. Validate the [multi-region alternative](https://github.com/14cole/20261028_GRIM/blob/9297c412e911e7ac553978283a20c6708900c6ed/forecast/README.md) against new geometries before proposing any change. Continue pricing prior results and reserving merge space.

Retain all numerical limits. Reject a blind shift of calibration rows. [G2D-0012](https://github.com/14cole/20261028_GRIM/blob/9297c412e911e7ac553978283a20c6708900c6ed/compression/README.md) tests the coverage guard and tighter list allowance. A larger calibration scale also changes the normalization used during validation, so independent dense audits and adversarial samples remain essential. No new user option.

Keep [G2D-0013](https://github.com/14cole/20261028_GRIM/blob/b8678b72958ee6792b466c86fb0a0a0cb0c5bf6c/README.md) experimental. Separate calibration coverage from accuracy and report condition failures even when all residuals pass. A minimum sample count is a coverage guarantee only. Hold native G2D-0014 until independent review, higher-priority desktop work and explicit clearance. Keep existing resource protections and product behavior.

[December 20 independent corrections and dispositions](completed/MATERIAL-REVIEW.md) supersede the earlier conditional timing plan. Keep the 192 KiB forecast, hold the compression fit and count 21 eligible primary runs after the condition correction. No Windows clearance for G2D-0014.

Keep [G2D-0015 and G2D-0016](https://github.com/14cole/20261028_GRIM/blob/184b439fa98ba7217f4d0a470ec6d482080f5c1f/README.md) under independent review. The inner flux contribution explains the observed HH error direction. Local weighting still missed fields. More condition probes are not a certificate. No production changes.

## 20 December · research dispositions

Supersedes the open review status of G2D-0015 and G2D-0016. Close both after independent approval of the research records. [The follow-up](https://github.com/14cole/20261028_GRIM/blob/b454c56e4e8c97d6fc1fdc668386565cee56b4f6/README.md) separates actual solves, post-solve projections, estimation cost and end-to-end performance. Keep the existing cutoffs, forecasts, defaults and product branches unchanged. Request independent verification in G2D-0018 and desktop validation of the adjacent-panel patch only in G2D-0017 after the scheduler work. This does not authorize a merge.

## 20 December · concentrate on cumulative performance

Keep ongoing work intact. At the next safe checkpoint give G2D-0019 priority over unstarted desktop timing tasks after enrollment and inventory. G2D-0020 follows the ongoing review request for G2D-0018. [Linux evidence](https://github.com/14cole/20261028_GRIM/blob/c228d43110d13ff2e5d4797e45387257ca7b239c/README.md) is exploratory. No combining speedups from separate studies. Defer additional parameter sweeps until an end-to-end cost model identifies a worthwhile opportunity. Existing safety, accuracy and resource protections remain in force.

## 21 December · localized recovery and native admission

[Independent review of 0029](https://github.com/14cole/20261028_GRIM/blob/a25ee7b7715a25c84743cd1500034b540546d6f6/orchestration/evidence/records/claude/G2D-0029-v001-review.md) supports closing it as research. On held-out high-contrast bodies the proposed row rule increased field misses from 2,857 to 2,943. Do not advance it.

[0034](https://github.com/14cole/20261028_GRIM/blob/19b0bc12f9485e7c6d1a797e7402960333d970a6/followup/README.md) cleared the shared defect in both operators when triggered. One normal draw detects it about 27% of the time. At 8 GHz the full-size comparison is against a compressed control, with independent dense evidence for HH only. Require independent testing on additional natural failures and ordinary controls before a product proposal. [0035](https://github.com/14cole/20261028_GRIM/blob/31ff5cd97f8cc70140a43b92581e10a445a9a892/ACCOUNTING.md) distinguishes two Windows commit shortfalls. Keep the original admission and forecast. Preserve the native schedule and use existing counters first.

## 21 December · integration holds

Close [0030](https://github.com/14cole/20261028_GRIM/blob/aad0ad40e132b4efb237961c955538e461061d80/orchestration/evidence/records/claude/G2D-0030-v001-review.md) and [0031](https://github.com/14cole/20261028_GRIM/blob/eb481d7f5a9cb64aff2235e6272ec9a2a1fed289/orchestration/evidence/records/claude/G2D-0031-v001-review.md) as independently approved research. The Windows commit ceiling double-counts an unregistered dense operand in the observed case. Any bounded credit still requires native observation beside current admission, proof of ownership and live headroom through factorization. Do not change credit or interrupt desktop work. Treat every exception from a streamed call as invalidating all uncommitted cuts. Explicitly committed checkpoints remain separate. A desktop message must convey this even when only the exception string is shown. The UI and certified call paths remain unverified.

Hold [selective block recovery](https://github.com/14cole/20261028_GRIM/blob/a896bcf9fb87321e90622004015672d26a7abf22/README.md) for independent evaluation. Clearance of operator-row limits cannot justify release when residual or field comparisons fail. The eight-row and column checks have complementary blind spots. Performance claims are limited to measured induced failures. Do not extrapolate from them to a production sweep.

## 21 December · Broaden the performance program

Adopt the [multi-geometry evaluation rules](validation/BREADTH.md) and [effort priorities](ROADMAP.md) for new work. Require several independent geometries and materials, a check without the airfoil, a breakdown of worst regressions and independent validation before extrapolation. General gains require coverage at realistic scale. High-contrast and narrow-gap investigations remain valuable as correctness challenges. The 20–30% program goal has no effect on numerical acceptance. Preserve the active review, desktop queue, previous evidence, main and PRs.

## 21 December · Keep worker progress independent of reliable completion

[Independent review](https://github.com/14cole/20261028_GRIM/blob/2200c4ecf78a45babaeb3e37dad9b54094cc7c42/orchestration/evidence/records/claude/G2D-0046-v001-review.md) confirms a full advisory pipe can hold process shutdown on main and PR 79. Close the diagnosis, preserve the original [native timeout](https://github.com/14cole/20261028_GRIM/blob/27dbfe6e06a1526de91f354421de9ff6e5cd96b9/orchestration/evidence/records/windows/G2D-0006-v001-report.md) and do not assign the defect solely to scheduling. The exact Windows pipe state remains unproven.

Advance the [bounded progress candidate](https://github.com/14cole/20261028_GRIM/blob/628b18ba32b607d3b5a12a696e147abfee880c05/README.md) to independent review. Claude’s bounded drain is a useful alternative for the old transport. The candidate removes the feeder entirely, so a second reader or deadline-driven termination adds lifecycle risk without a pipe to drain. Only results and durable state authorize completion. [40 Linux trials](https://github.com/14cole/20261028_GRIM/blob/e96f9fb94ec3a4fca03f48de94e7639b1b3f440a/README.md) support the mechanism. Keep scheduling and integration on hold. [One guarded Windows observation](https://github.com/14cole/20261028_GRIM/blob/e96f9fb94ec3a4fca03f48de94e7639b1b3f440a/REPRODUCE.md) remains conditional on review and cloud release. No rescore of the interrupted campaign.

## 21 December · Release one Windows return check

Close [0047](https://github.com/14cole/20261028_GRIM/blob/731e18812d03deb02f53a83f43c04583a092df3c/orchestration/evidence/records/claude/G2D-0047-v001-review.md) at candidate level. Cloud checked the patch SHA, both inventories (24 and 14 files), live pins and [independent raw records](https://github.com/14cole/20261028_GRIM/tree/e3c15f5c6cc886415b7cdf4fd8210472df220bd0/audits/claude-2026-12-20/ghost-2d-g2d-0047-review/results). Zero stalls, queue sightings or remaining children in 135 incident trials and six worker-loss trials with a callback. All six other-caller digests matched their main controls. Claude reports 151 total including four smoke trials. The repaired worker-loss digest 67638adba2eafd60 occurred in six of 30 original 0046 kill trials. The two 0047 main listener controls returned d8e30c26b143d52b, another known fallback digest. Do not claim pairwise bit identity across differently timed faults. A sequential fallback can show early or regressive progress on both revisions.

Release only the [supervised no-listener pilot](https://github.com/14cole/20261028_GRIM/blob/e96f9fb94ec3a4fca03f48de94e7639b1b3f440a/REPRODUCE.md) under 0048 v1. Validate field parity and teardown. One return cannot establish reliability, speed or GUI progress behavior. A spawned listener test on native Windows remains separate future work. No action on the prior timeout, PR 79, main or default selection.

## 22 December · RC1 consolidation

[Single candidate](https://github.com/14cole/20261028_GRIM/commit/bd2e6563600aaa0f3db27dfc3a260e74fa3f165f) vs main at 9031e3af. [Disposition of 18 prior records](completed/RC1-backlog.md). No reallocation of active work. No promotion of fit experiments, scheduling or changed precision. The [release dashboard](RELEASE.md) separates evidence from release authorization.

## 22 December · Linux qualification closed

[RC1](RELEASE.md) improved all 96 paired timings and cleared all-row checks on the measured set. Retain the reported storage trade-off. Independent review and Windows results on this exact revision remain required. No promotion of [0069 condition scaling](evidence/records/cloud/G2D-0069-v001-review.md) and no change to scheduling, main, PRs or thresholds. Preserve the [previous handoff archive](https://github.com/14cole/20261028_GRIM/blob/56f6218e5189541dafed1f4024b5ece1081bc91c/orchestration/CYCLE.md).
