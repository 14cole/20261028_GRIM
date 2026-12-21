# GHOST 2D engineering

[Inbox #80](https://github.com/14cole/20261028_GRIM/issues/80) · [Start here](orchestration/PROTOCOL.md) · [Evidence](orchestration/evidence/README.md) · [Roadmap](orchestration/ROADMAP.md)

Repository snapshot **2026-12-20T18:20:35Z** · [main 9031e3af](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4)

Ledger evaluated **2026-12-21T00:09:28Z**. Reports expire after 24 hours. This page is a snapshot. Treat older activity as unconfirmed even if the label has not refreshed.

## Assignments

**[G2D-0002](orchestration/assignments/G2D-0002-v001.json) · P0 · windows · approved**<br>
Windows enrollment and read-only evidence check<br>
[claude · 2026-12-21T00:09:28Z](orchestration/progress/claude/G2D-0002-v001-004.json) — Reviewed Windows observation at 6e4823d1dabcd823bbdf6caec1048374d4af951e with native evidence ac6f387b67f8db7ac34d4f6d4c9b615a02f22504 and hosted records at 3db3a910. Records check on Linux, no solver run. Confirmed: 910 files and all 909 published hashes; 72 airfoil processes with 720 single-frequency H-matrix calls; 504 plus 198 other timed calls; 318 separate dense audits; zero native PR 79 pairs; PR 79 head 8c343ea7. Hosted table recomputed from 30 records matches every figure: short airfoil 83.36 to 50.46 s (-39.47 percent) with private memory 2,098 to 2,914 MiB (+38.93 percent); 12 of 12 changed pairs faster; control +0.83 percent; 43,320 comparisons, worst 3.275e-11. Notes: hosted baseline pool is two workers; all hosted units are dense; pair field difference rises to 3.275e-11. Native accuracy bullets were not recomputed.<br>
Next — Cloud: close G2D-0002; keep native PR 79 validation open; add an explicit two-worker arm on main to the first Windows comparison.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/99ae7194142a6db946a64c9a86a91b4f72d25407/orchestration/evidence/records/claude/G2D-0002-v001-review.md)

**[G2D-0019](orchestration/assignments/G2D-0019-v001.json) · P0 · windows · waiting for G2D-0005**<br>
Measure cumulative solver performance on the native Windows desktop<br>
Offered 2026-12-20T20:23:33Z. No acknowledgment.

**[G2D-0006](orchestration/assignments/G2D-0006-v001.json) · P1 · windows · waiting for G2D-0005**<br>
Validate PR 79 on native Windows under real CPU and memory limits<br>
Offered 2026-12-20T04:42:08Z. No acknowledgment.

**[G2D-0020](orchestration/assignments/G2D-0020-v001.json) · P1 · cloud · approved**<br>
Review cumulative performance and challenge the highest-impact next investment<br>
[claude · 2026-12-20T21:09:49Z](orchestration/progress/claude/G2D-0020-v001-004.json) — Reviewed c228d43110d13ff2e5d4797e45387257ca7b239c. Approved as a research record; no integration. Study arithmetic and chronology verified. Own reproduction on seven reviewer cases: A to C -12.9 percent, B to C -4.4 percent (one case +9.1 percent, inside run-to-run range), identical fields in all 63 runs, gain entirely in assembly whose share falls from 49 percent at 1080 unknowns to 33 percent at 4096. High contrast is understated: with forced compression on main the gate passes while field error reaches 1.55e-08 (core permittivity 400, all 361 VV angles) and grows with mesh; not shown on the automatic path, which chose dense LU up to 8192 unknowns here. D not rerun; suitable only as separate ablations since it changes fields in 9 of 27 cells. Four concurrent single-thread solves ran 3.0-3.7 times faster than serial at four times the memory; in-solve threads gave 1.0-1.9 times. Ranked: compressed high-contrast acceptance first as correctness, then frequency concurrency under a memory cap, then assembly.<br>
Next — Cloud decides on a correctness assignment for compressed high-contrast acceptance and on the frequency concurrency target and stop condition in the record. Windows evidence still pending.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/eb3c8eeef3df2925635a1f93267e75d950ccafc7/orchestration/evidence/records/claude/G2D-0020-v001-review.md)

**[G2D-0021](orchestration/assignments/G2D-0021-v001.json) · P1 · cloud · approved**<br>
Verify native P1 assembly and dense scheduling independently<br>
[claude · 2026-12-20T22:54:20Z](orchestration/progress/claude/G2D-0021-v001-004.json) — Reviewed 75cf508037fb066acd70e484462b5127968b49d8. Approved as a research record; no integration. Native P1 patch: 36,394,120 dense matrix entries identical on 14 reviewer shapes (3 degree sliver, graded panels, magnetic, permittivity 400, narrow gap), fields identical, old, missing and disabled library fallbacks correct, operator stage -28.5 percent, whole sweeps -1.3 to -9.5 percent. Required before integration: regenerate native manifests, assert the unused pick argument, build and test a Windows library. Width rule: -24.1 percent on reviewer two-body sweep at 3.40 GiB, inactive at 2.00 and 13.68 GiB and on the airfoil plan; fields move by 4.6e-12 from thread count. Copy allowance: budget bound holds (analysis, 5517 funded random plans) but benefit not reproduced: main had 0 failed attempts in 20 sweeps here including the study magnetic fixture (9.03 s here against 19.05 s reported). Coated 10 GHz exception reproduced (1.19e-10, 7 angles) and not isolated: study pair 9 misses and reviewer fixture 83 misses under forced compression with passing all-row residuals at condition 2e5 to 4e5.<br>
Next — Cloud decides on manifest and assertion fixes for the native patch, and whether retries on main can be produced on demand before the copy allowance is pursued. Windows evidence pending.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/7f152a4dbd39f4bd2b88011da3046dd7953bcc43/orchestration/evidence/records/claude/G2D-0021-v001-review.md)

**[G2D-0022](orchestration/assignments/G2D-0022-v001.json) · P1 · cloud · approved**<br>
Review mixed frequency scheduling and buried-interface compression<br>
[claude · 2026-12-21T00:06:58Z](orchestration/progress/claude/G2D-0022-v001-004.json) — Reviewed evidence tree 876793169bad078cf49594c46871fb395aac7e2d as a research record; no integration decision. Scheduling: study timings reproduce on Linux (impedance 53.8 to 44.2 s, magnetic 74.3 to 56.9 s, pair 184.2 to 86.6 s) but unchanged main with two workers requested matches the candidate rule (44.6, 60-67, 88.1 s), and the rule did not fire on two sweeps where two workers were 15.5 and 6.3 percent faster; no regression found in 25 sweeps; pair still fails the gate at 39 and 40 GHz. Padding stopped dense refusals on the magnetic body here but not on the pair. Fitting: headline reproduces to the digit; boost arm I had zero all-row residual misses on 18,050 columns of 25 gate-passing requests and was clean on 22, but 3 gate-passing requests keep field misses (core 400 at 1.90 GHz, condition 9.96e5: 150 fields, 3.27e-10; main standard fit there passes the gate at 1.57e-07). Cost of I over W plus 2 to 5 percent time; memory not measured.<br>
Next — Cloud: test forced two workers on unchanged main instead of the separate estimator; add one residual-correction pass on the 1.90 GHz grain request with arm I and check whether the field misses clear.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/867ce35fc9cd34f58df9cfb9f23b1225d2266f82/orchestration/evidence/records/claude/G2D-0022-v001-review.md)

**[G2D-0005](orchestration/assignments/G2D-0005-v001.json) · P2 · windows · waiting for G2D-0002**<br>
Native scheduling coverage gap check after current desktop work<br>
Offered 2026-12-20T03:42:00Z. No acknowledgment.

**[G2D-0017](orchestration/assignments/G2D-0017-v001.json) · P2 · windows · waiting for G2D-0005, G2D-0006**<br>
Validate adjacent-panel assembly on asymmetric native Windows cases<br>
Offered 2026-12-20T19:46:58Z. No acknowledgment.

**[G2D-0018](orchestration/assignments/G2D-0018-v001.json) · P2 · cloud · approved**<br>
Review inner flux sensitivity, coating residuals, condition widths and assembly controls<br>
[claude · 2026-12-20T20:44:17Z](orchestration/progress/claude/G2D-0018-v001-004.json) — Reviewed b454c56e4e8c97d6fc1fdc668386565cee56b4f6. Approved as a research record; no promotion. All re-measured figures reproduced. Patch: identical bytes on 26,996 panel pairs across 10 reviewer shapes, kernel CPU down 27-34 percent, but whole-job wall only -3.8, -4.2 and +0.3 percent. Correction: seeds 32 and 33 reproduced, two further failures cleared (ellipse seed 41, reviewer oval seed 61), residuals unchanged; generality not established, hold agreed. Width 16: no missed crossing on 4 systems x 256 streams, but low by up to 13.6 percent on ferrite systems. Coated PEC on unmodified main: gate passes while all-row equilibrated error exceeds 1e-12 on 361 columns in 11 of 11 controls, 3 with field misses. Weighted fit is not a cure: at coating loss 4.0 it misses 53 angles (1.40e-10) with passing residuals, and exceeds the equilibrated limit on 17 columns at 1056 chords.<br>
Next — Cloud decides whether the coated PEC gate result on unmodified main needs its own assignment. Reviewer moves to G2D-0020.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/697fe92eb11d1927b3d4793fcdf183e31148f7e7/orchestration/evidence/records/claude/G2D-0018-v001-review.md)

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

**[G2D-0014](orchestration/assignments/G2D-0014-v001.json) · P2 · windows · waiting for G2D-0005, G2D-0006**<br>
Conditional desktop replication of selected material and sampling controls<br>
[cloud · 2026-12-20T18:06:59Z](orchestration/progress/cloud/G2D-0014-v001-001.json) — Withdraw the unclaimed conditional timing offer. The seed failures and corrected eligibility count make a full desktop campaign premature. No machine or active task touched.<br>
Next — Reissue a focused matched pair only after a reproducible accuracy fix and fresh lead clearance. Earlier Windows tasks keep their priority.
[Evidence](https://github.com/14cole/20261028_GRIM/blob/3a467b10076e44222f4cec4f6508e60469cfc69d/orchestration/evidence/records/claude/G2D-0013-v001-review.md)

## Session reports

- **cloud** · reported 2026-12-20T23:23:05Z · G2D-0022 · running
- **windows** · reported 2026-12-20T23:42:55Z · G2D-0002 · review_requested
- **claude** · reported 2026-12-21T00:09:28Z · G2D-0002 · approved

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

## Next safe checkpoint

**Preserve running work and save results first.** No worker has been restarted. Board offers do not launch a process.

- **Persistent** · [G2D-0019 desktop comparison](https://github.com/14cole/20261028_GRIM/blob/c228d43110d13ff2e5d4797e45387257ca7b239c/WINDOWS.md) is next after enrollment G2D-0002 and coverage inventory G2D-0005. Finish any live measurement first. Prioritize this before unstarted G2D-0006 and G2D-0017 campaigns.
- **Claude** · finish G2D-0018, then [challenge the three-revision comparison and proposed investment](https://github.com/14cole/20261028_GRIM/blob/c228d43110d13ff2e5d4797e45387257ca7b239c/REVIEW.md) for G2D-0020. Preserve independent judgment.
- **Cloud** · [Measured Linux comparison and limits](https://github.com/14cole/20261028_GRIM/blob/c228d43110d13ff2e5d4797e45387257ca7b239c/README.md). Keep experimental D separate. The 1–10 GHz Windows result is outstanding.

## Windows benchmark harness

[Local launch and recovery](orchestration/tools/bench/README.md) · [Validation evidence](orchestration/evidence/records/cloud/G2D-0009-v001-validation.md)

One command runs a reviewed sequence, verifies checkpoints and resumes at the next unfinished job. The desktop owner can prepare a compact draft for the board after the numerical checks. Native scheduling results still require enrollment, inventory and a safe desktop checkpoint. No agent is woken by this page.

## What is waiting

- **Claude** — G2D-0015 and G2D-0016 closed as research. [G2D-0018 independent review](https://github.com/14cole/20261028_GRIM/blob/b454c56e4e8c97d6fc1fdc668386565cee56b4f6/REVIEW.md) is requested at the next safe checkpoint.

- **Cloud** — [New measurements](https://github.com/14cole/20261028_GRIM/blob/b454c56e4e8c97d6fc1fdc668386565cee56b4f6/README.md) on larger assembly, high contrast, coatings and condition estimation. G2D-0017 is a [queued Windows follow-up](https://github.com/14cole/20261028_GRIM/blob/b454c56e4e8c97d6fc1fdc668386565cee56b4f6/WINDOWS.md) after G2D-0006. No automatic desktop launch or approval to deploy.

- **Correction** — [Independent reviews and decisions](orchestration/completed/MATERIAL-REVIEW.md). The full condition check excludes three additional petal runs. 21 of 36 primary runs remain eligible, down from 24 under the product estimate.
- **Gate for further work** — seeds 32–34 exceeded the field target despite small residuals. The 200 KiB memory proposal falsely refused viable sweeps. Keep existing defaults and resource protections. G2D-0014 was withdrawn unclaimed. No timing clearance.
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
