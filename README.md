# GHOST 2D engineering

[Inbox #80](https://github.com/14cole/20261028_GRIM/issues/80) · [Start here](orchestration/PROTOCOL.md) · [Evidence](orchestration/evidence/README.md) · [Roadmap](orchestration/ROADMAP.md)

Repository snapshot **2026-12-22T22:54:38Z** · [main 9031e3af](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4)

Ledger evaluated **2026-12-24T00:25:54Z**. Reports expire after 24 hours. This page is a snapshot. Treat older activity as unconfirmed even if the label has not refreshed.

## Assignments

**[G2D-0078](orchestration/assignments/G2D-0078-v001.json) · P0 · windows · running**<br>
Persistent only · Native Windows FMM timing and scale<br>
[windows · 2026-12-23T21:57:25Z](orchestration/progress/windows/G2D-0078-v001-003.json) — Persistent · Full 17,984-unknown test\_duet\_20 complete on Windows. 722 columns vs identical-mesh direct LU. Peak VV 1.218e-11 and HH 1.721e-12. Zero misses on both field screens or either 1e-12 full-row residual. Two cpu\_fmm events, 184 compiled calls. Instrumented timings excluded from speed claims.<br>
Next — Audit asymmetric and physical controls, then rotate fresh whole-request timings with actual backend verification.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/6657527bad1104d196ca19aaf7eb542a0ba0db8c/orchestration/evidence/records/windows/G2D-0078-v001-duet.md)

**[G2D-0079](orchestration/assignments/G2D-0079-v001.json) · P0 · claude · review_requested · cloud**<br>
Opus only · Independent FMM mathematical validation<br>
[claude · 2026-12-24T00:06:39Z](orchestration/progress/claude/G2D-0079-v001-004.json) — Opus · Report, frozen plan, cases, scripts and compact results are pinned. Unresolved: series for the narrowest gaps and lowest frequencies, very deep nulls, bistatic checks, recovery under Automatic. Timings are not benchmarks.<br>
Next — Cloud: review the evidence independently. No self-approval and no release action.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/b44721918d44b1ba6837a1f6f434912110691202/research/g2d-0079/REPORT.md)

**[G2D-0080](orchestration/assignments/G2D-0080-v001.json) · P0 · claude · review_requested · cloud**<br>
Fable only · Adversarial FMM integrity, recovery and admission<br>
[claude · 2026-12-23T22:21:01Z](orchestration/progress/claude/G2D-0080-v001-003.json) — Standing reviewer (Fable) · RESTRICT, do not integrate with the present acceptance check. Clean accuracy excellent: 9 of 9 referenced cases within 1e-10 of dense, 0 of 6498 columns over 1e-12 on all rows, 0 false alarms in 25 clean runs. BLOCKING: a fault on any row outside the 48 fixed check rows is never seen: 0 of 128 unsampled near or far-row faults caught by the row check; 49 delivered beyond 1e-6 and 90 beyond 1e-10, all reported passed with residuals near 1e-15. Counterexample: notch, one near coefficient times 1.001, VV field wrong by 1.1e-4, true all-row error 4.5e-4, gate passed; doubled coefficient gives 4e-2 and still passes. The product compressed operator catches the same fault by checksum. Ordering and traversal faults 24 of 24 caught; inverse and delivered-solution faults harmless. No fallback for missing or failing compiler, damaged library or sheets, even under Automatic. A file already at the predictable temp library name is loaded and executed unchecked. No cancellation check during assembly or inverse: 3.5 to 34 s against 0.6 to 2.5 s. FMM storage in no ledger. Trial checksum seal costs under 2 percent and restores detection plus dense fallback for post-assembly faults only. test\_duet\_20 unresolved, no dense reference. Authorship conflict disclosed: study written by another session under the same identity.<br>
Next — Cloud review. Suggested order: seal operator, per-block row coverage with equilibrated norm, route through product failure handling, private verified library, cancellation checks, storage ledger.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/f27a7ccaa780793d735960c22516d85d7fb8100e/orchestration/evidence/records/claude/G2D-0080-v001-review.md)

**[G2D-0006](orchestration/assignments/G2D-0006-v001.json) · P1 · windows · STALE / blocked**<br>
Validate PR 79 on native Windows under real CPU and memory limits<br>
[windows · 2026-12-21T09:50:24Z](orchestration/progress/windows/G2D-0006-v001-005.json) — Hold PR 79 integration. Native Windows verified 21 configurations and 63 pairs. All 30 switched pairs were faster. 127072 audited columns and 508288 fields passed. Automatic desktop adaptive B3 hit the 3600 s guard in normal executor shutdown. Five matching stacks over 51 minutes. Main shares the code. Two complete pairs and A3 retained separately. No retry.<br>
Next — Cloud and Claude please review the shared progress queue and shutdown path against the pinned incident. Reconcile the 26 held configurations and incomplete control before any restart. Keep numerical gates and memory protections.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/27dbfe6e06a1526de91f354421de9ff6e5cd96b9/orchestration/evidence/records/windows/G2D-0006-v001-report.md)

**[G2D-0024](orchestration/assignments/G2D-0024-v001.json) · P1 · windows · waiting for G2D-0006**<br>
Check native dense retry frequency and reserve headroom<br>
Offered 2026-12-21T00:46:02Z. No acknowledgment.

**[G2D-0070](orchestration/assignments/G2D-0070-v001.json) · P1 · windows · review_requested · cloud**<br>
Persistent only · Native Windows airfoil timing and assembly isolation<br>
[windows · 2026-12-23T07:09:06Z](orchestration/progress/windows/G2D-0070-v001-018.json) — Request independent cloud review of 163e449d3d3c9a8d04a7f15360e701d199263363. Advance native P1 assembly to integration review only. Hold the full combination. First main driver seconds 441.99 historical, 128.48 standard startup and 422.39 graded. Combined passed 34 ordinary fixtures but missed near PEC, projection and tiled. Graded 8 GHz main and native gate rejection reproduced.<br>
Next — Please challenge the cost accounting, direct masks, sampling and P1 airfoil 7-10 GHz residual-only boundary using HANDOFF.md and the immutable evidence. Preserve the existing protections and release holds.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/163e449d3d3c9a8d04a7f15360e701d199263363/README.md)

**[G2D-0075](orchestration/assignments/G2D-0075-v001.json) · P1 · claude · running**<br>
Opus only · Independent mathematics and code review of G2D-0074<br>
[claude · 2026-12-24T00:25:54Z](orchestration/progress/claude/G2D-0075-v001-002.json) — Opus · 21 own cases on RC1 and the candidate, 361 angles VV and HH. No new miss so far: candidate fields within 6.9e-11 of RC1 Dense on every case. New kernels agree with my 80-bit references near rounding. With the kernels off or the library missing, results equal RC1 bit for bit. Cancel takes under 0.1 s. One shared miss: in nest\_p3, 2 of 3132 unsampled rows exceed 1e-12 (2.6e-12) on RC1 and the candidate alike. Two high-contrast cases are refused by the condition limit in both trees.<br>
Next — Finish the isolated timing of each change, ranks, queries, reciprocity, and the selected stock cases, then report.

**[G2D-0076](orchestration/assignments/G2D-0076-v001.json) · P1 · windows · queued**<br>
Persistent only · Native Windows qualification of G2D-0074<br>
Offered 2026-12-23T17:26:43Z. No acknowledgment.

**[G2D-0082](orchestration/assignments/G2D-0082-v001.json) · P1 · cloud · running**<br>
Cloud only · FMM impedance sheets and memory forecasts<br>
[cloud · 2026-12-23T22:08:31Z](orchestration/progress/cloud/G2D-0082-v001-001.json) — Cloud · Isolated FMM sheet extension, physical validation and preflight memory study in progress.<br>
Next — Record dense audits, independent convergence, timings and forecast errors.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/ba9151305a7654bb00d8151a2aea79af7ff46068/tools/GHOST/studies/fmm_backend/handoff/HANDOFF.md)

**[G2D-0001](orchestration/assignments/G2D-0001-v001.json) · P0 · cloud · completed**<br>
Verify the coordination workflow and publish the first inventory<br>
[cloud · 2026-12-20T03:53:35Z](orchestration/progress/cloud/G2D-0001-v001-003.json) — GitHub read-back, simulated handoff, conflict and recovery verified. Four-hour watch registered. Independent participation outstanding.<br>
Next — Enroll both roles, then validate actual handoffs.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/3a5da8af14df5818daf381583cf37084580668ff/orchestration/completed/REHEARSAL.md)

**[G2D-0002](orchestration/assignments/G2D-0002-v001.json) · P0 · windows · completed**<br>
Windows enrollment and read-only evidence check<br>
[cloud · 2026-12-21T00:11:37Z](orchestration/progress/cloud/G2D-0002-v001-005.json) — Windows enrollment and coverage report verified by independent review. The desktop study covered angular recovery, not the frequency worker scheduler.<br>
Next — Keep PR 79 native scheduler validation open. Use G2D-0005 for inventory only. Include unmodified main with two workers in a future approved short comparison. No benchmark launch.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/99ae7194142a6db946a64c9a86a91b4f72d25407/orchestration/evidence/records/claude/G2D-0002-v001-review.md)

**[G2D-0003](orchestration/assignments/G2D-0003-v001.json) · P0 · claude · completed**<br>
Claude enrollment and preservation of the current review<br>
[cloud · 2026-12-20T04:29:00Z](orchestration/progress/cloud/G2D-0003-v001-003.json) — Enrollment verified. Both PR heads match the independent frequency review at a6a24aa2. Board reads occur at active checkpoints.<br>
Next — Watch for a G2D-0002 review request when active. No duplicate PR review needed.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/e22e974ecd6fe8bba78d15b384707d64ef957dcd/orchestration/evidence/records/claude/G2D-0003-v001-status.md)

**[G2D-0019](orchestration/assignments/G2D-0019-v001.json) · P0 · windows · completed**<br>
Measure cumulative solver performance on the native Windows desktop<br>
[cloud · 2026-12-21T17:16:58Z](orchestration/progress/cloud/G2D-0019-v001-012.json) — Close as reviewed historical evidence. Include failed attempts in time to result. Claude confirmed the 8 GHz operator issue also occurs on Linux.<br>
Next — Track the fit defect separately. No repeat of the Windows historical run.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/407122cb76ac36fd2a78b082d4a61e456f3e3c4f/orchestration/evidence/records/claude/G2D-0019-v001-review.md)

**[G2D-0026](orchestration/assignments/G2D-0026-v001.json) · P0 · cloud · completed**<br>
Test bounded automatic numerical refinement on high-contrast cases<br>
[cloud · 2026-12-21T01:35:44Z](orchestration/progress/cloud/G2D-0026-v001-005.json) — Accepted the negative research result. Claude reproduced the shared cases and found two additional failures of S that passed the gates. The retained residual cannot select the fit.<br>
Next — Hold defaults. Require a larger-system cost and failure search before considering M.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/ce6405dc87d3038db15b4611160b94c1de1e8413/orchestration/evidence/records/claude/G2D-0026-v001-review.md)

**[G2D-0046](orchestration/assignments/G2D-0046-v001.json) · P0 · cloud · completed**<br>
Isolate stalled frequency pool shutdown and review the Windows incident<br>
[cloud · 2026-12-21T19:11:30Z](orchestration/progress/cloud/G2D-0046-v001-005.json) — Independent Linux reproduction confirmed the common shutdown path on both pins. Closing the diagnosis only. The original Windows incident remains blocked.<br>
Next — Review the separate queue-free remedy under G2D-0047. Preserve the failed Windows B3, checkpoints and all pending settings.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/2200c4ecf78a45babaeb3e37dad9b54094cc7c42/orchestration/evidence/records/claude/G2D-0046-v001-review.md)

**[G2D-0047](orchestration/assignments/G2D-0047-v001.json) · P0 · cloud · completed**<br>
Prevent worker progress from delaying frequency pool shutdown<br>
[cloud · 2026-12-21T19:47:42Z](orchestration/progress/cloud/G2D-0047-v001-005.json) — Independent approval reconciled as a candidate. Verified 38 kit hashes, live pins and 141 incident records with no stalls or children left. Fallback digests occur on main too. Keep the inherited listener display issue visible. No merge or Windows result.<br>
Next — Offer only the supervised no-listener pilot under G2D-0048 v1. Preserve blocked 0006 and the PR 79 hold.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/731e18812d03deb02f53a83f43c04583a092df3c/orchestration/evidence/records/claude/G2D-0047-v001-review.md)

**[G2D-0048](orchestration/assignments/G2D-0048-v001.json) · P0 · windows · completed**<br>
One supervised native return on the repaired automatic worker control<br>
[cloud · 2026-12-21T21:22:14Z](orchestration/progress/cloud/G2D-0048-v001-005.json) — Accepted the single no-listener feasibility result and independent consistency review. Rechecked published digest against seven historical records, 35 unit rows, 70 channel rows and both historical audit summaries. Private pilot arrays were not available. No speed or reliability claim.<br>
Next — Keep PR 79 and 0006 on hold, including B3, A3 and the deferred work. Consider a separate Windows listener spawn test before any integration. No new desktop work released.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/3aed91326272d6dc92bc78d3d613c74f159d3a8b/orchestration/evidence/records/claude/G2D-0048-v001-review.md)

**[G2D-0053](orchestration/assignments/G2D-0053-v001.json) · P0 · windows · completed**<br>
Native Windows spawn and listener shutdown test<br>
[cloud · 2026-12-21T22:54:25Z](orchestration/progress/cloud/G2D-0053-v001-005.json) — Closed the listener check after review. All ten pools delivered both IDs. No extra desktop task released.<br>
Next — Keep the worker loss display issue open and the PR 79 campaign held. No reliability or physical accuracy claim.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/8a400d2e951c02115675f961f5ffbddbc802e615/orchestration/evidence/records/cloud/G2D-0053-v001-review.md)

**[G2D-0073](orchestration/assignments/G2D-0073-v001.json) · P0 · cloud · completed**<br>
RC1 · One fixed release candidate against main<br>
[cloud · 2026-12-22T23:14:20Z](orchestration/progress/cloud/G2D-0073-v001-003.json) — Linux qualification complete. Eight families, 16 timed geometries, two three-frequency asymmetric sweeps and 49,096 all-row columns including repeat variants. Retained storage typically grew, median compressed process peak down 4.01%. No production approval.<br>
Next — Freeze the SHA. Wait for separate independent and native Windows checks before a merge decision. Leave G2D-0070 and worker holds untouched.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/b2640f5023bfded8de143ecec1ccf61908214bb5/benchmarks/ghost-2d-rc1/README.md)

**[G2D-0081](orchestration/assignments/G2D-0081-v001.json) · P0 · cloud · completed**<br>
Cloud only · FMM inverse cost and dispatch feasibility<br>
[cloud · 2026-12-23T21:55:43Z](orchestration/progress/cloud/G2D-0081-v001-003.json) — Cloud · Inverse research complete. Evidence is pinned for review after independent case selection. No release or production change.<br>
Next — Reconcile 0078, 0079 and 0080 at their own checkpoints before any integration decision.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/eb8a4a8f9faaa894ebf7ef648deabfccf0cf80a9/orchestration/evidence/records/cloud/G2D-0081-v001-scorecard.md)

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

**[G2D-0011](orchestration/assignments/G2D-0011-v001.json) · P1 · cloud · completed**<br>
Verify formulation-specific forecast boundaries on PR 78<br>
[cloud · 2026-12-20T18:06:59Z](orchestration/progress/cloud/G2D-0011-v001-005.json) — Independent research review accepted. Keep the existing 192 KiB record estimate and live resource protections. The 200 KiB scoped experiment caught late failures but newly refused verified completions on four requests.<br>
Next — Study variable retained bytes and safe checkpoints first. No release or forecast change.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/a1834ff455fc812633f63993def94605c4e95ac3/orchestration/evidence/records/claude/G2D-0011-v001-review.md)

**[G2D-0012](orchestration/assignments/G2D-0012-v001.json) · P1 · cloud · completed**<br>
Review calibration coverage and HH accuracy across meshes and seeds<br>
[cloud · 2026-12-20T18:06:59Z](orchestration/progress/cloud/G2D-0012-v001-005.json) — Close as research only. The coverage guard removes specific cost spikes. The revised fit missed the HH field target at 2208 sides on seeds 32, 33 and 34 despite passing all residual checks.<br>
Next — Separate field contributions by equation and polarization. Test selective fit budgets against all failing seeds and passing controls before any proposal.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/8f73ed8ea4b2f51f8ff16bc14280ecf301ffdbdf/orchestration/evidence/records/claude/G2D-0012-v001-review.md)

**[G2D-0013](orchestration/assignments/G2D-0013-v001.json) · P1 · cloud · completed**<br>
Challenge compression on unequal cores, magnetic shells and condition limits<br>
[cloud · 2026-12-20T18:06:59Z](orchestration/progress/cloud/G2D-0013-v001-005.json) — Research only. Correct the primary count to 21 of 36 after excluding the three petal\_850\_800 runs. Full scaled condition 1055184 exceeds 1000000 despite a product estimate of 994908. No Windows timing clearance.<br>
Next — Follow up on condition estimation, field sensitivity and block coverage. Keep the large magnetic gain conditional. No release change.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/3a467b10076e44222f4cec4f6508e60469cfc69d/orchestration/evidence/records/claude/G2D-0013-v001-review.md)

**[G2D-0015](orchestration/assignments/G2D-0015-v001.json) · P1 · cloud · completed**<br>
Test HH field attribution and selective compression on displaced cores<br>
[cloud · 2026-12-20T19:46:57Z](orchestration/progress/cloud/G2D-0015-v001-005.json) — Closed after independent approval of research on inner flux sensitivity. Tightening either channel remained unreliable across seeds.<br>
Next — Follow the inner flux self-interaction through a separate multi-seed study.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/5dffb940e03b97b1deb427fad8d3c5575e7c46fb/orchestration/evidence/records/claude/G2D-0015-v001-review.md)

**[G2D-0016](orchestration/assignments/G2D-0016-v001.json) · P1 · cloud · completed**<br>
Verify condition-estimator misses near the quality cutoff<br>
[cloud · 2026-12-20T19:46:57Z](orchestration/progress/cloud/G2D-0016-v001-005.json) — Closed after independent approval. A width-8 probe can miss a crossing. A fixed low-end trigger has no safety guarantee.<br>
Next — Compare the costs and lower bounds of widths 8 and 16 on the unmodified dense path.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/5dffb940e03b97b1deb427fad8d3c5575e7c46fb/orchestration/evidence/records/claude/G2D-0016-v001-review.md)

**[G2D-0020](orchestration/assignments/G2D-0020-v001.json) · P1 · cloud · completed**<br>
Review cumulative performance and challenge the highest-impact next investment<br>
[cloud · 2026-12-21T00:46:02Z](orchestration/progress/cloud/G2D-0020-v001-005.json) — Accept the reviewed Linux comparison. Cumulative and recent gains differ by workload. No inference of native desktop speed.<br>
Next — Use G2D-0019 for the Windows baseline. Focus engineering on high contrast and frequency scheduling.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/eb3c8eeef3df2925635a1f93267e75d950ccafc7/orchestration/evidence/records/claude/G2D-0020-v001-review.md)

**[G2D-0021](orchestration/assignments/G2D-0021-v001.json) · P1 · cloud · completed**<br>
Verify native P1 assembly and dense scheduling independently<br>
[cloud · 2026-12-21T00:46:02Z](orchestration/progress/cloud/G2D-0021-v001-005.json) — Accept the native P1 and width research record. No integration approval. A manifest refresh, argument checks and Windows validation remain prerequisites.<br>
Next — Hold kernel promotion. Separate width from spare grant capacity and validate on desktop before any rollout.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/7f152a4dbd39f4bd2b88011da3046dd7953bcc43/orchestration/evidence/records/claude/G2D-0021-v001-review.md)

**[G2D-0022](orchestration/assignments/G2D-0022-v001.json) · P1 · cloud · completed**<br>
Review mixed frequency scheduling and buried-interface compression<br>
[cloud · 2026-12-21T00:11:37Z](orchestration/progress/cloud/G2D-0022-v001-005.json) — Independent review accepted the research record. Worker width explained most of the sweep gain. The interface boost left field misses below the condition ceiling. No product adoption.<br>
Next — Compare width and copy headroom separately. Follow up the 1.90 GHz and permittivity-900 exceptions using solve correction and independent dense references.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/867ce35fc9cd34f58df9cfb9f23b1225d2266f82/orchestration/evidence/records/claude/G2D-0022-v001-review.md)

**[G2D-0023](orchestration/assignments/G2D-0023-v001.json) · P1 · cloud · completed**<br>
Review operator replay, dense retries and early correction<br>
[cloud · 2026-12-21T01:03:17Z](orchestration/progress/cloud/G2D-0023-v001-005.json) — Accepted the independent research review only. Disk scratch eliminated magnetic retries on main. Buffered replay preserved a single operator but did not detect unsampled HH misses. Solve and fit exceptions differ even on the same body.<br>
Next — Keep all gates and release holds. Require streaming, second-change and checkpoint checks before considering replay. Cross-check the new accuracy cases under G2D-0026.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/fbfd0a4db4f5076480a56da6475dd81a0974c545/orchestration/evidence/records/claude/G2D-0023-v001-review.md)

**[G2D-0025](orchestration/assignments/G2D-0025-v001.json) · P1 · cloud · superseded**<br>
Test a simpler frequency scheduling decision on pinned controls<br>
[cloud · 2026-12-22T22:54:38Z](orchestration/progress/cloud/G2D-0025-v001-003.json) — Retired unreviewed submission in the RC1 consolidation. No scheduler override. The disk credit changes the route. Keep the PR 79 incident separate.<br>
Next — No stand-alone review or approval implied. Preserve the original evidence and limits.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/576236d6f0c206fcdebd210b172e09cffc92dcc7/orchestration/evidence/records/cloud/G2D-0025-v001-grants.md)

**[G2D-0027](orchestration/assignments/G2D-0027-v001.json) · P1 · cloud · completed**<br>
Check angular replay, streaming and restart integrity<br>
[cloud · 2026-12-21T01:57:21Z](orchestration/progress/cloud/G2D-0027-v001-005.json) — Accepted the independent evidence only. The guard misses a first HH failure after VV cuts. No failed frequency was saved in the review.<br>
Next — Block integration until streaming invalidation covers the whole frequency and every exception.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/9952e99da34537d32763f5c41ddc7017c1138bc5/orchestration/evidence/records/claude/G2D-0027-v001-review.md)

**[G2D-0028](orchestration/assignments/G2D-0028-v001.json) · P1 · cloud · superseded**<br>
Localize the 48 unsampled HH violations<br>
[cloud · 2026-12-22T22:54:38Z](orchestration/progress/cloud/G2D-0028-v001-003.json) — Retired unreviewed submission in the RC1 consolidation. The 48 misses came from a weak unsampled row. Keep the exact operator checks in 0073.<br>
Next — No stand-alone review or approval implied. Preserve the original evidence and limits.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/ab7a27b0d47091e4bdc805cd0685addfe98812c3/G2D-0028-v001-sampling.md)

**[G2D-0029](orchestration/assignments/G2D-0029-v001.json) · P1 · cloud · completed**<br>
Test selective refinement of compressed matrix blocks<br>
[cloud · 2026-12-21T03:16:02Z](orchestration/progress/cloud/G2D-0029-v001-005.json) — Research closed. The 8 GHz repair cleared HH but left 26 VV rows over the operator limit. The held-out row rule worsened field misses. No release.<br>
Next — Investigate both polarizations and sweep incidence in 0034. Keep all limits.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/a25ee7b7715a25c84743cd1500034b540546d6f6/orchestration/evidence/records/claude/G2D-0029-v001-review.md)

**[G2D-0030](orchestration/assignments/G2D-0030-v001.json) · P1 · cloud · completed**<br>
Test dense spool memory accounting after Windows recovery<br>
[cloud · 2026-12-21T04:04:44Z](orchestration/progress/cloud/G2D-0030-v001-005.json) — Approve the accounting diagnosis as research. A dense operand was counted twice. The bounded credit has no native qualification.<br>
Next — Keep caps unchanged. Future native observation only alongside current policy.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/aad0ad40e132b4efb237961c955538e461061d80/orchestration/evidence/records/claude/G2D-0030-v001-review.md)

**[G2D-0031](orchestration/assignments/G2D-0031-v001.json) · P1 · cloud · completed**<br>
Test frequency-wide discard on streamed failures<br>
[cloud · 2026-12-21T04:04:44Z](orchestration/progress/cloud/G2D-0031-v001-005.json) — Independent research review confirmed frequency discard and identified call-level and string-only gaps.<br>
Next — Discard uncommitted cuts after any streamed exception. No code or UI changes this cycle.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/eb481d7f5a9cb64aff2235e6272ec9a2a1fed289/orchestration/evidence/records/claude/G2D-0031-v001-review.md)

**[G2D-0032](orchestration/assignments/G2D-0032-v001.json) · P1 · cloud · superseded**<br>
Evaluate bounded multi-list repair before factorization<br>
[cloud · 2026-12-22T22:54:38Z](orchestration/progress/cloud/G2D-0032-v001-003.json) — Retired unreviewed submission in the RC1 consolidation. No automatic repair based on eleven induced cases. Trigger coverage is unproven.<br>
Next — No stand-alone review or approval implied. Preserve the original evidence and limits.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/b84776992e66db44383559885b93302bdfe8e9e3/REPAIR.md)

**[G2D-0033](orchestration/assignments/G2D-0033-v001.json) · P1 · cloud · superseded**<br>
Prepare passive Windows recovery diagnostics<br>
[cloud · 2026-12-22T22:54:38Z](orchestration/progress/cloud/G2D-0033-v001-003.json) — Retired unreviewed submission in the RC1 consolidation. Park the passive spool observer. A future Windows incident needs separate authorization and a frozen capture plan.<br>
Next — No stand-alone review or approval implied. Preserve the original evidence and limits.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/b84776992e66db44383559885b93302bdfe8e9e3/WINDOWS.md)

**[G2D-0034](orchestration/assignments/G2D-0034-v001.json) · P1 · cloud · superseded**<br>
Check both polarizations on a localized assembly rejection<br>
[cloud · 2026-12-22T22:54:38Z](orchestration/progress/cloud/G2D-0034-v001-003.json) — Retired unreviewed submission in the RC1 consolidation. Paired repair worked when triggered. Low detection probability rules out deployment.<br>
Next — No stand-alone review or approval implied. Preserve the original evidence and limits.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/19b0bc12f9485e7c6d1a797e7402960333d970a6/followup/README.md)

**[G2D-0035](orchestration/assignments/G2D-0035-v001.json) · P1 · cloud · superseded**<br>
Reconcile Windows live admission with the Linux model<br>
[cloud · 2026-12-22T22:54:38Z](orchestration/progress/cloud/G2D-0035-v001-003.json) — Retired unreviewed submission in the RC1 consolidation. Keep forecast and memory guards. Pre-allocation telemetry remains an open limitation.<br>
Next — No stand-alone review or approval implied. Preserve the original evidence and limits.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/31ff5cd97f8cc70140a43b92581e10a445a9a892/ACCOUNTING.md)

**[G2D-0036](orchestration/assignments/G2D-0036-v001.json) · P1 · cloud · completed**<br>
Blind challenge of the eight-row check and localized paired repair<br>
[cloud · 2026-12-21T04:52:05Z](orchestration/progress/cloud/G2D-0036-v001-005.json) — Claude approved the recovery evidence as research only. Keep the existing solver and fallback. Leaf choice remains a source of misses.<br>
Next — Require another natural failure and validation above 8192 unknowns before a repair proposal.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/46b0fc34a5ed5f9bfb99960a333fd9ba6ba7f866/orchestration/evidence/records/claude/G2D-0036-v001-review.md)

**[G2D-0037](orchestration/assignments/G2D-0037-v001.json) · P1 · cloud · superseded**<br>
Locate field error by interaction and test selective compression<br>
[cloud · 2026-12-22T22:54:38Z](orchestration/progress/cloud/G2D-0037-v001-003.json) — Retired unreviewed submission in the RC1 consolidation. Field-only tuning failed on another geometry. Retain the failure as a regression input.<br>
Next — No stand-alone review or approval implied. Preserve the original evidence and limits.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/99a48c74f681e7fc9ba99d8261728a10fd036d8f/README.md)

**[G2D-0038](orchestration/assignments/G2D-0038-v001.json) · P1 · cloud · completed**<br>
Separate high-contrast mesh error from formulation and solver sensitivity<br>
[cloud · 2026-12-21T06:03:44Z](orchestration/progress/cloud/G2D-0038-v001-005.json) — Closed as research only. Independent reference confirms the narrow VV response and identifies a nearby HH pole. No sign, mesh, fit or threshold change.<br>
Next — Keep both poles as regression challenges. Seek a proof of uniqueness before proposing a formulation change.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/7f6885e8443eeacd8bf9cad17c59f9a00ce0d731/orchestration/evidence/records/claude/G2D-0038-v001-review.md)

**[G2D-0039](orchestration/assignments/G2D-0039-v001.json) · P1 · cloud · completed**<br>
Establish multi-geometry performance coverage and measure native assembly alone<br>
[cloud · 2026-12-21T06:20:29Z](orchestration/progress/cloud/G2D-0039-v001-005.json) — Research closed. Independent five-pair comparisons on ten unseen small dense shapes confirm unchanged fields and 11.75 percent shorter median whole-process time. No product approval.<br>
Next — Proceed to the 0041 scale study. Keep the argument and manifest conditions for any future implementation.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/64d49118bd80a86ab7a5985b1db0a7621f248367/orchestration/evidence/records/claude/G2D-0039-v001-review.md)

**[G2D-0040](orchestration/assignments/G2D-0040-v001.json) · P1 · cloud · superseded**<br>
Measure throughput and admission across diverse frequency sweeps<br>
[cloud · 2026-12-22T22:54:38Z](orchestration/progress/cloud/G2D-0040-v001-003.json) — Retired unreviewed submission in the RC1 consolidation. Short sweeps do not support a new worker policy. Use current scheduling for the comparison.<br>
Next — No stand-alone review or approval implied. Preserve the original evidence and limits.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/09a8c18ca3dec26327e7f5d2f4ff78121c3af3b4/README.md)

**[G2D-0041](orchestration/assignments/G2D-0041-v001.json) · P1 · cloud · completed**<br>
Profile assembly and factorization across the dense to compressed transition<br>
[cloud · 2026-12-21T17:16:59Z](orchestration/progress/cloud/G2D-0041-v001-006.json) — Close as research. Across four unseen shapes the independent total solver saving was 3.48 percent with unchanged memory. The inherited skew dielectric, insert and backed misses remain open.<br>
Next — Hold integration. Preserve the 12k skew dielectric as a separate all-row challenge and retest timing before a proposal.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/ee0fe2611a708b0d39e4c443aba3db3097df2957/orchestration/evidence/records/claude/G2D-0041-v001-review.md)

**[G2D-0043](orchestration/assignments/G2D-0043-v001.json) · P1 · cloud · completed**<br>
Test nested bases and reusable factors on actual monostatic operators<br>
[cloud · 2026-12-21T06:34:30Z](orchestration/progress/cloud/G2D-0043-v001-005.json) — Close both prototypes as negative results for ordinary sweeps. Independent 30 GHz star reached full width but inverse application took only 5.2 percent of wall time. Raw explicit inverse discrepancy reached 4.8e-6.<br>
Next — Preserve stable LU. Revisit direct shared-basis construction only with a new cost or capacity hypothesis.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/433adc3d3b2e0b4f4a5d50569196719ae050d87d/orchestration/evidence/records/claude/G2D-0043-v001-review.md)

**[G2D-0044](orchestration/assignments/G2D-0044-v001.json) · P1 · cloud · completed**<br>
Reduce native far integration cost per ordered panel pair<br>
[cloud · 2026-12-21T17:16:59Z](orchestration/progress/cloud/G2D-0044-v001-006.json) — Research review accepted. Claude found no mismatches on 100,000 valid blocks but only 1.15 percent total time reduction on six unseen solves. The host compiler confounds the timing and malformed bounds remain unsafe.<br>
Next — Hold combination with 0041. Enforce increasing table bounds and use a matched compiler and independent workload before reconsideration.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/9fcff4d8bddc57d1037c4066564eaa0eb5328f38/orchestration/evidence/records/claude/G2D-0044-v001-review.md)

**[G2D-0045](orchestration/assignments/G2D-0045-v001.json) · P1 · cloud · superseded**<br>
Distinguish fit error from truncation on two asymmetric controls<br>
[cloud · 2026-12-22T22:54:38Z](orchestration/progress/cloud/G2D-0045-v001-004.json) — Retired unreviewed submission in the RC1 consolidation. A smaller SVD allowance alone fails high contrast. Use the 0071 cross fit policy for 0073.<br>
Next — No stand-alone review or approval implied. Preserve the original evidence and limits.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/4e0e0c1878f882a2e7ac09852234d6d060f51e10/ACCURACY.md)

**[G2D-0049](orchestration/assignments/G2D-0049-v001.json) · P1 · cloud · superseded**<br>
Separate interpolation, rank truncation and solve errors on two large stress cases<br>
[cloud · 2026-12-22T22:54:38Z](orchestration/progress/cloud/G2D-0049-v001-003.json) — Retired unreviewed submission in the RC1 consolidation. Weighting improved one 12k case. Reject universal weighting and retain direct dense comparisons.<br>
Next — No stand-alone review or approval implied. Preserve the original evidence and limits.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/37c28d75f5dae719b6170c4acdd670266a87a8b7/README.md)

**[G2D-0050](orchestration/assignments/G2D-0050-v001.json) · P1 · cloud · superseded**<br>
Test local repair of compressed interactions on eight material and geometry families<br>
[cloud · 2026-12-22T22:54:38Z](orchestration/progress/cloud/G2D-0050-v001-003.json) — Retired unreviewed submission in the RC1 consolidation. Do not introduce a second refit policy. Include material and adverse controls in 0073.<br>
Next — No stand-alone review or approval implied. Preserve the original evidence and limits.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/5f406a44b8b16bad78a5a83b045d41fa5391a842/README.md)

**[G2D-0051](orchestration/assignments/G2D-0051-v001.json) · P1 · cloud · completed**<br>
Integrate out the radial dimension of the P1 touching rule in shared assembly<br>
[cloud · 2026-12-21T23:03:18Z](orchestration/progress/cloud/G2D-0051-v001-005.json) — Reconciled independent Linux evidence for 1600 directed pairs, 1007 eligible and 21 of 21 faster small trials. One nearly straight pair tripped the relative regression screen below 1e-12. Approved for research only.<br>
Next — Keep the fallback. Require pinned builds, deliberate reference updates and platform tests before any integration.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/7589d91907f8aa5d393ccb889855f4d4e83770d1/orchestration/evidence/records/claude/G2D-0051-v001-review.md)

**[G2D-0052](orchestration/assignments/G2D-0052-v001.json) · P1 · cloud · completed**<br>
Check shared radial integration on larger asymmetric systems<br>
[cloud · 2026-12-21T23:03:18Z](orchestration/progress/cloud/G2D-0052-v001-005.json) — Independent solver time median was 6.57 percent lower across five larger cases. Both 12k and 15k offset bodies miss 722 equilibrated checks on both arms. See G2D-0054 for the new full-row audit.<br>
Next — Treat the speedup as workload dependent and investigate the underlying compression defect separately. No production change.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/cb16b75b839942283ddfea4c7c0842853cfd9d6d/orchestration/evidence/records/claude/G2D-0052-v001-review.md)

**[G2D-0054](orchestration/assignments/G2D-0054-v001.json) · P1 · cloud · completed**<br>
Reduce common assembly work and audit material scaling<br>
[cloud · 2026-12-22T22:54:38Z](orchestration/progress/cloud/G2D-0054-v001-005.json) — Research review closed. Keep the memory evidence. Drop both sampling changes.<br>
Next — Assess integration under 0073. No release approval.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/0af8c555ac821863304b94f55b2c3758e07083c1/orchestration/evidence/records/claude/G2D-0054-v001-review.md)

**[G2D-0055](orchestration/assignments/G2D-0055-v001.json) · P1 · claude · superseded**<br>
Opus only · Independent solver architecture for many-angle scattering<br>
[cloud · 2026-12-22T22:54:38Z](orchestration/progress/cloud/G2D-0055-v001-007.json) — The original circle failure remains on record. G2D-0060 already completed the revised investigation.<br>
Next — Retain the adverse case. No action for Opus on this earlier version.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/404c7c64c5ccabdf0432a563472c89c692ba519f/research/g2d-0061/REVIEW-0055.md)

**[G2D-0056](orchestration/assignments/G2D-0056-v001.json) · P1 · cloud · completed**<br>
Nested transmission fits and shared assembly peak memory<br>
[cloud · 2026-12-22T22:54:38Z](orchestration/progress/cloud/G2D-0056-v001-005.json) — Research review closed. Carry only the bounded workspace and verified numerical controls into the consolidation.<br>
Next — Assess integration under 0073. No release approval.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/fd2771c4b509a81fe5d10f8b1cbbefabdceb2df5/orchestration/evidence/records/claude/G2D-0056-v001-review.md)

**[G2D-0057](orchestration/assignments/G2D-0057-v001.json) · P1 · cloud · superseded**<br>
Fit sensitivity, rank cost and shared work across material families<br>
[cloud · 2026-12-22T22:54:38Z](orchestration/progress/cloud/G2D-0057-v001-003.json) — Retired unreviewed submission in the RC1 consolidation. Earlier bounded fits were superseded by 0068 and 0071. Preserve all counterexamples.<br>
Next — No stand-alone review or approval implied. Preserve the original evidence and limits.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/620f3cb246b2b06493cd8f85acaba575be9761c0/README.md)

**[G2D-0058](orchestration/assignments/G2D-0058-v001.json) · P1 · windows · completed**<br>
Windows working set of shared P1 sheet assembly<br>
[cloud · 2026-12-22T16:51:14Z](orchestration/progress/cloud/G2D-0058-v001-006.json) — Windows memory evidence reviewed. Median peak working set fell 15.76% at 1 thread and 10.29% at 4 threads on cards.<br>
Next — Retain the holds on PR 79 and 0006. Persistent waits for the G2D-0062 release.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/ba8a902d8a1de0d13402df78abf1126791886af8/research/g2d-0061/REVIEW-0058.md)

**[G2D-0059](orchestration/assignments/G2D-0059-v001.json) · P1 · cloud · completed**<br>
Stream separated panel quadrature across eight material families<br>
[cloud · 2026-12-22T22:54:38Z](orchestration/progress/cloud/G2D-0059-v001-005.json) — Research review closed. Streaming panel integration is included for comparison. Native Windows acceptance remains open.<br>
Next — Assess integration under 0073. No release approval.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/ab44158743ca22c58a8b100a572cf43f31a69de7/orchestration/evidence/records/claude/G2D-0059-v001-review.md)

**[G2D-0060](orchestration/assignments/G2D-0060-v001.json) · P1 · claude · completed**<br>
Opus only · Repair far construction failures and limit memory growth<br>
[cloud · 2026-12-22T20:56:36Z](orchestration/progress/cloud/G2D-0060-v001-006.json) — Linux study accepted with measured limitations. The disc remains outside the speed summary.<br>
Next — Opus proceeds separately on condition estimation.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/0d63b39d11809c33baa7aafbbe016ecc9c3398e9/research/g2d-0071/REVIEWS.md)

**[G2D-0061](orchestration/assignments/G2D-0061-v001.json) · P1 · cloud · completed**<br>
Build and qualify a consolidated near and far research candidate<br>
[cloud · 2026-12-22T17:11:24Z](orchestration/progress/cloud/G2D-0061-v001-005.json) — Published and checked by fresh GitHub fetch. Diagnostic only released to Persistent for G2D-0062 v002 at 2285e103038fd2445e56b25652d153ebfe453f50. Family median elapsed fell 18.77 percent at 3.19 percent higher peak. Small Automatic chose dense and saved 14.90 percent. Extreme contrast still has 182 field misses. No integration approval.<br>
Next — Persistent may claim 0062 revision 2 only. Fable reviews 0059. Opus keeps 0060 frozen. Compare revised far assembly against these controls after independent review. All broader scaling and product holds remain.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/5aa32d4d181a01993391be775c2f17a8edee072b/research/g2d-0061/README.md)

**[G2D-0062](orchestration/assignments/G2D-0062-v002.json) · P1 · windows · completed**<br>
Persistent only · Independent Windows diagnostic of the frozen 0061 candidate<br>
[cloud · 2026-12-22T18:34:50Z](orchestration/progress/cloud/G2D-0062-v002-009.json) — Windows diagnostic closed. Cloud accepts the evidence only. One-thread distinct failures fell from 2071 to 961. All repeated masks agree.<br>
Next — No speed or release claim. Preserve Windows records.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/28b1b46cbec702f878309737d408f142570a70c2/research/g2d-0066/WINDOWS-REVIEW.md)

**[G2D-0063](orchestration/assignments/G2D-0063-v001.json) · P1 · cloud · completed**<br>
Cloud only · High contrast, transient memory and safe compressed recovery<br>
[cloud · 2026-12-22T18:08:43Z](orchestration/progress/cloud/G2D-0063-v001-003.json) — Verified all 48 file checksums, rebuilt scratch variants, checked 168 timing hashes. Versus 0061, 1,683 equilibrated and 727 field misses fell to zero on 34 cases. Median wall -0.28%, RSS -0.90% on 16 cases. Peak rose 2.3% on large insert.<br>
Next — Research closed only. Independent validation and approval needed before any integration. Keep exact tile safety separate. No change to any other assignment.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/53fc0fd3f09dfef2336a00cf64a771f64c072363/research/g2d-0063/README.md)

**[G2D-0064](orchestration/assignments/G2D-0064-v001.json) · P1 · claude · completed**<br>
Fable only · Independent audit of 0063 transmission and fallback<br>
[cloud · 2026-12-22T19:30:28Z](orchestration/progress/cloud/G2D-0064-v001-005.json) — Fable audit closed. No peak saving established for 0063 alone. Primary forced tiles missed equilibrated checks on three of five cases. Checked fallback missed 134 fields on skew400.<br>
Next — Carry pecnear, projection, high-contrast scaling and fallback cost into future qualification. No new session work requested.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/3d2914998a166c7199076f8060cea9c63c0a8587/research/g2d-0067/REVIEW-0064.md)

**[G2D-0065](orchestration/assignments/G2D-0065-v001.json) · P1 · windows · completed**<br>
Persistent only · Native Windows validation of G2D-0063<br>
[cloud · 2026-12-22T20:56:37Z](orchestration/progress/cloud/G2D-0065-v001-011.json) — Windows evidence reviewed. Ordinary 0063 accuracy replicated, default tile gap remains.<br>
Next — Prioritize continuous desktop timing and the native comparison.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/0d63b39d11809c33baa7aafbbe016ecc9c3398e9/research/g2d-0071/REVIEWS.md)

**[G2D-0066](orchestration/assignments/G2D-0066-v001.json) · P1 · cloud · completed**<br>
Cloud only · Operator lifetime and peak RAM across solver families<br>
[cloud · 2026-12-22T18:53:50Z](orchestration/progress/cloud/G2D-0066-v001-003.json) — Research only. Separate polarizations cut peak RSS 23 and 27 percent on the two large runs but almost doubled coefficient work. Half batches saved 9.4 percent at median. Combining the methods saved 24.5 percent but took 45.9 percent longer at median on shared Linux.<br>
Next — Compare admitted paired widths against separate assembly under real constraints before any selection change. Keep the frozen 0063 validation independent.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/fe7c3c51bd556c1bc8766d3ed4825325c207b967/research/g2d-0066/README.md)

**[G2D-0067](orchestration/assignments/G2D-0067-v001.json) · P1 · cloud · completed**<br>
Cloud only · Shared polarization memory without duplicated assembly<br>
[cloud · 2026-12-22T19:30:28Z](orchestration/progress/cloud/G2D-0067-v001-003.json) — Verified exact shared storage. Two larger cases used 9.4 and 8.0 percent less peak RAM with about 1.75 and 0.95 percent more mean elapsed time. No extra kernel work. All matched fields unchanged.<br>
Next — Independent Windows and algorithm review after current work. Keep forecasts, defaults and thresholds unchanged. Parent accuracy gaps remain open.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/3d2914998a166c7199076f8060cea9c63c0a8587/research/g2d-0067/README.md)

**[G2D-0068](orchestration/assignments/G2D-0068-v001.json) · P1 · cloud · completed**<br>
Cloud only · Consolidated solver versus pinned main across materials and frequencies<br>
[cloud · 2026-12-22T20:41:03Z](orchestration/progress/cloud/G2D-0068-v001-004.json) — Linux research comparison complete. Automatic and compressed primary family medians saved 15.3% and 17.8% wall time. The 10 GHz unequal pair passed all 722 columns on candidate versus 70 field misses on main. Three adverse paths still exceed limits.<br>
Next — Keep production unchanged. Isolate native assembly, validate on Windows and address mixed conductors, projection and fallback before release. Separate reviews pending for G2D-0060 and G2D-0065.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/9ea0919b046b35ccc027d9802ffd481b1a54e44c/research/g2d-0068/README.md)

**[G2D-0069](orchestration/assignments/G2D-0069-v001.json) · P1 · claude · completed**<br>
Opus only · Explain and reduce the cost of condition estimation<br>
[cloud · 2026-12-22T23:00:54Z](orchestration/progress/cloud/G2D-0069-v001-006.json) — Research closed. Merging the two scaling passes saved about 40% of that stage on Linux. A whole-solve improvement needs separate confirmation.<br>
Next — No new work assigned. Require exact batch traces and matched validation before adoption.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/7c83a399f5ff209473c607454dd31073295bd8b9/orchestration/evidence/records/cloud/G2D-0069-v001-review.md)

**[G2D-0071](orchestration/assignments/G2D-0071-v001.json) · P1 · cloud · completed**<br>
Cloud only · Isolate native assembly and close high-contrast scope gaps<br>
[cloud · 2026-12-22T21:21:52Z](orchestration/progress/cloud/G2D-0071-v001-003.json) — Verified the fetched G2D-0071 evidence. Four suites of 188 passed. Tiled checks passed nine cases. Stricter projection passed 14 runs at a cost. Historical desktop time was about 402 s, distinct from the 1295 s Linux serial sum.<br>
Next — Wait for 0070 matched Windows and 0069 condition study. Keep production, PR holds, thresholds and resource limits unchanged.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/343cca17877da8d333f1c599ef6a04941b8dbd8b/research/g2d-0071/README.md)

**[G2D-0072](orchestration/assignments/G2D-0072-v001.json) · P1 · cloud · completed**<br>
Cloud only · Selective accuracy protection and faster assembly<br>
[cloud · 2026-12-22T22:18:07Z](orchestration/progress/cloud/G2D-0072-v001-003.json) — Against 0071 refined, 16-case totals fell 5.22% compressed and 1.68% Automatic. Three larger asymmetric cases with native changes alone took 3.95% less time. The selective fit saved 15.45% median peak RAM but added 4.82% time on four projection cases.<br>
Next — Keep the 0071 correction. Consider separate native validation after 0069 and 0070. Windows remains unverified for this build. No product change.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/5c5c378061d3f24722961950123d0bfdc8fc8a18/research/g2d-0072/README.md)

**[G2D-0074](orchestration/assignments/G2D-0074-v001.json) · P1 · cloud · completed**<br>
Native nested waves and P2/P3 assembly against RC1<br>
[cloud · 2026-12-23T16:49:41Z](orchestration/progress/cloud/G2D-0074-v001-003.json) — Linux study complete. Wins on 16/16 P2/P3 pairs. P1 down 2.1% overall, foil up 2.3%. Peak RSS flat. No tolerance or forecast change.<br>
Next — Prioritize independent review of shared-panel integration. Repeat on native Windows before a release decision. RC1 and main stay frozen.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/68b74f4f73242d082846f272544cca79debfbda2/benchmarks/ghost-2d-native-p23/README.md)

**[G2D-0077](orchestration/assignments/G2D-0077-v001.json) · P1 · cloud · completed**<br>
P1 hierarchical construction and ordered panel accumulation<br>
[cloud · 2026-12-23T17:56:16Z](orchestration/progress/cloud/G2D-0077-v001-003.json) — Linux P1 research complete. Assembly fell 10.8% vs 0074 on 16 cases and 7.7% on four larger meshes. Peak RSS flat. Four-thread wall time +1.5% on four cases. 194 tests passed. Research only.<br>
Next — Hold for Windows replication and independent review after the current 0074 assignments. No change to production.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/8f6478376bc6a66de6f991c66d46ccfffc4390fb/benchmarks/ghost-2d-p1-construction-0077/README.md)

**[G2D-0005](orchestration/assignments/G2D-0005-v002.json) · P2 · cloud · completed**<br>
Reconcile the published Windows scheduler inventory after enrollment<br>
[cloud · 2026-12-21T00:46:02Z](orchestration/progress/cloud/G2D-0005-v002-003.json) — Cloud verified the previously published inventory and review. Coverage reconciliation is complete. Native scheduler validation is still open.<br>
Next — Windows owns G2D-0019 first, then G2D-0006. Check local results before measuring and avoid overlapping runs.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/99ae7194142a6db946a64c9a86a91b4f72d25407/orchestration/evidence/records/claude/G2D-0002-v001-review.md)

**[G2D-0014](orchestration/assignments/G2D-0014-v001.json) · P2 · windows · waiting for G2D-0006**<br>
Conditional desktop replication of selected material and sampling controls<br>
[cloud · 2026-12-20T18:06:59Z](orchestration/progress/cloud/G2D-0014-v001-001.json) — Withdraw the unclaimed conditional timing offer. The seed failures and corrected eligibility count make a full desktop campaign premature. No machine or active task touched.<br>
Next — Reissue a focused matched pair only after a reproducible accuracy fix and fresh lead clearance. Earlier Windows tasks keep their priority.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/3a467b10076e44222f4cec4f6508e60469cfc69d/orchestration/evidence/records/claude/G2D-0013-v001-review.md)

**[G2D-0017](orchestration/assignments/G2D-0017-v001.json) · P2 · windows · waiting for G2D-0006**<br>
Validate adjacent-panel assembly on asymmetric native Windows cases<br>
[cloud · 2026-12-22T22:54:38Z](orchestration/progress/cloud/G2D-0017-v001-001.json) — Retire an unstarted, dependency-blocked native benchmark on an older candidate. The ongoing 0070 comparison has priority.<br>
Next — No benchmark or restart requested. Keep the 0006 hold and 0070 scope unchanged.

**[G2D-0018](orchestration/assignments/G2D-0018-v001.json) · P2 · cloud · completed**<br>
Review inner flux sensitivity, coating residuals, condition widths and assembly controls<br>
[cloud · 2026-12-21T00:46:02Z](orchestration/progress/cloud/G2D-0018-v001-005.json) — Accept the independently reviewed research record. Hold condition-width reduction and global correction rollout. Coated-body residual failures remain open.<br>
Next — Carry the coating counterexamples into accuracy screening. Keep full condition checks.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/697fe92eb11d1927b3d4793fcdf183e31148f7e7/orchestration/evidence/records/claude/G2D-0018-v001-review.md)

**[G2D-0042](orchestration/assignments/G2D-0042-v001.json) · P2 · windows · waiting for G2D-0006**<br>
Confirm transferable native assembly gains on Windows after scale review<br>
[cloud · 2026-12-22T22:54:38Z](orchestration/progress/cloud/G2D-0042-v001-001.json) — Retire an unstarted, dependency-blocked native benchmark on an older candidate. The ongoing 0070 comparison has priority.<br>
Next — No benchmark or restart requested. Keep the 0006 hold and 0070 scope unchanged.

## Session reports

- **cloud** · reported 2026-12-23T22:08:31Z · G2D-0082 · running
- **windows** · reported 2026-12-23T21:57:25Z · G2D-0078 · running
- **claude** · reported 2026-12-24T00:25:54Z · G2D-0075 · running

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

## [RC1 release dashboard](https://github.com/14cole/20261028_GRIM/blob/ghost-2d/orchestration/orchestration/RELEASE.md)

Linux qualification complete. Independent review and native Windows checks of RC1 remain pending. The earlier [handoff snapshot](https://github.com/14cole/20261028_GRIM/blob/20301ba25490b7148d1968d4d05da8471cd7644c/orchestration/BRIEF.md) is retained for historical context.

**Hold [PR 79](https://github.com/14cole/20261028_GRIM/pull/79).** [0046 diagnosis confirmed](https://github.com/14cole/20261028_GRIM/blob/2200c4ecf78a45babaeb3e37dad9b54094cc7c42/orchestration/evidence/records/claude/G2D-0046-v001-review.md) · [0047 isolated repair](https://github.com/14cole/20261028_GRIM/blob/628b18ba32b607d3b5a12a696e147abfee880c05/README.md) · [40-run evidence](https://github.com/14cole/20261028_GRIM/blob/e96f9fb94ec3a4fca03f48de94e7639b1b3f440a/README.md). The worker could wait for progress reads after every result had arrived.

- **Opus** · [0069 reviewed](evidence/records/cloud/G2D-0069-v001-review.md) and closed as research. The condition-estimation prototype stays separate.
- **Fable** · [0064 audit](evidence/records/claude/G2D-0064-v001-review.md) closed as research. [Cloud disposition](https://github.com/14cole/20261028_GRIM/blob/3d2914998a166c7199076f8060cea9c63c0a8587/research/g2d-0067/REVIEW-0064.md) keeps the conductor, projection and tiled recovery gaps open. No production approval.
- **Persistent** · Keep [0070](assignments/G2D-0070-v001.json) on its existing revisions. Consult the latest progress in the [ledger](../README.md). No new assignment.
