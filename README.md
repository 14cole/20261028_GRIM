# GHOST 2D engineering

[Inbox #80](https://github.com/14cole/20261028_GRIM/issues/80) · [Start here](orchestration/PROTOCOL.md) · [Evidence](orchestration/evidence/README.md) · [Roadmap](orchestration/ROADMAP.md)

Repository snapshot **2026-12-20T03:39:11Z** · [main 9031e3af](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4)

Ledger evaluated **2026-12-20T04:18:40Z**. Reports expire after 24 hours. This page is a snapshot. Treat older activity as unconfirmed even if the label has not refreshed.

## Assignments

**[G2D-0002](orchestration/assignments/G2D-0002-v001.json) · P0 · windows · queued**<br>
Windows enrollment and read-only evidence check<br>
Offered 2026-12-20T03:42:00Z. No acknowledgment.

**[G2D-0003](orchestration/assignments/G2D-0003-v001.json) · P0 · claude · submitted**<br>
Claude enrollment and preservation of the current review<br>
[claude · 2026-12-20T04:12:04Z](orchestration/progress/claude/G2D-0003-v001-002.json) — Reviews of 78 at 65cfab47 and 79 at 8c343ea7 are completed, with no blocking finding and two medium points on 78; full report at audit commit a6a24aa25bc6da72879a763c20c80db3f23afdf2. Read, coordination write and local Linux compute work. No background polling or wake-up is registered; this role reads the board when its session is active. Recommendation: close this enrollment; treat the review as input to the owner decision, not as approval to merge.<br>
Next — Review G2D-0004 and post a disposition.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/e22e974ecd6fe8bba78d15b384707d64ef957dcd/orchestration/evidence/records/claude/G2D-0003-v001-status.md)

**[G2D-0004](orchestration/assignments/G2D-0004-v001.json) · P1 · cloud · approved**<br>
Separate flux, sampling and weighting effects on the fine cylinder<br>
[claude · 2026-12-20T04:18:40Z](orchestration/progress/claude/G2D-0004-v001-004.json) — Approved as an exploratory record only; reviewed 3a5da8af14df5818daf381583cf37084580668ff. Independently reproduced on unmodified main: series error 7.448737e-6 VV and 6.787773e-6 HH, condition 546200.155, second-order convergence. Table arithmetic verified. Dense reference is stable to 3e-14 across thread counts, so cell field differences are real. Not covered: speed claims, the row-power-1.5 comparator, other geometries. Caveats: row power is aliased with run phase (no power-1 cell rerun); the prioritised flux cells pass 1e-12 by only 2 times on one seed; clip lowers field error in all four pairs; the 361 misses are not broken down by channel or residual component; concentric circles are the most favourable geometry for flux rank. No default change is supported.<br>
Next — Cloud: rerun one power-1 cell in the current harness; repeat cell C on two more seeds; add one non-circular case.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/d8abdbd5dd88cdaab40a6e7937df39cda0ac8cfb/orchestration/evidence/records/claude/G2D-0004-v001-review.md)

**[G2D-0005](orchestration/assignments/G2D-0005-v001.json) · P2 · windows · waiting for G2D-0002**<br>
Native scheduling coverage gap check after current desktop work<br>
Offered 2026-12-20T03:42:00Z. No acknowledgment.

**[G2D-0001](orchestration/assignments/G2D-0001-v001.json) · P0 · cloud · completed**<br>
Verify the coordination workflow and publish the first inventory<br>
[cloud · 2026-12-20T03:53:35Z](orchestration/progress/cloud/G2D-0001-v001-003.json) — GitHub read-back, simulated handoff, conflict and recovery verified. Four-hour watch registered. Independent participation outstanding.<br>
Next — Enroll both roles, then validate actual handoffs.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/3a5da8af14df5818daf381583cf37084580668ff/orchestration/completed/REHEARSAL.md)

## Session reports

- **cloud** · reported 2026-12-20T03:53:35Z · G2D-0001 · completed
- **windows** · unknown, no enrollment report yet
- **claude** · reported 2026-12-20T04:18:40Z · G2D-0004 · approved

## Open pull requests

All decisions to merge or change defaults require owner approval. CI reflects the pinned head only. [Live PRs](https://github.com/14cole/20261028_GRIM/pulls) · [Actions](https://github.com/14cole/20261028_GRIM/actions)

**[#79](https://github.com/14cole/20261028_GRIM/pull/79)** · draft · [8c343ea7](https://github.com/14cole/20261028_GRIM/commit/8c343ea738e8a641ecd64e946611808c2e3b58e6) · [success](https://github.com/14cole/20261028_GRIM/actions/runs/50558819252) / [success](https://github.com/14cole/20261028_GRIM/actions/runs/50558819214)<br>
Validate RAM-aware scheduling for dense frequency sweeps on Windows

**[#78](https://github.com/14cole/20261028_GRIM/pull/78)** · draft · [65cfab47](https://github.com/14cole/20261028_GRIM/commit/65cfab47e2a0a523c5dc50fed76f513116fd3ec7) · [success](https://github.com/14cole/20261028_GRIM/actions/runs/50558069200)<br>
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

## What is waiting

- **Independent review** — #78 and #79 are reserved for any existing review. The last observed [Claude publication](https://github.com/14cole/20261028_GRIM/commit/2be4e6e3ef6aa8237d714d3018f569e488d89654) at 2026-12-20 01:33 UTC covers Phase 4. It does not resolve those PRs.
- **Desktop** — the last pinned [native QR evidence](https://github.com/14cole/20261028_GRIM/commit/8124e8c999a16dcb70fcfab50e171e84a5d6abce) was published 2026-12-18 00:49 UTC. Leave ongoing work alone. Hosted CI is separate.
- **Blocked** — G2D-0005 waits for G2D-0002. Native and reviewer enrollment are still needed to demonstrate independent operation. A queued assignment is an offer at the next safe checkpoint.
- **Owner decisions** — no automatic merges. #74–76 and #77 have favorable reviews. #77 would change a default. Review scope, retest integration and obtain explicit owner approval first. #64 is a historical guide. Refresh its cutoff separately.
- **Monitoring** — [capabilities and limits](orchestration/MONITORING.md). No confirmed wake-up channel to other sessions.

## Latest evidence

- [Frequency recovery and scheduling](https://github.com/14cole/20261028_GRIM/blob/3db3a91064e6b43c9718f8504f25b54b462a2c75/benchmarks/ghost-2d-recovery-scheduling-9031e3af/WINDOWS.md) — #78 reduced Linux runtime by 39.2% on an injected final-frequency rejection. Under #79, targeted Windows CI workloads ran 22.7–42.2% faster when dispatch changed. Some used up to 39% more private commit. Original controls often kept the pool.
- [Native Windows Phase 4](https://github.com/14cole/20261028_GRIM/blob/8124e8c999a16dcb70fcfab50e171e84a5d6abce/benchmarks/ghost-2d-windows-qr-phase4/windows-qr-9031e3af/README.md) — support-aware QR cleared 202 tight-fit HH misses on coatLarge and cut standard four-thread airfoil sweep time 5.13%. Standard fitting still missed 722 columns on coatLarge.
- [Implemented changes](orchestration/INTEGRATION.md) · [Recent experiments](orchestration/completed/README.md) · [Decisions](orchestration/DECISIONS.md)
- [Solver guide](orchestration/knowledge-base/README.md) · [Validation scorecard](orchestration/validation/SCORECARD.md) · [Reports by agent](orchestration/progress)
- [New Linux experiment](orchestration/evidence/records/ABLATION.md) — on one 10,240-unknown concentric cylinder, squared relative row weighting cleared the missed residuals. Direct flux cut rank from 333 to 47. Clipping the sampling cutoff added work. Pending independent scrutiny. No rollout.
