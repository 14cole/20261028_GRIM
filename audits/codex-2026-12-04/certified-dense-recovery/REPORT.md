# Dense recovery after a certified Automatic stall

**Decision.** Accept the per-mesh Dense recovery in PR #31 at `1f64447`. Keep regrouping in research. On the final 5.25 GiB tilted-strip case both Linux and Windows certified the same fields as funded Dense to within 1.83e-14 of peak. The final 4.00 GiB test caught a newly admitted allocation that previously overshot the grant. An ordinary Dense path on main still needs an earlier allocation check.

Product baseline `5d39208`. The triggering problem occurs before the hierarchical Compressed factor can finish estimating the condition of the system. The requested angles and the mesh can still be usable. Automatic normally prefers backends that fit with 20% headroom. When Compressed was the sole candidate inside that margin, earlier releases could abandon the mesh even though Dense on that mesh fit the full grant. After a restart, the larger mesh could put Dense beyond reach.

The candidate releases the failed factor, prices the current mesh under the live resource policy, and gives Dense one attempt if admitted. It carries the residual storage and angle-batch plan into execution. A single-frequency solve operating under a worker reservation or batch selection keeps that reservation. The change adds diagnostics to the existing solver. There is no new backend or user setting.

## Independent rescore of Claude's records

I recomputed the following comparisons from the stored complex fields. Each comparison covers both polarizations at all 180 requested monostatic angles.

| Certified job at 6 GiB | Baseline failure | Research recovery | Peak process-tree RSS | Final cubic unknowns |
|---|---:|---:|---:|---:|
| Pentagon, 500 GHz | 719 s | 628 s | 5.378 GiB | 14,568 |
| Strip rotated +30°, 382 GHz | 492 s | 453 s | 5.009 GiB | 14,556 |
| Unrotated strip, 382 GHz | 712 s | 421 s | 4.967 GiB | 14,556 |

All 1,080 recovered values equal the funded same-mesh reference byte for byte. Its final field came from Dense. Matching the reference checks backend equivalence on this discretization. The separate mesh certificate passed in all three jobs. The untilted strip needed Dense only on P3. Two previously successful jobs kept all 720 complex values; two condition refusals retained their full error messages. The first published regrouping run remains numerically valid, but a repeat on the same host stalled after the same 30° change on the 20,079-unknown mesh.

Claude's external high-water marks cover the complete job. Subtracting the P3 Dense forecast yields 0.485, 0.121 and 0.080 GiB across the three jobs. Those differences cannot by themselves establish which phase needs additional RAM. The pre-allocation-check measurements below compare externally sampled high-water marks with the active mesh and backend.


## Linux boundary results before the allocation correction

The tilted strip used the same fixed input for every grant. The backend policy was certified Automatic. Each run started in a separate process. The grant is a solve budget, and the trace samples the process tree independently of the forecasting code. A row that was already admitted through the original ranking is counted as a control.

| Geometry and grant | Outcome | P3 fields vs funded same-mesh Dense, max of TE/TM | Whole-job peak RSS | Wall |
|---|---|---:|---:|---:|
| Pentagon, 5.59 GiB | Certified after P2 and P3 retries | 9.8e-17 | 5.225 GiB | 729 s |
| Tilted strip, 4.825 GiB | Refused | — | 4.455 GiB | 514 s |
| Tilted strip, 4.95 GiB | Refused | — | 5.283 GiB | 1155 s |
| Tilted strip, 5.25 GiB | Certified after Dense repricing | 3e-14 | 4.865 GiB | 357 s |
| Tilted strip, 6 GiB | Certified after Dense repricing | 3e-15 | 4.912 GiB | 464 s |

The 4.95 GiB result is an important exception. The initial request already admitted both backends and the complete failure tree has zero new Dense-recovery admissions. Two original-family P3 TE Dense attempts reached 5.112 and 5.283 GiB before the live residual-spool check. The external and kernel high-water marks both put the maximum at 5.283 GiB, 0.333 GiB above the grant. The earlier 4.95 GiB control on a different runner certified at 4.803 GiB. The new recovery was inactive on the overshooting attempts. This shows that an ordinary Dense job can have allocated the system matrix before the existing spool guard gets to refuse. RSS growth is consistent with materializing a full matrix; these interval samples do not identify individual allocations.

For the 5.59 GiB pentagon, P2 was forecast at 3.663 GiB and reached 4.124 GiB. P3 was forecast at 4.893 GiB and reached 5.225 GiB. This time the samples identify Dense as the source of those high-water marks. The cubic retry stayed 0.365 GiB below the grant. On the tilted strip with 5.25 GiB the P2 forecast was 3.659 GiB and actual P2 usage was 4.148 GiB. Cubic memory on the same job was 4.865 GiB against a 4.887 GiB forecast.

At 4.825 GiB both quadratic meshes could be recovered, but neither cubic Dense mesh fit. The corrected run refused at 514 s compared with the earlier refusal at 151 s. These are single runs. Hardware varied across hosted jobs, so timing differences between hosts cannot be attributed solely to the code.

An additional public-entry challenge at 4.13 GiB exercised the live safeguards. With explicit in-memory residual storage, P2 was forecast at 3.659 GiB; the live LU guard refused the second matrix copy. The peak was 2.646 GiB. With automatic residual storage, the original P2 used disk, the original P3 was declined, and the finer P2 stopped at its disk workspace check. Peak tree RSS was 4.112 GiB, about 18.5 MiB below the grant. Neither run published a field. The small margin applies to this single host run.


## Allocation finding and release condition

The first production candidate passed its unit tests and certified the positive cases, but a newly admitted Dense attempt on the finer P2 strip exposed an allocation error. At a 4.00 GiB grant its forecast was 3.86068 GiB. Tree RSS reached 4.18906 GiB before the residual-spool admission check could refuse. No field was published. External and kernel measurements agreed within 0.0005 GiB. This case actually used the new code and blocked promotion of that candidate. The 4.95 GiB counterexample above used the older, already admitted Dense ordering. Both ran through the public entry point.

The proposed correction checks the size of each new regional Dense matrix immediately before allocating it during this recovery. It measures the memory owned by the request and the live OS physical/commit allowance, with a second measurement after releasing reclaimable heap pages if the first check declines. A previously allocated destination is reused without a second charge. When only one polarization's matrix fits, an optional paired assembly can use the single-matrix path.

A broader version charged the entire interpreter's RSS against the current frequency. In a controlled test the serial runner had already reduced the allowance to account for prior results. Charging those results again could refuse a 0.30 GiB allocation that fit the original 2.30 GiB grant. A concurrent request in the same interpreter can cause the same double charge. This is why the tested release candidate uses the request's ownership and its already priced process baseline.

We then ran stock `5d39208` and the pre-guard candidate on the same Intel Xeon Linux VM at 4.95 GiB, with fresh processes and no injected load. Both exceeded the grant before their first ordinary P3 spool check. Stock reached 4.95636 GiB and the candidate reached 5.14091 GiB. The original P3 Dense phase entered at 1.79904 and 1.98461 GiB, respectively. One 14,556-square complex128 matrix is 3.15722 GiB. Both measurements are consistent with adding that matrix to the resident process. Neither invoked the new Dense repricing code. These targeted runs stopped at the first real spool check, so they have no fields. The regional guard on the new recovery intentionally leaves this existing ordinary route to a separate correction. [Matched stock and candidate evidence](https://github.com/14cole/20261028_GRIM/blob/70d126e/audits/codex-2026-12-04/cubic-spool-pair/REPORT.md)


## Verification of the release revision

The final product commit is `1f64447`. On the real 4.00 GiB tilted strip, the new check found the proposed regional matrix and current usage would require 4.246 GiB. After the allocator released unused pages, it measured again, charged 3.139 GiB and admitted the finer P2 matrix. External process-tree RSS peaked at **3.627 GiB**, corroborated by the kernel high-water mark. The job ultimately refused the unaffordable cubic/reference mesh, as expected. On the earlier candidate, the same newly repriced P2 allocation had already used **4.189 GiB** before the next check could run.

At 5.25 GiB, the same release revision passed the new allocation check, certified the original 4,852-panel strip on Linux, and agreed with funded Dense to 5.84e-16 TE and 1.83e-14 TM. External peak RSS was **4.986 GiB**, 0.264 GiB below the grant. The job took 580 s including both failed Compressed attempts. The numerical algorithm, angle set and quality targets were the same as the funded reference.

A separate 5.59 GiB pentagon job on the request-owned prototype `92096b3` traced the two actual regional matrix admissions and certified in 702 s with a 5.141 GiB peak. All 360 complex fields were byte-identical to the previous recovery. The final revision gives the common ledger check its own API; the numerical thresholds and regional allocation sites match. This pentagon result belongs to the research commit. The strip measurements above belong to the final PR commit.

The exact release head on native Windows Server 2025 also retried both meshes and certified the same 4,852-panel geometry. The two real allocation checks each admitted the new matrix once. Peak process-tree working set was **3.715 GiB**, with **3.988 GiB** peak private committed memory, under the 5.25 GiB grant. Across all 180 angles, the worst differences against same-mesh Windows Dense were 6.89e-16 TE and 1.63e-15 TM. The solve took 780 s. The baseline refusal took 411 s, so the gain on Windows was a certified answer under budget rather than a shorter wait.

The complete Linux and Windows suites each passed **109 tests** on this exact solver revision. Both macOS native builds and desktop smoke checks passed. The new allocation check is specific to fresh regional matrices on this recovery. The later scratch, LU and workspace checks remain necessary. The negative 4.00 GiB test is a successful resource refusal, not a published field.


## Additional controls and independent review

The public runner matters. An early version passed the isolated controller tests but skipped recovery in the GUI path. The parent sets a numerical limit for each serial frequency, even if the sweep contains only one frequency. The final implementation distinguishes that limit from an outside worker booking, preserves the actual remaining allowance, and does not expand it. A declared-stall two-frequency test kept the reduced allowance after retaining the first result. An externally booked worker took zero unplanned Dense retries. With explicit disk storage, a known-full scratch volume declined before Dense assembly. A writable RAM-backed volume retained its conservative RAM price.

On the initial recovery candidate, the shipped Windows DLLs ran on Windows Server 2025. The baseline lost the +30° strip at 5.25 GiB in 411 s. The product certified it in 659 s, using Dense on the original P2 and P3 meshes. Against a 13 GiB Windows Dense run with the same cubic mesh hash, TE was bit-identical at all 180 angles and TM differed by at most 1.79e-15 of peak. Windows measured 3.679 GiB peak tree working set and 3.967 GiB peak private committed memory in the cubic Dense phase, against a 4.270 GiB forecast. The healthy chevron kept its Compressed P2 and P3 and all 360 complex values. The two Windows times on the strip represent a successful result and a failure.

Two genuine Linux quality refusals reached the original condition estimates. The 18 GHz two-material pentagon rejected a 3.54e6 condition estimate. The 120 GHz coated conductor rejected both meshes (3.37e8 and 3.09e8), then declined its unfunded reference mesh. Neither attempted this Dense recovery or produced fields. Both used the packaged native kernels.

Before the regional allocation check was added, the full suite passed 104 tests on Linux and 104 on Windows. The Windows suite and native recovery jobs ran on `be90297`. The tip `5726e79` pins one test's available-memory input. Both commits have the same solver subtree, Git object `6d7597d7378d4195f544766858cac39010ba8747`. The native build and desktop checks on that revision passed on both macOS architectures. The full low-memory recovery benchmarks ran on Linux and Windows. The 32 GB physical workstation remains untested.



## Why the regrouped solve stalls

On the isolated 20,079-unknown cubic pentagon, three fresh processes on the same Ubuntu runner each stalled in the adjoint TE condition estimate. All 1,520 near/far block records, all 1,022 inverse-node records and all 33 condition-probe residual records matched across runs. Every run had enough headroom for the stronger inverse and built it. Each stopped after the first GMRES restart when the error fell from 9.1583e-6 to 7.0431e-6. This is a 23% reduction. The existing progress check requires at least 50%. The error message also covers exhausting the iteration cap; here the progress check fired first. These results account for all three new refusals. The earlier workings of Claude's one successful full job are unrecorded.

The 8,000-unknown fixed P1 pentagon published on all three one-CPU and all three four-CPU runs. The 366 interaction lists, 254 inverse-node records and 360 fields were byte-identical. A separate controlled test showed how the same matrix and grant *can* yield different outcomes. Two synthetic matrices each solved in all three processes with enough free resident memory to upgrade the inverse. With real pages held in memory, all three trials per matrix declined that upgrade and stalled in the condition probe. This demonstrates a mechanism. It does not identify the historic pentagon flip, and all three new full-size replays accepted the upgrade. A lightweight wrapper for Claude's original full-job runner now records the missing decisions. Retain the shipped ordering and tolerances.


## Decision

Recommend merging the bounded Dense recovery. It recovered certified jobs on both deployment platforms through the normal public entry point. It also preserved two genuine condition-number refusals and the resource checks that stop a live allocation. The main remaining trade-off is the cost of discovering that a later mesh cannot finish. A successful intermediate Dense solve can make that eventual refusal considerably slower.

Keep regrouping in research. This implementation requires no new solver backend, tolerance, mesh target or user setting. Routine successful runs should retain their existing path. The underquotes in the phase data warrant keeping live RAM and scratch admission in place. This study does not establish a hard upper bound on process RSS or a general speedup.

For a future Compressed variation report, use the full-job recorder on a matching passing and failing execution. Its most discriminating evidence is the inverse-upgrade decision, exact operator and inverse fingerprints, and transposed-probe residuals, together with the preceding allocator history. Another search over ordering angles has no demonstrated product benefit.

## Evidence on GitHub

- Product pull request [#31](https://github.com/14cole/20261028_GRIM/pull/31), branch `codex/ghost-certified-dense-reprice-2026-12-04`, commit `1f64447`.
- Windows native results and raw fields. [Report at 500be2b](https://github.com/14cole/20261028_GRIM/blob/500be2b/audits/codex-2026-12-04/dense-reprice-windows/WINDOWS.md)
- Linux quality refusals. [Report at 7b649f3](https://github.com/14cole/20261028_GRIM/blob/7b649f3/audits/codex-2026-12-04/dense-reprice-controls/REPORT.md)
- Cubic repeatability and full-job recorder. [Report at 59f5e42](https://github.com/14cole/20261028_GRIM/blob/59f5e42/audits/codex-2026-12-04/cubic-regroup-replays/REPORT.md)
- Independent Claude review. [Report at 7e986f4](https://github.com/14cole/20261028_GRIM/blob/7e986f4/audits/claude-2026-12-04/dense-reprice-check/REPORT.md)
- Exact Linux release and guard runs. [Report at 8d4bc8a](https://github.com/14cole/20261028_GRIM/blob/8d4bc8a/audits/codex-2026-12-04/dense-margin/RELEASE.md)
- Four-grant Linux study and the ordinary Dense pre-spool overrun. [Report at d1a336d](https://github.com/14cole/20261028_GRIM/blob/d1a336d/audits/codex-2026-12-04/dense-margin/MARGIN.md)
- Newly repriced 4 GiB overrun on the pre-allocation-check candidate. [Report at d7573e8](https://github.com/14cole/20261028_GRIM/blob/d7573e8/audits/codex-2026-12-04/dense-margin/FINER.md)
- Exact Windows release and allocation comparison. [Report at c06b47e](https://github.com/14cole/20261028_GRIM/blob/c06b47e/audits/codex-2026-12-04/dense-reprice-windows/matrix-admission/WINDOWS.md)
