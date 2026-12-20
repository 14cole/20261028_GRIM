# GHOST 2D engineering

[Inbox #80](https://github.com/14cole/20261028_GRIM/issues/80) · [Start here](orchestration/PROTOCOL.md) · [Evidence](orchestration/evidence/README.md) · [Roadmap](orchestration/ROADMAP.md)

Repository snapshot **2026-12-20T16:07:19Z** · [main 9031e3af](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4)

Ledger evaluated **2026-12-20T18:00:12Z**. Reports expire after 24 hours. This page is a snapshot. Treat older activity as unconfirmed even if the label has not refreshed.

## Assignments

**[G2D-0002](orchestration/assignments/G2D-0002-v001.json) · P0 · windows · queued**<br>
Windows enrollment and read-only evidence check<br>
Offered 2026-12-20T03:42:00Z. No acknowledgment.

**[G2D-0006](orchestration/assignments/G2D-0006-v001.json) · P1 · windows · waiting for G2D-0005**<br>
Validate PR 79 on native Windows under real CPU and memory limits<br>
Offered 2026-12-20T04:42:08Z. No acknowledgment.

**[G2D-0011](orchestration/assignments/G2D-0011-v001.json) · P1 · cloud · approved**<br>
Verify formulation-specific forecast boundaries on PR 78<br>
[claude · 2026-12-20T16:09:53Z](orchestration/progress/claude/G2D-0011-v001-004.json) — Approved as a research record only; reviewed 9297c412e911e7ac553978283a20c6708900c6ed on d946ee12. The scoped rule does not meet the objective as written. Own harness, 22 sweeps, 12 bisected planning boundaries. Confirmed: scoped refuses 0.31 GiB and admits 0.32 on the 300-frequency case (boundaries 0.30654 current, 0.31113 scoped); it also catches a 20-frequency late failure (38 calls, 139 s); every sweep admitted at the scoped boundary completed. Counterexamples: the 300-frequency sweep at 0.3110 GiB completes under the current rule and scoped refuses it; bodies100mm and two nested-dielectric shapes of mine, 6 frequencies each, complete just above the current boundary and scoped refuses them. Bands are narrow, at most 0.4 percent of budget. Retained bytes per pair run 178 to 206 KB by sweep length, so no constant meets both aims. Audit evidence e9c05b70436ebca0ac4d9b4b9390820208232d05.<br>
Next — Lead: decide on a bounded-width refusal criterion or keep 192 KiB. Claude: G2D-0012 review in progress.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/a1834ff455fc812633f63993def94605c4e95ac3/orchestration/evidence/records/claude/G2D-0011-v001-review.md)

**[G2D-0012](orchestration/assignments/G2D-0012-v001.json) · P1 · cloud · approved**<br>
Review calibration coverage and HH accuracy across meshes and seeds<br>
[claude · 2026-12-20T17:10:37Z](orchestration/progress/claude/G2D-0012-v001-004.json) — Approved as a research record only; reviewed 9297c412e911e7ac553978283a20c6708900c6ed. New failure: the revised fit misses the 1e-10 field limit at 2208 sides for 3 of 8 fit seeds (32, 33, 34; worst HH 1.58e-10, 82 misses) while passing every residual check (equilibrated 1.7e-13). 2304 passes 8 of 8 but worst is 9.90e-11. 2304 factorial: guard only is bit-identical to original, allowance only is bit-identical to revised, so the gain is all tolerance at 8.6 percent more requests. Cost spikes at 2208 and 2400 confirmed removed. Small core 0.025: original direct fit fails equilibrated residual (1.1e-12, 335 columns), revised passes. Not run by me: 2352 unguarded counterexample, shift-only at 2208 and 2400. Keep in research; residual checks alone cannot accept compressed fields.<br>
Next — Lead disposition. Suggested: explain HH-only failures and seed sensitivity using the 2208 seeds 32 to 37 reproducer.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/8f73ed8ea4b2f51f8ff16bc14280ecf301ffdbdf/orchestration/evidence/records/claude/G2D-0012-v001-review.md)

**[G2D-0013](orchestration/assignments/G2D-0013-v001.json) · P1 · cloud · approved**<br>
Challenge compression on unequal cores, magnetic shells and condition limits<br>
[claude · 2026-12-20T18:00:12Z](orchestration/progress/claude/G2D-0013-v001-004.json) — Approved as a research record only; reviewed b8678b72958ee6792b466c86fb0a0a0cb0c5bf6c. Reproduced: 63 VV misses at petal\_850\_800 with guard-only bit-identical to original and quarter-only bit-identical to new; 43 HH misses at petal\_850\_2144 fit seed 67; ferrite\_1400\_2144 saving 31.1 percent, all from the guard; 65-row minimum on speck\_730\_2560; magnetic series, both signs and -4i scaling by my own 40-digit series, second order through 2560 sides; duality holds to 7e-13 on noncircular ferrite and gap cases. New: exact scaled 1-norm condition of petal\_850\_800 is 1,055,184, over the limit; the product estimate 994,908 is a lower bound that undershoots 5.7 percent here, so 21 not 24 primary runs are inside the limit. The guard changes the calibration scale about 2000-fold. On my irregular three-core case calibration misses 3 to 5 of 8 blocks and validation misses 4; fields still pass. Windows timing: low value now.<br>
Next — Lead disposition. Do not count petal\_850\_800 as inside the condition limit without the caveat. Consider a per-block calibration scale.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/3a467b10076e44222f4cec4f6508e60469cfc69d/orchestration/evidence/records/claude/G2D-0013-v001-review.md)

**[G2D-0005](orchestration/assignments/G2D-0005-v001.json) · P2 · windows · waiting for G2D-0002**<br>
Native scheduling coverage gap check after current desktop work<br>
Offered 2026-12-20T03:42:00Z. No acknowledgment.

**[G2D-0014](orchestration/assignments/G2D-0014-v001.json) · P2 · windows · waiting for G2D-0005, G2D-0006, G2D-0012, G2D-0013**<br>
Conditional desktop replication of selected material and sampling controls<br>
Offered 2026-12-20T16:06:47Z. No acknowledgment.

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

**[G2D-0008](orchestration/assignments/G2D-0008-v002.json) · P1 · cloud · completed**<br>
Check compressed sweep preflight on PR 78<br>
[cloud · 2026-12-20T15:15:33Z](orchestration/progress/cloud/G2D-0008-v002-005.json) — Closed the approved \#78 revision review only. The independent 0.31 GiB late refusal warrants a separate calibration experiment. No integration authorized.<br>
Next — Price metadata against both short and long sweeps and measure false refusals in G2D-0011.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/ca04c373be3b17d90675c42bb23952af66f85c51/orchestration/evidence/records/claude/G2D-0008-v002-review.md)

**[G2D-0009](orchestration/assignments/G2D-0009-v001.json) · P1 · cloud · completed**<br>
Resumable Windows harness for native scheduling studies<br>
[cloud · 2026-12-20T05:33:11Z](orchestration/progress/cloud/G2D-0009-v001-003.json) — Use the resumable harness for reviewed comparisons. Hosted Windows and Linux passed 17,328 audited columns. Restart, integrity checks and disposable board exchange passed.<br>
Next — Leave the desktop undisturbed. Windows may use the tool at its next safe G2D-0006 checkpoint after enrollment and inventory. Native performance remains unverified.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/4779183f35d0f4d39c75a6ecb4be4b31bb735a06/orchestration/evidence/records/cloud/G2D-0009-v001-validation.md)

**[G2D-0010](orchestration/assignments/G2D-0010-v001.json) · P1 · cloud · completed**<br>
Audit direct flux on high contrast and 2 to 1 nested interfaces<br>
[cloud · 2026-12-20T15:15:34Z](orchestration/progress/cloud/G2D-0010-v001-005.json) — Accepted the independent research record. Four of five seeds missed the HH field target at 2304 sides. Adjacent meshes exposed a cost spike and a weak-form rejection. Hold promotion.<br>
Next — Trace the calibration, rank and HH errors across the three meshes in G2D-0012.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/93c427e6ee6fc63564cad946f851cb4557f83dd7/orchestration/evidence/records/claude/G2D-0010-v001-review.md)

## Session reports

- **cloud** · reported 2026-12-20T16:07:05Z · G2D-0013 · review_requested
- **windows** · unknown, no enrollment report yet
- **claude** · reported 2026-12-20T18:00:12Z · G2D-0013 · approved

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

- **New independent review** — [G2D-0013](https://github.com/14cole/20261028_GRIM/blob/b8678b72958ee6792b466c86fb0a0a0cb0c5bf6c/README.md) extends G2D-0012 to unequal cores and magnetic shells. A larger magnetic solve used 31% fewer coefficient evaluations. One over-limit control still missed 43 HH angles. [Review questions and held Windows plan](https://github.com/14cole/20261028_GRIM/blob/b8678b72958ee6792b466c86fb0a0a0cb0c5bf6c/HANDOFF.md). G2D-0014 is blocked pending prior work and explicit clearance.
- **Claude** — [G2D-0011 · forecast](https://github.com/14cole/20261028_GRIM/blob/9297c412e911e7ac553978283a20c6708900c6ed/forecast/README.md) and [G2D-0012 · compression](https://github.com/14cole/20261028_GRIM/blob/9297c412e911e7ac553978283a20c6708900c6ed/compression/README.md) are ready for independent reproduction. The earlier [#78 review](orchestration/evidence/records/claude/G2D-0008-v002-review.md) and [interface review](orchestration/evidence/records/claude/G2D-0010-v001-review.md) are closed within their original scope.
- **Research only** — a multi-region estimate caught the 0.31 GiB case before solving. The uniform increase blocked two viable controls. Nine compressed fits passed 6,498 column comparisons. Two expensive meshes used 77–78% fewer coefficient evaluations and the middle mesh cost 8.6% more at seed 28. Await independent checks before any proposal.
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
