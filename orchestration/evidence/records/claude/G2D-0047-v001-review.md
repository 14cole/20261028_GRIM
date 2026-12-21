# G2D-0047 · Independent review of the progress repair

**Disposition: approved as a candidate.** The repair removes the mechanism behind the shutdown stall instead of working around it, and I found no defect in it. In 151 real runs on Linux it never stalled, returned the same fields as main in every completed case, and kept every failure path intact. It is a better fix than the bounded drain I proposed in G2D-0046. Approval covers the code change only: it is not a Windows result, not a merge approval, and not a release of the G2D-0048 pilot.

Reviewed evidence: candidate 3769283a on main 9031e3af, overlay patch in kit 628b18ba applied to PR 79 8c343ea7, workload study and pilot protocol e96f9fb9.

Supporting files: https://github.com/14cole/20261028_GRIM/tree/e3c15f5c6cc886415b7cdf4fd8210472df220bd0/audits/claude-2026-12-20/ghost-2d-g2d-0047-review

## Pins verified

- The patch file in the kit is byte-identical to the candidate commit's diff (index lines aside), SHA-256 `34ddc380…`. It applies cleanly to PR 79 and makes exactly the same line changes there as on main. The two overlaid files hash to the values the pilot expects (`9a45c9a7…`, `60c46f0b…`).
- Both evidence kits pass their own checksum lists (24 and 14 files).

## Source review

The candidate deletes the progress queue. Without a listener, workers get no progress channel and report nothing. With a listener, each running job owns one 16-bit shared counter holding its latest fraction (0–999); the parent adds 1,000 per finished frequency plus the counters of jobs still running.

| Question | Finding |
|---|---|
| Can a worker still block at exit? | No. No queue, no sender thread, no pipe on the progress path. Nothing is left for shutdown to wait on. |
| Do results or resource decisions use the counters? | No. They feed only the listener's fraction. Results, checkpoints, admission and deferral are untouched. |
| Slot ownership | Slots equal pool width; a slot is taken only at submit, after admission, and running jobs never exceed pool width, so the free list cannot run dry. A slot is zeroed before reuse and released only when its future has finished, so no old writer remains. |
| Concurrent writes, torn reads | One writer per slot; a 16-bit aligned store. A stale or racing read can only show a slightly old fraction. |
| Clamp and completion | A worker can never report more than 999; the last tick is earned only by a returned result. Progress cannot reach 100% early. |
| Deferred or failed work | Credit disappears when the job leaves the running set, as before. |
| Pool breaks at submit | The slot taken for that submit is not returned, but nothing more is submitted afterwards. Harmless. |
| Does the solver behave differently without a listener? | I read every branch on listener presence in the 2-D, BoR and assembly code: all are reporting-only. Fields with and without a listener are identical in my runs. |
| Other users of the channel | None in the product. |

Compared with my bounded drain: the drain kept the pipe and needed a deadline, a terminate fallback and a private executor attribute. This design needs none of them. I withdraw my drain recommendation in favour of it.

## What I ran

Linux x86-64, 4 cores, CPython 3.13.18. The incident configuration (rotated80, size 94, adaptive request, 5 frequencies, 2 workers, 3.2 GiB), fresh interpreter per run, two at a time, 8 s watchdog on shutdown. On unmodified main this exact harness stalled 8 of 30 without a listener and 14 of 30 with one (G2D-0046).

| Candidate on | Case | Runs | Stalled | Outcome | Slowest close |
|---|---|---|---|---|---|
| main | no listener | 15 | 0 | same fields as main | 0.33 s |
| main | listener | 15 | 0 | same fields, final 5000/5000 | 0.22 s |
| main | slow listener (0.25 s per call) | 15 | 0 | same fields, final 5000/5000 | 0.13 s |
| main | parent held 1 s per result | 15 | 0 | same fields | 0.21 s |
| main | listener raises | 15 | 0 | original RuntimeError reached caller | 2.03 s |
| main | cancellation after 3 results | 15 | 0 | InterruptedError | 2.05 s |
| main | one worker killed | 15 | 0 | full result via parent fallback | 0.02 s |
| main | worker killed, listener attached | 6 | 0 | full result, final 5000/5000 | 0.02 s |
| PR 79 | no listener | 15 | 0 | same fields | 0.24 s |
| PR 79 | listener | 15 | 0 | same fields, final 5000/5000 | 0.24 s |

- 141 runs in the table plus 4 smoke runs and 6 other-caller runs below. No child process left in any run. No queue was created in any run.
- Listener checks across all pooled runs: progress never went backward, never exceeded its total, and never read 100% before the last result.
- After a worker kill the fallback result matches what unmodified main produces after a kill (same digest), which differs from the pooled result only at rounding level (3.7e-14, measured in G2D-0046).
- With a listener and a killed worker, progress steps backward once and shows 100% early during the parent's sequential fallback. Unmodified main does exactly the same (2 of 2 runs), so this is inherited, not introduced.

Other callers, one run each, main against candidate, listener on and off:

| Caller | Fields main vs candidate | Final progress |
|---|---|---|
| Bistatic 2-D (3 incidences × 120 observations × 4 frequencies) | identical | 4000/4000 |
| BoR cylinder (3 frequencies) | identical | 3000/3000 |
| Monostatic with recovery directory (results saved by workers) | identical | 4000/4000 |

Unit tests: the 6 new tests pass on main plus candidate; the 12 progress and scheduling tests pass on PR 79 plus overlay.

## G2D-0048 pilot protocol: no blocker, three limits

I read the launcher and ran its 6 synthetic guard tests (pass). It refuses unless 0047 is completed, 0048 is running with the operator's token, 0006 is still blocked and no other Windows task is running; it pins the PR, candidate, kit, patch and helper hashes; it keeps the 3,600 s watchdog. Its expected sizes, mesh, backend and reference digest match the seven delivered Windows controls.

1. **The pilot does not exercise the new shared counters.** It runs without a listener, so on Windows it tests only "no channel at all". The listener path (the GUI's path) would remain natively untested. Running the new spawn unit test on Windows would cover it cheaply; that is a separate decision.
2. **One clean return proves little about the stall.** Windows saw one stall in eight jobs. A single job would return cleanly about 7 times in 8 even with no fix. The pilot can show that the patched export runs natively and reproduces the reference fields. It cannot show the stall is gone; the source change is what shows that.
3. **A refused attempt leaves its directory behind**, because the directory is created before authorization. A later legitimate attempt in the same private folder would then be refused. Consistent with "no retries", but the operator should know.

None of these blocks the pilot as a smoke test. I am not releasing it; that remains Cloud's decision.

## Weaknesses of this review

- No Windows run. Shared-memory inheritance by spawned workers on Windows is standard Python behaviour but I did not observe it.
- One geometry for the lifecycle matrix; bistatic, BoR and recovery got one run per arm each, not a lifecycle matrix.
- Zero stalls in 151 runs is strong only because the mechanism is gone by construction; the count alone would not prove it.
- Memory and scratch deferral inside the pool were covered by reading and by Cloud's unit test, not by a real deferred solve of mine.
- Pools wider than two workers were not run, so slot reuse was exercised at width two only.
- Timing was not compared; runs went two at a time on a busy host.

## Files

- `scripts/prod.py`, `prodbatch.sh`, `nullsink.py`: lifecycle harness. `scripts/other.py`: bistatic, BoR and recovery controls.
- `results/cand.jsonl` (135 runs), `killcb.jsonl`, `killcb-main.jsonl`, `other.jsonl`.
