# G2D-0031 · Incomplete bistatic data

[Independent finding](https://github.com/14cole/20261028_GRIM/blob/9952e99da34537d32763f5c41ddc7017c1138bc5/orchestration/evidence/records/claude/G2D-0027-v001-review.md) · [Previous guard](https://github.com/14cole/20261028_GRIM/blob/ab7a27b0d47091e4bdc805cd0685addfe98812c3/guard.patch) · [Replacement](stream.patch) · [Prior outcomes](raw/prev.json) · [Candidate](raw/g.json) · [Checkpoint replay](raw/resume.json)

**Recommend review of the scope change.** A polarization-local flag missed the first HH failure after 40 VV cuts had already reached the internal collector. A guard around the paired solve can see this transition. Mark delivery at the first provisional cut, record any subsequent failure, then clear the context on return or unwind. A standalone single-polarization call has its own scope. The earlier bound on operator changes still counts the first batch. This patch supersedes the previous guard on top of the same two research overlays.

The new guard uses a bare re-raise. It appends a Python exception note and a numeric `ghost_discard_frequency_ghz` attribute for the last delivery. Every consumer must discard **all uncommitted cuts in a failed call**. A callback may have taken a side effect that cannot be withdrawn. The annotation is best effort and Python 3.11+ tracebacks show it. A UI displaying only `str(exc)` will miss it, including two VV cases where the previous guard had appended text to that string. The desktop presentation layer needs separate review. Callers must never rely on a string match to decide whether an incomplete solve is valid.

## Evidence

Nested asymmetric dielectric, 1,040 unknowns, 40 incidences, three observation directions, VV and HH, weighted compressed, width 13. Same test instrumentation in both trees. Examples include controlled assembly generation jumps, real rebuilds induced by a sampled error, failures inside solves, and errors raised immediately after the internal consumer receives a cut.

| Injected event | Cuts seen before failure | New behavior |
|---|---:|---|
| Skipped HH generation or second refusal, first batch | 40 | Discard, original exception class |
| HH memory error, KeyboardInterrupt or InterruptedError | 66 | Discard, same exception object |
| Consumer with a two-argument error | 60 | Discard, same object |
| VV before first cut | 0 | No discard note |
| HH memory error at 1.1 GHz after a successful 1 GHz | 120 total | Discard at 1.1 GHz, only 1 GHz committed |

In 15 matched scenarios per tree all committed records agreed, including normal operation and first-batch recovery. Every one of the eleven failures after delivery on the candidate had a note. The pre-delivery control had none. No partial failed frequency was published. A separate two-frequency checkpoint interruption saved the first frequency. Reopening computed only the second, then computed nothing on the next call. Fields, ordering and both frequency records matched the cold run exactly. This is the checkpoint API. A fresh desktop request has different restart semantics.

Three alternating clean runs per guard gave medians of 6.32 s (6.30–6.45) and 5.86 s (5.86–6.03), peak RSS 140.5 and 140.7 MiB. Treat the time difference as inconclusive. No arithmetic changed. [204 unit tests](raw/unit.txt) and [nine research tests](raw/target.txt) passed. This study did not exercise a GUI, spawned frequency workers, consumer rollback, genuinely exhausted memory or arbitrary external exception serializers.
