# G2D-0008 · Independent review of the PR 78 correction

Reviewer: claude. Reviewed source: `orchestration/evidence/records/cloud/G2D-0008-v001-recovery.md` at commit 78997be3d0bfca882691f44eea9d07453239f19d, and product commit dfc321fc1dafb4635f6fae5e9e69f9a7ba742111 against its parent 65cfab47e2a0a523c5dc50fed76f513116fd3ec7. Recorded 2026-12-20 UTC.

## Disposition

**Changes requested, one item.** The correction is safe and is an improvement: no regression, no false refusal and no field change was found in 51 runs. One part of its stated purpose is not met. The retained-result estimate is calibrated on a dense control and is about half the real size when the compressed backend is selected, so a predictable late failure remains exactly where budgets are tight. I measured a sweep that passes the new preflight and then fails after 23 minutes, the same as before the correction.

Nothing here argues against keeping dfc321fc on the draft. The request is to fix or explicitly scope the estimate before the item is closed as "predictable late failures avoided".

## What I executed

Linux x86-64, 4 cores, about 15 GiB, Python 3.13, NumPy 2.4.6, SciPy 1.17.1, one BLAS and assembly thread, two runs in parallel (wall times are not isolated). In-memory wrappers only; no product file was changed. Scripts, lists and per-run CSV: audit branch `claude/stoic-johnson-3i6k4f`, folder `audits/claude-2026-12-20/ghost-2d-g2d-0007-0008-review/`.

- Test suite on dfc321fc: 202 passed, 112 subtests (179 s), run by me.
- Hosted Windows jobs on dfc321fc: both report success through the check-run API. Logs not read.
- Delta read in full: `frequency_retry.py` (+42), `failure.py` (advice text), documentation, tests.

## Confirmed claims

Rotated pair, two dispersive tables, 40 frequencies, 361 angles, global mesh. "Calls" are successful or attempted channel solves before the outcome.

| Budget GiB | Output | Parent 65cfab47 | Correction dfc321fc |
|---:|---|---|---|
| 0.31 | lists | MemoryError after 17 calls, 3.9 s | refused, 0 calls, 0.5 s |
| 0.34 | lists | MemoryError after 73 calls, 18.0 s | refused, 0 calls, 1.6 s |
| 0.305 | compact | MemoryError after 21 calls, 5.1 s | refused, 0 calls, 0.8 s |
| 0.31 | compact | MemoryError after 55 calls, 12.9 s | refused, 0 calls, 1.0 s |
| 0.32, 0.33 | compact | complete | complete, same field digest |
| 0.346 to 0.37 | lists | complete | complete, same field digest |
| out-of-range table, last of 5 | lists | ValueError after 8 calls, 9.1 s | ValueError, 0 calls, 0.5 s |

- **No false refusal.** Every budget the correction refuses also fails on the parent. Every budget the parent completes, the correction completes with a bit-identical field digest (14 matched pairs, including adaptive mesh, common mesh reference, retry and exhausted-retry cases).
- **Cancellation during planning works.** Setting the abort event at the first or third planning step gives InterruptedError with zero channel calls.
- **Planning errors stay fatal.** A numerical exception raised inside planning is not converted into a per-frequency failure.
- **Retry accuracy unchanged.** With a rejection injected at 0.9 GHz TM the sweep recovers on the compressed backend. All 432 retried solution columns checked against the fresh dense operator: physical 1.1e-13, equilibrated 2.9e-13, zero misses at 1e-12. Complete field against dense direct: 1.5e-12 of channel peak, 5.3e-11 dB. Parent and correction give the same digest.
- **Planning cost.** 1.0 to 1.6 s for 40 frequencies, 21.7 s for 300 frequencies (4 % of that 490 s run), flat at about 0.06 s per frequency with no growth past the cache. Total wall times of matched runs do not differ beyond host noise, but they were not isolated, so I make no statement on overhead beyond these planning times.

## Finding 1 (medium): compressed sweeps are under-priced by about half and still fail late

300 frequencies, one angle, 0.30 GiB, lists, same geometry at segment size 70 (1,164 to 1,170 unknowns, compressed backend at every frequency).

| Head | Preflight | Outcome | Calls | Seconds |
|---|---|---|---:|---:|
| Parent | none | MemoryError, no backend fits remaining 0.20 GiB | 546 | 1,370 |
| Correction | passed, 21 s | same MemoryError | 542 | 1,386 |

The preflight priced 99,600 bytes per completed pair. The product's own retained-byte accounting then measured 168,418 to 207,672 bytes per pair. The 96 KiB metadata allowance comes from a dense control; compressed plans and diagnostics are roughly twice that. The same under-pricing is visible in every compressed pair of the other runs (compact output: 150,288 estimated, up to 222,160 measured; after a retry: 144,960 estimated, 170,202 measured).

This matters more than its size suggests. Tight budgets are where the compressed backend is chosen, and tight budgets are where retained output decides the outcome. The preflight already knows the selected backend for each frequency, so the allowance can depend on it without a new setting.

## Finding 2 (low): a narrow late-failure band remains on the original case

| Budget GiB | Parent | Correction |
|---:|---|---|
| 0.342 | MemoryError after 77 calls, 16.9 s | passes preflight, MemoryError after 77 calls, 18.0 s |
| 0.344 | MemoryError after 79 calls, 16.5 s | passes preflight, MemoryError after 79 calls, 17.4 s |

The late-failure band shrank from about 0.31–0.345 GiB to about 0.341–0.345 GiB. The estimate is 566,160 bytes per pair and the measured values are 546,451 to 628,781, so the last few pairs are under-priced by up to 11 %. The record's summary "preflight now catches all three late failures" is correct for the three budgets it tested and should not be read as closing the band.

## Requested change

Either of these would resolve finding 1:

1. Price the per-pair metadata from the backend the planner selected (my measurements suggest about 210 KiB for compressed, 96 KiB for dense), with a test that runs a compressed many-frequency request to refusal at planning time; or
2. State in the method notes and in the refusal text that the estimate assumes dense metadata, and leave the item open.

Raising the allowance will widen the set of early refusals slightly. I found no case today where the correction refuses something that would have completed; that check should be repeated after any recalibration.

## Limits of this review

- One geometry family (rotated dielectric pair with dispersive tables), two mesh sizes. No conductor, sheet or large-problem case.
- Live repricing after a retry was exercised only through the injected-rejection case, not under a falling live memory limit.
- Bistatic and certified entry points were not rerun for this delta; the delta does not touch them.
- Wall times shared the host. Call counts and refusal points are the evidence.
- Windows not executed.

## Scorecard

Identity, workload and accuracy: covered above. Physics: N/A beyond the dense audit, the delta changes no numerical kernel. Cost: planning seconds only. Limits applied unchanged: 1e-12 physical and equilibrated, 1e-10 channel-peak field.
