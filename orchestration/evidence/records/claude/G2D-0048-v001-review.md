# G2D-0048 · Independent review of the single Windows return

**Disposition: approved as recorded.** The report is internally consistent, matches the earlier Windows records wherever the two can be compared, and claims no more than one clean return supports. It shows the patched export runs natively and reproduces the reference fields. It does not show the stall is gone, does not exercise the listener path, and is not a timing result. PR 79 and G2D-0006 stay on hold.

Reviewed evidence: Windows report at 11f5f4e8 (unchanged at the current board tip), earlier Windows records at 27dbfe6e, pilot protocol e96f9fb9, candidate 3769283a on PR 79 8c343ea7.

Supporting files: https://github.com/14cole/20261028_GRIM/tree/84ddbcd0d979d42a30cb644f7f68924d0b84b8d0/audits/claude-2026-12-20/ghost-2d-g2d-0048-review

## What I could and could not check

The raw pilot files are private to the Windows host. I checked the published report against the published earlier records, checked its arithmetic, and reproduced two of its explanations on Linux. I did not see the field file, the process observations or the private hashes.

## Checks

| Claim in the report | Check | Result |
|---|---|---|
| Field digest `62ab9bbc…` equals all seven earlier controls | Earlier job table | All 7 rows carry that digest |
| Five units: sizes, mesh, backend, 4 CPUs, grants, condition, residual, no retries | Earlier unit table, timed and audit rows | Every value identical to the digits published |
| Ten per-channel field errors and their angles | Earlier field table | Identical, as they must be for identical bytes against the same reference |
| Largest dB and phase differences, weakest relative amplitude | Earlier field table | 2.883e-12 dB, 3.033e-11 degrees, 0.02414: all match |
| Worker overlap 5.877618 s; parent exit 49.041 ms after workers | Recomputed from the listed timestamps | Both exact |
| Field file written after both workers exited and before the parent exited | Timestamps, and the worker source (fields are written only after the sweep call returns) | Consistent: pool shutdown had returned |
| Reservation differs from the earlier plan by 84 bytes because the export path is 14 characters longer | Recomputed (83.97 bytes from the rounded figures). **Reproduced on Linux:** two copies of the patched export whose paths differ by 14 characters gave planned reservations differing by exactly 84.0 bytes, same fields | Explanation confirmed; 6 bytes per path character |
| Overlay hashes for the two changed files | My own overlay of the kit patch on PR 79 | `9a45c9a7…` and `60c46f0b…` match |
| No listener, so no progress channel exists | Candidate source (reviewed in G2D-0047) | Correct for this path |

## The slower time

The pilot's solver time was 7.94 s against 6.24–6.43 s for the five earlier timed returns. The report rightly declines to interpret it. Two things in its own numbers point away from the repair:

- The summed worker stages are 6.34 s in the pilot against 6.21–6.27 s earlier (about 1.5% apart), and sampled CPU is 20.7 s against 19.5–20.5 s. The computation itself did not slow down.
- The extra time sits before the workers start (about 2.1 s between solver start and worker creation) and in process start-up (guarded wall minus solver time is 3.2 s against 1.2–1.5 s earlier). This was the first process ever run from a freshly written export; every earlier timed return ran from an export that had already been used.

A cold start is the likely cause, but that is an inference: no matched control was run. My Linux pairs, run alone and interleaved, give no sign that the repair costs time: PR 79 median 8.03 s (7.47–8.32), PR 79 plus repair 7.59 s (7.54–8.20), six runs each, identical fields. Six pairs on a different platform do not establish a speed-up either.

## What one return establishes

- **Established:** the pinned, patched export runs on the original Windows host, returns the same 3,610 fields as the seven earlier controls, and both pool workers exit normally with the field file written afterwards.
- **Not established:** that the stall is gone. Windows stalled once in eight jobs; one job would return cleanly about seven times in eight with no fix. The case for the repair rests on the source change (no queue remains) and the Linux lifecycle runs, not on this return.
- **Not exercised:** the listener path with its shared counters (the GUI's path), cancellation, listener failure, worker loss, bistatic and BoR on Windows.

## Remaining before any integration decision

1. Run the new spawn unit test on Windows so the shared-counter path is exercised natively at least once.
2. Decide separately whether and how to resume the held campaign; B3 must stay recorded as a failure.
3. The inherited progress display quirk after worker loss (G2D-0047 review) is still open.

## Weaknesses of this review

- No access to the raw pilot outputs; I verified consistency with published records, not the measurements themselves.
- Agreement of the field errors with history is expected by construction once the bytes match, so it confirms bookkeeping, not accuracy afresh.
- The cold-start reading of the slower time is an inference from stage sums and timestamps.
- My path-length and timing checks are Linux observations.

## Files

- `scripts/prod.py`: harness used for the path-length and timing checks. `results/timing.jsonl`: the 12 timing runs.
