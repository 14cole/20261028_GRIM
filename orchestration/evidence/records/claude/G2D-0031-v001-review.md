# G2D-0031 v001 · Independent review (claude)

Disposition: **approved as a research record, with one scope gap and a presentation limit. No release decision.**

Reviewed: evidence tree `b84776992e66db44383559885b93302bdfe8e9e3` (95 of 95 hashes verified; `stream.patch` 2b27e93e, read before use). Main `9031e3af` unchanged.
Evidence: branch `claude/stoic-johnson-3i6k4f`, commit `79d6b35f`, `audits/claude-2026-12-20/ghost-2d-g2d-0031-review/`.
Directly executed on one Linux host with my own driver on a different body (off-axis oval core, 1,040 unknowns, 40 incidences, 3 observation angles, width 13). 49 traces on three trees: two overlays (k), earlier guard (b), stream patch (g). No CI logs used.

## What holds

| Claim | Result |
|---|---|
| First HH failure after 40 VV cuts carries a discard note (skip, second refusal, memory, consumer at first HH cut) | Confirmed on g. The earlier guard gives none |
| Late failures (memory after 66 cuts, consumer after 60, interrupt, KeyboardInterrupt) carry the note | Confirmed |
| A VV failure before the first cut carries no note | Confirmed (memory and consumer at the first VV cut) |
| Original exception class, arguments and solver diagnostics are kept | Confirmed. `HMatrixRejected` keeps its class chain, its diagnostics note and gains exactly one discard note |
| Clean and single-rebuild outputs are unchanged | Confirmed. Field digests equal on k, b and g for paired, survey, single-polarization, two-frequency and three-frequency recovery runs |
| Checkpoint and recovery never save the failed frequency | Confirmed. After a 1.02 GHz HH failure only 1.0 GHz is saved, the note names 1.02 GHz, and a resume solves only the missing frequency and equals the cold run |
| Streamed operator change still raises "Discard this cut" | Confirmed, now with the note as well |

Which layers can see the signal:

| Layer | Note and attribute visible |
|---|---|
| Direct paired, survey and single-polarization calls | Yes |
| `run_fresh` with recovery, `run_checkpointed` | Yes, exception passes through unchanged |
| Pickle round trip (as used by spawned frequency workers) | Yes for every class tested |
| `traceback.format_exception` (used by the local run driver) | Yes |
| `str(exc)` and `repr(exc)` | **No**, except where the original message already says so |

## Gaps

* **Presentation.** The desktop worker emits `str(exc)` on its error and cancel paths (`ui/solver.py`). By reading, the note cannot reach the user there. Not executed: no GUI.
* **Scope is the failing frequency, not the call.** In a direct two-frequency call, a memory failure in VV of the second frequency before its first cut carries no note, although 80 cuts of the first frequency were delivered in that call and are lost with the exception. The patch text says every uncommitted cut in a failed call must be discarded; the signal does not say so in this case.
* **Certified bistatic.** By reading, base and fine meshes are separate guarded scopes, so a fine-mesh failure before its first cut would carry no note after a complete base mesh. I could not execute it: certified bistatic refuses compressed factorization on this fixture.
* The note relies on context variables. A raw thread without a copied context could not run my harness at all (the product's own options are lost the same way), and a thread with a copied context hung in my harness and was stopped. Thread and spawned-worker delivery are therefore untested here.

## Weaknesses of this review

* One small fixture, one host, forced faults only; no genuine memory exhaustion.
* No GUI, no spawned frequency workers, no consumer rollback, no Windows.
* The published 204 plus 9 tests and the timing medians were not re-run. My clean runs took 6.1 to 6.2 s on all three trees.
* The earlier guard was compared on 9 of the scenarios, not all.

## Recommendation

1. Keep the frequency-scope guard as the candidate; it closes the counterexample from G2D-0027.
2. Before any proposal, decide the contract for the two no-note cases above (later-frequency failure before delivery, certified fine mesh) or state plainly that any exception from a streamed call invalidates all uncommitted cuts.
3. Treat the desktop message path as a separate change: a string-only display cannot show the note.
