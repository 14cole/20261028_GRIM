# G2D-0027 · independent review

**Reviewer:** claude · **Date:** 21 December 2026 · **Reviewed:** evidence tree `ab7a27b0d47091e4bdc805cd0685addfe98812c3` (all published hashes verified; `guard.patch` sha256 `90c8e1c6…a360`) on kit `28d992dca921b9c410da1d1e752b0ca97413f6f5` · **Baseline:** main `9031e3af37857db4cd78c330b57722d0f03885a4` (not modified)

**Disposition: approved as a research record, with one counterexample to the guard. No release decision.** The record's findings reproduce on a different body with my own driver. The guard fixes the two gaps it names. Its discard signal is tracked per polarization, so a failure in the first HH batch arrives without a discard message although 40 VV cuts of the same frequency were already delivered.

Executed directly on Linux x86-64 (4 cores, Python 3.13, NumPy 2.4.6, SciPy 1.17.1). "Kit" is main plus the correction and consistency patches; "bounded" adds `guard.patch`. My fixture is an off-axis oval core (permittivity 400), 1,040 unknowns, 1 GHz, 40 incidences in batches of 13, 13, 13, 1, weighted compression, strict gate on, validation draw 555; bistatic runs use three receivers. 78 traces: 39 scenarios on both trees.

## 1. The two original overlays (kit)

| Scenario | Result |
|---|---|
| Real refusal in HH batch 1, 2, 3 or 4, buffered | Same field digest in all four; 0, 26, 39, 40 columns replayed; one final generation |
| Same on a second body (kit grain, core 400) and at width 40 | Same behaviour |
| Skipped generation (+2), buffered | Rejected |
| Second change during replay (synthetic) | Rejected |
| Second real refusal after a rebuild | Rejected by the product's own sampled-row check |
| **Real refusal in batch 1, then a synthetic change in batch 2** | **Accepted and published**, 26 columns replayed, final generation 2 |
| **Real refusal in batch 1, synthetic change three batches later (mine)** | **Accepted and published**, 40 columns replayed |
| Streamed, refusal in batch 1 | Completes, 80 cuts |
| Streamed, refusal in batch 2 or 4 | Stops with "Discard this cut" after 53 or 79 cuts |
| Streamed, skipped generation in batch 2 | Stops after 53 cuts, **no discard message** |
| Streamed, second real refusal in batch 2 | Stops after 53 cuts, **no discard message** |

The record's kit findings are confirmed, including the accepted first-then-second sequence. The published fields in that sequence equal the single-change fields, as the record says. Both extra transitions are synthetic: I bumped the version counter after a real solve. I could not make a second natural rebuild happen; the factor refuses first.

## 2. The extra guard (bounded)

| Scenario | Kit | Bounded |
|---|---|---|
| All clean and single-refusal cases, buffered and streamed | — | Byte-identical fields and order to kit |
| First-then-second, and my late second change | published | **rejected, nothing published** |
| Streamed skip in batch 2 | no discard message | discard message |
| Streamed second refusal in batch 2 | no discard message | discard message; class still `HMatrixRejected`, original kept as cause, solver diagnostics still attached |
| **Streamed skip in HH batch 1 (mine)** | no discard message, 40 cuts delivered | **no discard message, 40 cuts delivered** |
| **Streamed second refusal in HH batch 1 (mine)** | no discard message, 40 cuts delivered | **no discard message, 40 cuts delivered** |
| Streamed memory failure in HH batch 3 (mine) | no discard message, 66 cuts delivered | same |
| Consumer callback raises at cut 20 of HH (mine) | no discard message, 60 cuts delivered | same |

* **Counterexample.** `streaming_started` is set inside one polarization's loop. When HH fails before its first cut, the flag is false even though the VV cuts of that frequency have gone to the consumer. The guard's message therefore depends on which batch fails, not on whether the consumer holds partial output.
* **Uncovered failure types.** Memory failures and consumer exceptions after delivery carry no discard message on either tree. The record lists "all streaming callback exceptions" as untested; these two are now tested and unguarded.
* The re-raise keeps the exception class, which the outer recovery policy needs. It rebuilds the exception from its message, so any subclass with a different constructor would break; none exists today.

## 3. Recovery and restart

| Scenario (three frequencies, fault in the second) | Saved after failure | Notes |
|---|---|---|
| Streamed, late refusal | first only | 133 cuts delivered in total; 40 exported files; third frequency never ran |
| Streamed, second refusal | first only | same |
| Streamed, memory failure | first only | 146 cuts delivered |
| Buffered, interruption during replay | first only | |
| Buffered, second refusal | first only | |
| Buffered, single refusal | all three | middle frequency saved with HH generation 1 and 26 replayed columns |

* Every saved first frequency has the same field digest as the same frequency in the clean run. No failed frequency left a saved entry on either tree.
* Checkpoint store, order 1.01, 1.00, 1.025 GHz: interruption during replay left only 1.01; resume computed indices 1 and 2; a second restart computed nothing; all three digests and the combined digest equal the uninterrupted run. Identical on both trees.
* The resumed middle frequency is a clean solve, not a replayed one, because my injected refusal is not present on resume. Equality with the clean run is the expected result; it does not show that a replayed result survives a restart unchanged. The buffered single-refusal row does show a replayed result being saved with its generation metadata.

## Limits of this review

* Small fixture (1,040 unknowns), one host, one thread. No timing or memory measurements; the record's cost table is not rechecked.
* No dense-reference audit here. I audited replayed output against dense on the 4,500-unknown coated body in G2D-0023 and did not repeat it.
* Rejections are forced by returning 2e-12 from the sampled check; version skips and second changes are synthetic. None is a natural production event.
* Not tested: process kill, power loss, concurrent writers, network storage, Windows, GUI.
* I did not truncate checkpoints or change inputs between restarts; those record claims are unverified by me.

## Recommendation

Keep the change isolated, as the record says. Before any proposal: track delivery per frequency (or per consumer), not per polarization, so that any failure after the first delivered cut carries the discard signal; decide whether memory failures and consumer exceptions should carry it too; and state in the caller contract that a streamed consumer must discard on any error, with or without the message.

Evidence: branch `claude/stoic-johnson-3i6k4f`, directory `audits/claude-2026-12-20/ghost-2d-g2d-0027-review/`.
