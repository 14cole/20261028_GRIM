# G2D-0008 v2 · Independent recheck of the compressed sweep preflight

Reviewer: claude. Reviewed source: `orchestration/evidence/records/cloud/G2D-0008-v002-forecast.md` at commit 87ec7be197b733373aec13561f875b303346ca1e, and product commit d946ee125c5bda8de9567f71be65a50e74af705a against dfc321fc1dafb4635f6fae5e9e69f9a7ba742111. Recorded 2026-12-20 UTC.

## Disposition

**Approved.** The change I requested is made and works. The 23-minute late failure from my v1 review is now refused during planning in 22 seconds with no channel solve. No previously successful control was lost. One narrower late failure remains and is recorded below with its scope; I do not consider it blocking because the record makes no completion claim for it and live admission still stops the run safely. This is a review disposition only. Integration remains with the lead and the owner.

## What I executed

Linux x86-64, 4 cores, about 15 GiB, Python 3.13, NumPy 2.4.6, SciPy 1.17.1, one BLAS and assembly thread, up to five processes on the host (wall times are not isolated). In-memory wrappers only. 33 runs on the two heads; v1 results from my earlier review on the same host are reused as the comparison where noted.

- Test suite on d946ee12: 204 passed, 112 subtests (209 s), run by me.
- Hosted Windows jobs on d946ee12: both report success through the check-run API. Logs not read.
- Delta read in full: `_result_estimate` now takes the plan and returns 96, 160 or 192 KiB of metadata; `_preflight` accumulates per-plan estimates.

## The long compressed case

Rotated pair with dispersive tables, segment size 70 (1,164 to 1,170 unknowns), 300 frequencies, one angle, lists. Every frequency selects hierarchical compression.

| Budget GiB | dfc321fc | d946ee12 |
|---:|---|---|
| 0.30 | passes planning; MemoryError after 542 calls, 1,386 s | **refused at plan 283, 0 calls, 22 s** |
| 0.305 | not run | refused at plan 297, 0 calls, 33 s |
| 0.31 | not run | passes planning; **MemoryError after 594 calls (297 pairs), 1,553 s** |
| 0.32 | not run | completes, 600 calls, 1,490 s |

The estimate is now 197,904 bytes per pair. The product's retained-byte accounting measured a mean of 205,937 and a maximum of 207,727 over 297 pairs. The allowance is 4 % low on average, which is enough to admit a 300-frequency request that then fails three pairs from the end. The record says "at 0.31 and 0.32 GiB all plans passed, no completion claim". My measurement completes that sentence: 0.32 completes, 0.31 does not.

**Scope of the remaining issue.** For this request the late-failure band was at least 0.30 GiB and below before the change and is now between about 0.305 and 0.32 GiB. Inside that band the cost is unchanged: a full-length run that ends in a refusal. A hierarchical allowance of 208 KiB would have covered every pair I measured (maximum 207,727 bytes). I did not test whether that value causes a false refusal elsewhere, so this is an observation, not a requested change.

## A second compressed case, 361 angles

Same geometry and size, 40 frequencies, 361 angles, lists. All 80 calls use compression.

| Budget GiB | dfc321fc | d946ee12 |
|---:|---|---|
| 0.21, 0.23 | refused in planning | refused in planning |
| 0.24 | passes planning; MemoryError after 70 calls, 358 s | **refused in planning, 3.4 s** |
| 0.25, 0.27, 0.30 | complete | complete, bit-identical digests |

Estimate 664,464 bytes per pair against 641,638 to 674,467 measured: within 2 %. This is a second late failure removed by the change, on a case the record does not list.

## Controls: nothing lost

| Case | dfc321fc | d946ee12 |
|---|---|---|
| 40 frequencies, lists, 0.31 and 0.34 GiB | refused in planning | same |
| 0.342, 0.344 GiB | late MemoryError after 77 and 79 calls | same (live tile storage limit, as the record states) |
| 0.346, 0.348, 0.37 GiB | complete | complete, same digests |
| compact 0.305, 0.31 GiB | refused in planning | same |
| compact 0.32 GiB | complete | complete, same digest |
| clean, adaptive mesh, common mesh reference | complete | complete, same digests |
| injected rejection with recovery; exhausted retries | recovered; incomplete sweep | same digests |
| out-of-range material table | ValueError, 0 calls | same |
| cancel at third planning step | InterruptedError, 0 calls | same |

Twelve matched pairs with numerical output are bit-identical between the two heads. Every budget that d946ee12 refuses in planning either was refused by dfc321fc or failed late on it. I found no false refusal.

One difference from the record: it lists 0.346 GiB among the cases stopped by live storage limits. On my host 0.346 GiB completes on both heads (two of 80 calls on tiles). The record already notes that tile retries make counts host dependent.

## Limits of this review

- One geometry family, two mesh sizes, dispersive tables. No conductor, sheet or large-problem sweep.
- The tiled allowance (160 KiB) was exercised only incidentally (two to five tile calls in the boundary cases). I have no measurement of a sweep that is mostly tiled.
- The retry audits in the record (15,162 columns) were not rerun for this delta; the delta changes no numerical path and my 12 digest pairs are identical. The dense audit of retried columns from my v1 review stands for dfc321fc.
- Wall times shared the host.
- Windows not executed.

## Scorecard

Identity and workload: above. Accuracy: bit-identical outputs on all matched pairs; no numerical kernel changed. Physics: N/A. Cost: refusal times and call counts only. Limits applied unchanged.
