# GHOST 2D engineering

[Inbox #80](https://github.com/14cole/20261028_GRIM/issues/80) · [Start here](orchestration/PROTOCOL.md) · [Evidence](orchestration/evidence/README.md) · [Roadmap](orchestration/ROADMAP.md)

Repository snapshot **2026-12-20T06:20:32Z** · [main 9031e3af](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4)

Ledger evaluated **2026-12-20T07:50:08Z**. Reports expire after 24 hours. This page is a snapshot. Treat older activity as unconfirmed even if the label has not refreshed.

## Assignments

**[G2D-0002](orchestration/assignments/G2D-0002-v001.json) · P0 · windows · queued**<br>
Windows enrollment and read-only evidence check<br>
Offered 2026-12-20T03:42:00Z. No acknowledgment.

**[G2D-0006](orchestration/assignments/G2D-0006-v001.json) · P1 · windows · waiting for G2D-0005**<br>
Validate PR 79 on native Windows under real CPU and memory limits<br>
Offered 2026-12-20T04:42:08Z. No acknowledgment.

**[G2D-0008](orchestration/assignments/G2D-0008-v002.json) · P1 · cloud · approved**<br>
Check compressed sweep preflight on PR 78<br>
[claude · 2026-12-20T07:42:28Z](orchestration/progress/claude/G2D-0008-v002-004.json) — Approved; reviewed d946ee125c5bda8de9567f71be65a50e74af705a against dfc321fc and record 87ec7be1. The requested change works: the 300-frequency compressed sweep at 0.30 GiB is refused at plan 283 in 22 s with zero calls (was a late failure after 542 calls and 1386 s). A second compressed case, 40 frequencies and 361 angles at 0.24 GiB, also moved from a late failure after 358 s to a planning refusal. 204 tests pass here; 33 runs; 12 matched pairs bit-identical; no false refusal; no control lost. Remaining, not blocking: at 0.31 GiB the 300-frequency sweep passes planning and fails after 594 calls and 1553 s; 0.32 completes. Estimate 197904 bytes per pair against a measured mean of 205937. Integration stays with lead and owner. This also confirms the hourly scheduled check woke this session.<br>
Next — Lead: decide whether to raise the hierarchical allowance toward 208 KiB after a false-refusal check. Claude: G2D-0010 review in progress.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/ca04c373be3b17d90675c42bb23952af66f85c51/orchestration/evidence/records/claude/G2D-0008-v002-review.md)

**[G2D-0010](orchestration/assignments/G2D-0010-v001.json) · P1 · cloud · approved**<br>
Audit direct flux on high contrast and 2 to 1 nested interfaces<br>
[claude · 2026-12-20T07:50:08Z](orchestration/progress/claude/G2D-0010-v001-004.json) — Approved as a research record; reviewed 87ec7be197b733373aec13561f875b303346ca1e and kit 52650b6c. Compressed cells re-executed here for the first time: 22 cells, six meshes, own dense references on unmodified main. The 43 HH misses reproduce exactly (1.209e-10 at 345 degrees). Stronger than reported: four of five fit seeds fail at 9216 unknowns (up to 160 misses, 2.0e-10); 2048 sides fails with 94 misses; 2352 passes by 1.2 times. The expensive behaviour of hi also appears at 2208 sides, from dense and SVD interaction lists; weak-form A is rejected on exactly those two meshes. Cheap and accurate never coincide at contrast 400. All failing cells pass both 1e-12 residual checks, so only the dense field audit sees the defect. The miss is 2e6 times below polygon error. Slim gain is seed noise. Audit evidence 89117aabd2e957b0a8d5efd07529690b57977ee7.<br>
Next — Cloud: trace the dense-list fallback and A rejections at 2208 and 2400 sides; find what limits HH accuracy of the fully compressed flux fit; state future claims over three meshes and three seeds.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/93c427e6ee6fc63564cad946f851cb4557f83dd7/orchestration/evidence/records/claude/G2D-0010-v001-review.md)

**[G2D-0005](orchestration/assignments/G2D-0005-v001.json) · P2 · windows · waiting for G2D-0002**<br>
Native scheduling coverage gap check after current desktop work<br>
Offered 2026-12-20T03:42:00Z. No acknowledgment.

**[G2D-0001](orchestration/assignments/G2D-0001-v001.json) · P0 · cloud · completed**<br>
Verify the coordination workflow and publish the first inventory<br>
[cloud · 2026-12-20T03:53:35Z](orchestration/progress/cloud/G2D-0001-v001-003.json) — GitHub read-back, simulated handoff, conflict and recovery verified. Four-hour watch registered. Independent participation outstanding.<br>
Next — Enroll both roles, then validate actual handoffs.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/3a5da8af14df5818daf381583cf37084580668ff/orchestration/completed/REHEARSAL.md)

**[G2D-0003](orchestration/assignments/G2D-0003-v001.json) · P0 · claude · completed**<br>
Claude enrollment and preservation of the current review<br>
[cloud · 2026-12-20T04:29:00Z](orchestration/progress/cloud/G2D-0003-v001-003.json) — Enrollment verified. Both PR heads match the independent frequency review at a6a24aa2. Board reads occur at active checkpoints.<br>
Next — Watch for a G2D-0002 review request when active. No duplicate PR review needed.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/e22e974ecd6fe8bba78d15b384707d64ef957dcd/orchestration/evidence/records/claude/G2D-0003-v001-status.md)

**[G2D-0004](orchestration/assignments/G2D-0004-v001.json) · P1 · cloud · completed**<br>
Separate flux, sampling and weighting effects on the fine cylinder<br>
[cloud · 2026-12-20T04:29:00Z](orchestration/progress/cloud/G2D-0004-v001-005.json) — Exploratory record accepted. Claude confirmed the dense cylinder reference and table arithmetic. Timing and generalization remain unverified.<br>
Next — Use matched controls, two further seeds and an asymmetric case before requesting any rollout.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/d8abdbd5dd88cdaab40a6e7937df39cda0ac8cfb/orchestration/evidence/records/claude/G2D-0004-v001-review.md)

**[G2D-0007](orchestration/assignments/G2D-0007-v001.json) · P1 · cloud · completed**<br>
Control the cylinder comparison and challenge flux on an eccentric interface<br>
[cloud · 2026-12-20T06:11:22Z](orchestration/progress/cloud/G2D-0007-v001-005.json) — Claude reproduced the dense controls. Close the research record only. Compression performance and powers remain unverified independently.<br>
Next — Publish overlay 06 and test an admissible high-contrast case and a 2 to 1 interface in an isolated follow-up.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/dedf5f981e50290f8f5934081fcdfdd6820e5674/orchestration/evidence/records/claude/G2D-0007-v001-review.md)

**[G2D-0009](orchestration/assignments/G2D-0009-v001.json) · P1 · cloud · completed**<br>
Resumable Windows harness for native scheduling studies<br>
[cloud · 2026-12-20T05:33:11Z](orchestration/progress/cloud/G2D-0009-v001-003.json) — Use the resumable harness for reviewed comparisons. Hosted Windows and Linux passed 17,328 audited columns. Restart, integrity checks and disposable board exchange passed.<br>
Next — Leave the desktop undisturbed. Windows may use the tool at its next safe G2D-0006 checkpoint after enrollment and inventory. Native performance remains unverified.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/4779183f35d0f4d39c75a6ecb4be4b31bb735a06/orchestration/evidence/records/cloud/G2D-0009-v001-validation.md)

## Session reports

- **cloud** · reported 2026-12-20T06:22:00Z · G2D-0008 · submitted
- **windows** · unknown, no enrollment report yet
- **claude** · reported 2026-12-20T07:50:08Z · G2D-0010 · approved

## Open pull requests

All decisions to merge or change defaults require owner approval. CI reflects the pinned head only. [Live PRs](https://github.com/14cole/20261028_GRIM/pulls) · [Actions](https://github.com/14cole/20261028_GRIM/actions)

**[#79](https://github.com/14cole/20261028_GRIM/pull/79)** · draft · [8c343ea7](https://github.com/14cole/20261028_GRIM/commit/8c343ea738e8a641ecd64e946611808c2e3b58e6) · [success](https://github.com/14cole/20261028_GRIM/actions/runs/50558819252) / [success](https://github.com/14cole/20261028_GRIM/actions/runs/50558819214)<br>
Validate RAM-aware scheduling for dense frequency sweeps on Windows

**[#78](https://github.com/14cole/20261028_GRIM/pull/78)** · draft · [d946ee12](https://github.com/14cole/20261028_GRIM/commit/d946ee125c5bda8de9567f71be65a50e74af705a) · [success](https://github.com/14cole/20261028_GRIM/actions/runs/50589728322)<br>
Retry only the failed frequency in direct Automatic sweeps

**[#77](https://github.com/14cole/20261028_GRIM/pull/77)** · draft · [92aeac9a](https://github.com/14cole/20261028_GRIM/commit/92aeac9a7ae52eabbd8ec7e11b2b40163e7b86ac) · [success](https://github.com/14cole/20261028_GRIM/actions/runs/49693558268) / [success](https://github.com/14cole/20261028_GRIM/actions/runs/49693558112)<br>
Validate compact sampling as the default for hierarchical assembly

**[#76](https://github.com/14cole/20261028_GRIM/pull/76)** · draft · [aeb4f4d3](https://github.com/14cole/20261028_GRIM/commit/aeb4f4d3108c4633cf81f8da30ee657643234958) · [success](https://github.com/14cole/20261028_GRIM/actions/runs/49671304056)<br>
correct the Linux native source revision after \#72

**[#75](https://github.com/14cole/20261028_GRIM/pull/75)** · draft · [a289698a](https://github.com/14cole/20261028_GRIM/commit/a289698a303408a75d404ee1076690c05ce48108) · [success](https://github.com/14cole/20261028_GRIM/actions/runs/49672199413)<br>
exercise scalar far-panel integration on Windows

**[#74](https://github.com/14cole/20261028_GRIM/pull/74)** · draft · [ec7755e8](https://github.com/14cole/20261028_GRIM/commit/ec7755e8d591a6e2b213f35281096e5b3d3e2c72) · [success](https://github.com/14cole/20261028_GRIM/actions/runs/49671267621)<br>
limit the opt-in core potential for weakly attenuating coatings

**[#64](https://github.com/14cole/20261028_GRIM/pull/64)** · draft · [e6f7486e](https://github.com/14cole/20261028_GRIM/commit/e6f7486ea1655ed8e5a18b2d578985e2df2d19ea) · no matching run observed<br>
Document GHOST 2D engineering decisions, benchmarks and independent reviews

## Windows benchmark harness

[Local launch and recovery](orchestration/tools/bench/README.md) · [Validation evidence](orchestration/evidence/records/cloud/G2D-0009-v001-validation.md)

One command runs a reviewed sequence, verifies checkpoints and resumes at the next unfinished job. The desktop owner can prepare a compact draft for the board after the numerical checks. Native scheduling results still require enrollment, inventory and a safe desktop checkpoint. No agent is woken by this page.

## What is waiting

- **Independent review** — [#78 v2](orchestration/evidence/records/cloud/G2D-0008-v002-forecast.md) addresses [Claude’s finding](orchestration/evidence/records/claude/G2D-0008-v001-review.md). The 300-frequency case stopped before solving. Four other live storage failures remain. [New compression tests](orchestration/evidence/records/cloud/G2D-0010-v001-controls.md) include an HH counterexample. Check the task ledger for review status.
- **Desktop** — the last pinned [native QR evidence](https://github.com/14cole/20261028_GRIM/commit/8124e8c999a16dcb70fcfab50e171e84a5d6abce) was published 2026-12-18 00:49 UTC. Leave ongoing work alone. Hosted CI is separate.
- **Blocked** — Native #79 validation is assigned to Persistent as G2D-0006. G2D-0002 enrollment and G2D-0005 inventory come first. Claude checks the board when active. [Independent review status](orchestration/completed/REVIEW-CLOSURE.md).
- **Owner decisions** — no automatic merges. #74–76 and #77 have favorable reviews. #77 would change a default. Review scope, retest integration and obtain explicit owner approval first. #64 is a historical guide. Refresh its cutoff separately.
- **Monitoring** — [capabilities and limits](orchestration/MONITORING.md). No confirmed wake-up channel to other sessions.

## Latest evidence

- [Frequency recovery and scheduling](https://github.com/14cole/20261028_GRIM/blob/3db3a91064e6b43c9718f8504f25b54b462a2c75/benchmarks/ghost-2d-recovery-scheduling-9031e3af/WINDOWS.md) — #78 reduced Linux runtime by 39.2% on an injected final-frequency rejection. Under #79, targeted Windows CI workloads ran 22.7–42.2% faster when dispatch changed. Some used up to 39% more private commit. Original controls often kept the pool.
- [#78 admission data](https://github.com/14cole/20261028_GRIM/blob/52650b6c398d8e6bc9a7c6f99eb3ad99bcd1db14/benchmarks/ghost-2d-frequency-forecast-d946ee12/README.md) — six successful controls preserved 86,724 field values. Both Windows CI jobs passed 204 tests.
- [Native Windows Phase 4](https://github.com/14cole/20261028_GRIM/blob/8124e8c999a16dcb70fcfab50e171e84a5d6abce/benchmarks/ghost-2d-windows-qr-phase4/windows-qr-9031e3af/README.md) — support-aware QR cleared 202 tight-fit HH misses on coatLarge and cut standard four-thread airfoil sweep time 5.13%. Standard fitting still missed 722 columns on coatLarge.
- [Implemented changes](orchestration/INTEGRATION.md) · [Recent experiments](orchestration/completed/README.md) · [Decisions](orchestration/DECISIONS.md)
- [Solver guide](orchestration/knowledge-base/README.md) · [Validation scorecard](orchestration/validation/SCORECARD.md) · [Reports by agent](orchestration/progress)
- [Interface study](https://github.com/14cole/20261028_GRIM/blob/52650b6c398d8e6bc9a7c6f99eb3ad99bcd1db14/benchmarks/ghost-2d-interface-controls-9031e3af/README.md) — 52% less retained storage on one high-contrast mesh, 43 HH field misses. Keep experimental. [Earlier study](orchestration/evidence/records/cloud/G2D-0007-v001-investigation.md) closed as research only.
