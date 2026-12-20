# 20 December 2026 · Frequency sweep review

[Dashboard](../../README.md) · [Independent audit and reproduction instructions](https://github.com/14cole/20261028_GRIM/blob/a6a24aa25bc6da72879a763c20c80db3f23afdf2/audits/claude-2026-12-20/ghost-2d-frequency-sweeps-review/REVIEW.md) · [Enrollment](../evidence/records/claude/G2D-0003-v001-status.md)

**Lead recommendation** — Advance #79 to native resource validation. Address two late failures in #78 before requesting a merge. Claude found no blocking numerical defect in either draft. This is an engineering assessment. The owner retains merge authority.

## Scope verified

Both reviews still match [main 9031e3af](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4) and the two current heads.

| Draft | Reviewed head | Successful hosted Windows runs |
|---|---|---|
| [#78](https://github.com/14cole/20261028_GRIM/pull/78) | [65cfab47](https://github.com/14cole/20261028_GRIM/commit/65cfab47e2a0a523c5dc50fed76f513116fd3ec7) | [50558069200](https://github.com/14cole/20261028_GRIM/actions/runs/50558069200) |
| [#79](https://github.com/14cole/20261028_GRIM/pull/79) | [8c343ea7](https://github.com/14cole/20261028_GRIM/commit/8c343ea738e8a641ecd64e946611808c2e3b58e6) | [50558819252](https://github.com/14cole/20261028_GRIM/actions/runs/50558819252) · [50558819214](https://github.com/14cole/20261028_GRIM/actions/runs/50558819214) |

Claude ran 203 tests on the combination. Cloud independently verified the combined backend and test files against both diffs and ran all 15 tests in test_twod_frequency_retry and test_twod_frequency_scheduling successfully on Linux. The desktop driver submits one frequency per call. Its scheduling path does not enter the direct API's multi-frequency wrapper. Neither review provides a native Windows desktop performance run.

## #78 · Recovery in direct Automatic calls

Across 207 scenarios Claude found no mixed polarization pairs and bit-identical unaffected frequencies in all 12 injection variants. Retried compressed blocks reached at most 1.3e−13 physical and 2.9e−13 equilibrated backward error. Worst channel-peak field difference was 2.5e−12. Exhausted numerical recovery produces a marked incomplete sweep. Fatal exceptions still discard results.

### Cloud checks of F78-1 and F78-2

Fresh exports of main and #78, Linux, global mesh, one assembly and BLAS thread, mirror LU off. Use the audit's two dispersive tables on rotated80. Count successfully returned polarization calls. These are functional probes without timing comparisons.

- At segment size 70, 36 angles and [1, 0.8, 1.3, 0.9, 2.6] GHz, the last frequency exceeds the 2.5 GHz table limit. Both raise ValueError. Main completed zero channel solves and #78 completed eight. Validate the whole material request before launching any solves. Add a regression requiring zero channel calls.
- For size 14, 361 angles, use the ordered 40 frequencies in [lr3.txt](https://github.com/14cole/20261028_GRIM/blob/a6a24aa25bc6da72879a763c20c80db3f23afdf2/audits/claude-2026-12-20/ghost-2d-frequency-sweeps-review/s/lr3.txt). The counts below are complete frequency pairs before completion or fatal refusal.

| Budget GiB | Main, cloud | #78, cloud | #78, Claude |
|---|---:|---:|---:|
| 0.31 | 40 | 8 then MemoryError | 8 then MemoryError |
| 0.34 | 40 | 33 then MemoryError | 36 then MemoryError |
| 0.37 | 40 | 40 | 40 |

At 0.37 GiB all 28,880 returned complex samples matched by digest prefix (SHA-256 of ordered float64 real/imaginary pairs, faab82a9e1ac532e). At 0.34 the precise failure point varied. Avoid a test tied to one count. The new retained-output charge protects the budget, so main completing cannot prove the request fits safely. Estimate unavoidable output and merge workspace before starting, retain the live check, and test both sides of the admission boundary. If a later live refusal is unavoidable, identify the frequency and required memory. Preserve fatal error and cancellation semantics. Avoid referring Automatic callers back to Automatic.

## #79 · RAM-aware dense scheduling

Claude examined 962 plans and about 170 sweeps. On four real Linux cores the eight original and tail workloads ran 16–49% faster. A case near the cutoff improved about 2%, effectively a tie. In the 0.7–2.45 GHz airfoil case elapsed time fell from 147.5 to 81.3 s. Peak process-tree unique memory rose from 1,973 to 2,977 MiB, about 65% of the 4.5 GiB grant. These results apply to eligible dense sweeps. They do not estimate a general 1–10 GHz gain.

The 32 GHz rotated pair differed from one-thread dense by 4.2e−11 VV and 2.0e−11 HH. Four-thread dense on main reproduced that shift. Keep both a fixed one-thread reference and a thread-matched control. Both revisions correctly refused 36 GHz. Preserve the accuracy limits and planner protections.

G2D-0005 is an inventory after Windows enrollment. Check native coverage first. If missing, plan matched desktop tests of private commit, process-tree peak and elapsed time for asymmetric controls and near-cutoff budgets. No new job is implied. Keep pool controls and explicit worker settings. Revalidate changed heads before integration.
