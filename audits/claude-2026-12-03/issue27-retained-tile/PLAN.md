# Issue #27: plan, written before opening Codex's raw results

Written after reading issue #27, the witness `README.md` and `witness.py` at 653e7ef, and production code on main 36cbcfe
(`compressed/runtime.py`, `compressed/memory.py`, `compressed/operator.py`, `compressed/polarization_cache.py`,
`execution/memory_budget.py`). Not yet opened: `observed.json`, `two-frequency-9gib.json`, `RELEASE_REVIEW.md`.

Host: one Linux container, 4 logical CPUs, about 15 GiB RAM. No Windows, no 32 GB host.

## Hypotheses

H1. With desktop defaults the tile allowance is automatic: worker booking minus the largest non-storage phase workspace of the
    worker's memory plan (`planned_storage_bytes`). The booking itself is built from a sampled storage forecast
    (`sample_operator`, 4 tiles per separation band, safety on top). So the allowance is roughly "safety x sampled operator of
    whichever polarization was sampled", not a measured requirement.
H2. The forecast that sets the booking describes one polarization's operator. For a magnetic film the other polarization's
    operator is larger (different material equations), or it is stored while the first is still charged to the same cap. Either
    way the second polarization is the one that overruns.
H3. The allowance differs between replays because a live measurement (process RSS or available RAM) enters the plan or the
    reservation inside the worker.
H4. After the first polarization is assembled its exact payload is known. The ratio actual / forecast for that polarization is a
    cheap predictor for the second; a direct sample of the second polarization's tiles before launch is another.

## What I will measure

1. Trace, by instrumentation of a scratch copy of main (no production change): booking -> `ledger.stable()` -> recorded plan ->
   `storage_budget()` -> `StreamedOperator.budget`, per polarization, with the forecast `operator_bytes` /
   `operator_allowance_bytes` and the final payload of each operator. To learn the final payload where the cap stops it, rerun
   the same worker with a larger booking.
2. Ring (Codex fixture, 5,184 panels, 10,368 unknowns, 3.0 and 3.06 GHz, 180 angles, both polarizations, 4 CPUs, 9 GiB):
   isolated worker at 3.0 and at 3.06 GHz with the two-worker booking; full two-frequency sweep through `run_fresh`.
3. Held-out fixture (mine, chosen now): the open two-turn spiral film from the PR 26 review (`spiral.py 5100 3.0 -0.2 1.3 -0.1`,
   10,202 unknowns), explicit Compressed, 9.0 and 9.18 GHz (same 2% step), 4 CPUs, 9 GiB. I do not know whether it fails.
4. Control (two Compressed workers already finish): the S-shaped film of the admission review at 1,500 panels, 9 and 9.5 GHz,
   3 GiB, 4 CPUs. If main no longer funds two workers there, I will raise the budget until it does and say so.
5. Reference fields: sequential Dense on the same mesh (Automatic for the two large films).

Recorded per run: total wall including failed attempts and parent retries, time to first published field, peak process-tree
RSS (1 s sampling), which process published each frequency (worker or parent), retries/deferrals, quality gate, and
max over angles |F - F_ref| / max|F_ref| per polarization.

## What counts as a useful fix

A candidate must, on the ring and on any held-out case that fails on main:
- cut the time spent in attempts that do not publish by at least 80%, and
- finish the sweep no slower than 1.10 x the sequential explicit-Compressed sweep at the same budget, and
- keep peak process-tree RSS inside the 9 GiB budget, and
- leave the `store_tile` cap check, the RAM ledger checks and the quality gate untouched (no relaxed tolerance, no raised cap
  without matching booking), and
- give fields within 1e-9 of sequential Dense per polarization.
On the control it must still fund two workers, finish within 10% of main's wall time, and match main's fields to 1e-12.

Three candidates will be compared where the trace allows: (A) book enough for a viable worker (pool may then be unfunded and
the sweep sequential); (B) decline before assembly, in the planner or at worker start; (C) decide after the first polarization.
A predictor only counts if it is right on ring, held-out and control with no false refusal on the control.

Decision rule: integrate if one candidate meets all criteria on all three fixtures; gather one measurement if exactly one named
quantity is missing; close if the failure is not predictable below the cost of the attempt, with the reason.

Single runs unless stated; differences under 10% are noise.
