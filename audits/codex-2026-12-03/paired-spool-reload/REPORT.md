# Integrating the Compressed partner reload repair

This review covers the worker memory reports introduced by PR 29 and the separate admission check when a Compressed solve reads the second polarization's saved matrix. Claude's report, fixture and patches are under `audits/claude-2026-12-03/pr29-and-reload/` on `claude/stoic-johnson-3i6k4f` at `f1c13cb`. The preceding investigation of retained allocator pages is under `audits/codex-2026-12-03/issue27-reproduction/rss-followup/` at `b42b5c9`.

**Integration.** PR 29 merged as `b78da1f`. PR 30 merged separately as `5d39208da8635c4390de291b92991aed0ff39937`. The latter's entire Git tree (`317b623c141b878bb357001ad373282a391ab05c`) matches the tested reload candidate `cee12da`. Its only production change is the four lines in `SpooledOperator.load`.

## Worker memory reports

PR 29 merged as `b78da1fb830657bbc7eb55b3f19b343a4c6eec63`. Its Git tree is identical to the tested product `6d1b4e87609bd2c40b3fa4f56027002f77ba0b86`. When a memory exception sends a frequency from a worker back to the parent, the Solve report for a completed sweep lists that frequency, exception class and original message. It also appears after reopening a complete verified run directory and in the combined GRIM export. The information is stored only for affected sweeps. If the parent also fails, there is no completed-sweep summary. Older saved results open normally.

The recorded full regression run passed all 90 GHOST tests on both Linux and Windows with the packaged native libraries. A real worker-pool test compared a clean sweep with one where the worker at 2.45 GHz was made to raise a memory error. The sibling published 2.15 GHz. The parent recomputed only 2.45 GHz. The recovered and exported fields matched the clean fields bit for bit on each host. The independent hosted test records are at `d49f9f7`, in `audits/codex-2026-12-03/worker-memory-telemetry/`.

## Reloading the second polarization

GHOST can assemble both polarized operators in one traversal, keep the first in RAM and save the second one on disk. Before it loads the second, it checks the retained-storage cap and whether there is room for the incoming data. Under glibc, releasing the first matrix can leave its now-unused pages resident. The next check can then reject a matrix the process could actually accommodate. In contrast with issue 27, this can end a single-frequency solve without publishing its two fields.

Claude's real reproducer is a lossy, magnetic dielectric pentagon at 3 GHz, fixed linear basis, 180 monostatic angles per polarization. It uses explicit Compressed and the `verified_cur` far method, which selects the tiled path for this sufficiently large body. With the normal far method the hierarchical builder is usually tried at these sizes. A runtime rejection can select tiles as well. Measurements on these fixtures do not estimate how often users encounter the failure with Automatic.

The checked-in reload implementation still tests the retained-storage cap before reading. The first incremental memory admission and every subsequent per-tile check charge actual resources. File length, checksums, cancellation and cleanup continue to apply. Returning heap pages does not establish that the proposed reload will fit.

### Independent rescore of Claude's archives

Across 18 reload attempts, thirteen published and five refused. At the two headline budgets the literal patch produced exactly the same complex arrays as the well-funded Compressed solve. We checked the ordered 180-angle grid in TE and TM. Peak-normalized maximum errors are per polarization and frequency.

| Unknowns | Budget | Stock | Literal patch | Max difference from serial Dense |
|---:|---:|---|---|---:|
| 5,998 | 1.125 GiB | Reload refused after 68 s | Published in 85 s, peak 0.88 GiB | 6.66e-15 |
| 12,000 | 4.0 GiB | Reload refused after 257 s | Published in 321 s, peak 2.75 GiB | 1.61e-13 |

At 5,998 unknowns and 1.0625 GiB the patched result agreed with funded Compressed to 1.41e-14 of peak. At 1.0 GiB both trees correctly refused earlier while building the inverse. Those controls distinguish reclaiming unused pages from relaxing the true storage limit. The Dense references finished faster with a 9 GiB grant, at measured peaks of 1.31 and 4.65 GiB respectively. Those timings are for the funded reference, not for Dense under the tighter budgets.

We also rescored Claude's three-frequency S-film test of PR 29. The injected 9.5 GHz worker exception appeared once in the live report, the reopened report and the combined file's report. The 9.0 and 10.0 GHz workers saved their own frequencies, and the parent saved 9.5 GHz. The worst affected-versus-clean difference using each frequency's own reference peak was 1.19e-15 TE and 2.32e-15 TM. The two-refusal run listed 9.0 then 10.0 GHz in request order. Claude archived report texts and metadata snapshots. Our earlier hosted validation independently reopened the exported GRIM files themselves.

### Independent complete Linux solve

We ran the normal single-frequency entry point through `run_fresh` using the 5,998-unknown source geometry and the reviewed product, `cee12dacabe85c145a142050e3a20168aa7b3ef7`. Our observation wrappers did no garbage collection and did not change any memory decision.

| Tree and grant | Outcome | Wall time | Peak process RSS |
|---|---|---:|---:|
| Main after PR 29, 1.125 GiB | First polarization finished; second refused at reload (0.535 GiB requested, 0.488 GiB admitted) | 94.47 s | 0.850 GiB |
| Reload candidate, 1.125 GiB | Both polarizations published; all 180 angles in each | 107.29 s | 0.856 GiB |
| Reload candidate, 1.0 GiB | Earlier inverse cap refused before the spool was read | 81.23 s | 0.706 GiB |

The same 557,537,968-byte spool was present on both 1.125 GiB runs. On the candidate, RSS fell from 733,507,584 bytes at entry to 133,165,056 bytes before the first admission. All 256 subsequent tile checks ran. The completed solve agreed with the archived same-mesh Dense reference within 4.46e-15 TE and 6.66e-15 TM of peak, and with funded Compressed within 2.05e-16 TE and 1.18e-16 TM. These were individual timed runs; the baseline overlapped a short test suite. Stock did not publish at this budget, so its time to refusal cannot be used as time to a comparable result. See `pentagon/` for source, controls, error at each polarization's worst angle and reproduction commands.

**Post-merge check.** We exported the shipped native libraries and Python sources from `5d39208`, then reran the same 1.125 GiB solve in a fresh Linux process. It published all 360 complex samples in 120.78 s at a peak of 0.858 GiB. Every sample was bit-identical to the independently measured release candidate. `pentagon/merged-main.json` contains the measurements and reference comparisons.

### Deployment checks

All 93 GHOST tests passed on both Windows and Linux with the packaged native libraries at the product commit that was merged. On Windows both stock and candidate completed the 5,998-unknown pentagon at 1.125 GiB. The 360 complex samples were bit-identical between the two versions; the maximum difference from fresh Windows Dense was 6.98e-15 of peak. The Windows allocator helper performed no collection or trim. Both versions enforced the same 726,799,232-byte cap and all 257 reload admissions. This result establishes compatibility on that Windows host. The false refusal was observed on Linux.

On the default far method for a small explicitly Compressed Linux material job (384 unknowns), eight fresh runs did reach the paired reload. Full-job medians were 0.8915 s on stock and 0.8885 s on the candidate. The candidate spent a measured 14–15 ms in the heap-release helper per job. All fields matched. The medians were inside run variation, so the experiment does not resolve a small end-to-end cost or improvement. Native logs, field scores and reproduction steps are in `ci/`, with raw artifacts under Actions run `47052489334` and the report at `58d5053`. No macOS or physical 32 GiB desktop was used in this study.

### Multi-region control

A different 10 GHz geometry with two dielectric-coated PEC cores had 2,784 P1 panels and 4,416 unknowns per polarization. We verified in the actual `_regional` route that TE built the pair, TM loaded its on-disk operator and all 257 live admissions ran for the 256 tiles. With a 9 GiB grant both stock and the candidate published: 22.86 s and 23.13 s, respectively, with bit-identical fields. Stock and candidate both refused earlier in TE at 1.453125 and 1.50 GiB.

At the targeted 1.71875 GiB grant, the first TM admission allowed 0.55972 GiB for a 0.29059 GiB spool (1.93 times its size). Both versions published. The candidate reduced RSS from 457,674,752 to 151,937,024 bytes before admission; the modeled process and geometry allowance still governed the decision. Stock and candidate took 25.56 and 25.74 s and peaked at 1.011 and 0.897 GiB. Maximum differences versus fresh same-mesh Dense were 9.59e-13 TE and 1.10e-13 TM. On a second host at 1.71875 GiB we also compared the two builds directly. All 360 complex values were identical. The timings in the two pairs show no consistent speed change. This exercises the shared repair on a multi-region solve. We observed no additional frequency recovered at this setting.

## Polynomial spool investigation

The opt-in P2/P3 assembly (`GHOST_POLYNOMIAL_PAIR=auto`) can also release a matrix to disk and reload it. A complete certified run on the shipped PEC-backed dielectric coating at 8 GHz reached that code twice. The TE and TM cubic spools each held 4,460,544 bytes at 528 unknowns. The computed fields agreed bit for bit across all five tested configurations, including independent assembly and a 0.65 GiB grant just above the 0.64664 GiB joint-plan threshold. At 0.64 GiB GHOST selected independent assembly and certified the result.

That experiment exposed a distinct accounting error. When the previously loaded TM operator is spooled a second time for cubic reuse, the ledger continues to count its 4,460,544 bytes of on-disk coefficients as resident. The polynomial loader then requests space to read them again. In a controlled 256 MiB spool test under a 600 MiB grant, the actual loader refused because of that double charge even after the heap was trimmed. Charging the actual resident coefficients let all 4,096 tiles pass their normal admission and integrity checks. By contrast, stock already restored the ordinary standalone polynomial spool at 412 MiB in the matched experiment.

The research-only `poly/resident-accounting.patch` makes the loaded partner report resident bytes the same way the base operator does when it has been spooled again. We applied it independently to the exact PR 30 product in a disposable export. A small real-file lifecycle test changed from 17 incorrect measurements out of 18 to zero; the maximum erroneous charge before the patch was 65,536 bytes. This is a candidate for separate review. It is not part of PR 30. We did not establish a lost end-to-end geometry solve from this second bug. The supplied `poly/` tests and results reproduce both the ownership defect and the completed geometry controls.

## Reproduction and evidence

- `claude-rescore/` contains the independent field scorer and per-run results for Claude's archive. Its inputs are pinned to the review commit above.
- `pentagon/README.md` gives the commands to export both product trees, recover the exact geometry and references, run the same-budget tests and rescore saved fields. To replay the post-merge test, export `5d39208da8635c4390de291b92991aed0ff39937` for the candidate.
- `ci/REPORT.md` describes the native Linux and Windows checks and the matched small-solve timing study.
- `regional/` contains the independent two-shell geometry, scripts and same-budget and funded measurements. `poly/README.md` gives the polynomial controls and instructions for checking the proposed ownership correction separately.
