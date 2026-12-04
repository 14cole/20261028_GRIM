# Plan: independent review of PR #32 (ordinary Dense allocation check and rejection reasons)

Written 2026-12-04 before any run. Product `56940a9`; base `main` `0d0ffcb` (PR #31 merged). Both from `git archive`.

## What I had seen before writing this
- Codex's `HANDOFF.md` at `f7f3c3f`, the PR #32 description, and the source diff `0d0ffcb..56940a9` (not the test files).
- Not opened: Codex's `REPORT.md`, any results, logs, fields or scripts on the evidence or hosted-data branches.
- My own earlier runs on `5d39208` / `1f64447` (pentagon at 5.25 GiB lost in 3 of 5 runs on the ordinary Dense path).

## Questions and runs
All runs: certified Automatic through `run_fresh`, `EFFICIENT_DEFAULTS`, automatic density, 180 monostatic angles, both
polarizations, 4 threads, default scratch, one fresh process per run, wall and peak process-tree RSS sampled from outside.

A. Near-budget ordinary disk Dense (the fix)
- Tilted strip 382 GHz at 4.95 GiB: base x1, product x2.
- Pentagon 500 GHz at 5.25 GiB: base x1, product x3.

B. Unnecessary refusal (neighbouring grants base can complete)
- Pentagon 500 GHz at 5.5 GiB and at 13 GiB: base and product.
- Chevron 410 GHz at 6 GiB (Compressed succeeds): product. Tilted strip at 4.00 GiB (must still refuse): product.

C. Rejection reasons, on my own fixture
- A job small enough that Automatic prefers Dense, with unrelated memory held in the same interpreter so the Dense
  allocation is refused, then Compressed succeeds. Reopen the result: metadata and Solve report text.
- The same with two frequencies in one sweep (does each reason carry the right frequency and mesh; is anything lost or
  duplicated when results are merged).
- A run where everything is refused (terminal error must carry the Dense reasons).
- Worker-deferred run (frequency_workers 2) if I can provoke a deferral; reported as not reached otherwise.
- A clean job and an interrupted job: no rejection text, usual report and cancellation.
- Finding the fixture size and ballast for C needs trial runs; those trials are exploratory and will be labelled.

D. Shared interpreter
- Two solves in one interpreter at once, with unrelated memory held: is the unrelated memory charged to a request?
  Attempted only if the public entry supports it without private hooks; otherwise reported as not checked.

## Pass / fail, fixed now
1. A: product publishes in every run, peak tree RSS <= grant, fields within 1e-9 of funded Dense on the same mesh
   (max over angles of |F - F_ref| / max|F_ref|, TE and TM). Base outcome is recorded, not required to fail.
2. B: wherever base publishes, product publishes on the same final mesh with fields within 1e-12, and no Dense
   rejection is recorded. The 4.00 GiB strip still refuses and stays under its grant.
3. C: every recorded reason names the frequency, degree and coarsening of the attempt that was refused, with the exact
   exception text, once. Clean and interrupted jobs show none.
4. Product test files pass.

## Decision rule
- Merge: 1-4 pass.
- Revise: any product run in A exceeds its grant or is lost where the check should have saved it; any unnecessary
  refusal in B; a reason missing, duplicated or attached to the wrong frequency or mesh in C; a wrong published field.
- A criterion I could not exercise is reported as not checked and does not count as a pass.

Host: Linux x86-64, 4 logical CPUs, ~15 GiB. No Windows, macOS or 32 GB desktop.
