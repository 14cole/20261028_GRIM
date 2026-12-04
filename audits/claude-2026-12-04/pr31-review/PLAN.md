# Independent review of PR #31 (per-mesh Dense recovery), product commit 1f64447

Written 2026-12-04. Baseline main 5d39208; product 1f64447; Codex evidence branch at 111f88b. Both trees run from
`git archive` exports. Main and the PR branch stay unchanged by me.

Disclosure of order: I read Codex's HANDOFF.md, PLAN.md and REPORT.md and the product diff before writing this plan, and
ran one synthetic source-level witness (`witness_linalg.py`) while reading. I have not opened EVIDENCE.zip. The physical
runs below had not started when this was committed.

## Source finding already in hand

`numpy.linalg.LinAlgError` is a `ValueError`. The PR adds `except (ValueError, OSError)` ahead of the existing
`except (MemoryError, BackendNumericalError, np.linalg.LinAlgError)` in the per-mesh backend loop, and that new clause
re-raises. Witness: with Dense already in the admitted retry order and Compressed raising LinAlgError, main completes on
Dense; 1f64447 raises. This is a change to a shipping fallback outside the PR's stated scope.

## Physical checks (certified Automatic, public runner `run_fresh`, 180 angles, both polarizations, one job at a time,
## external process-tree RSS sampling at 50 ms; host 4 logical CPUs, 15 GiB container)

1. New grant on the conductor pentagon, 500 GHz: 5.25 GiB, stock and product. My research-overlay run at 6 GiB peaked at
   5.38 GiB, above 5.25, so this grant tests the new allocation check directly.
2. Material geometry of mine: homogeneous lossy magneto-dielectric pentagon, automatic density, 200 GHz, 6 GiB, stock and
   product. If the recovery fires, a funded Dense reference on the same final mesh follows.
3. Ledger: tilted strip, two frequencies (382 and 383 GHz) in one request at 6 GiB on the product. The first frequency's
   retained result must not be charged to the second frequency's Dense recovery, and the grant must still hold.
4. Controls on the product: chevron 410 GHz at 6 GiB and pentagon 500 GHz at 13 GiB (attempt list and fields against my
   stock runs); nested two-material pentagon 18 GHz (refusal).
5. Product test files, each run separately with a timeout.

## Criteria

- A recovery counts only if the step record shows `dense_retry` admitted and Dense executed on the stalled mesh.
- Recovered fields within 1e-9 of funded Dense on the same final mesh, quality gate and mesh certification passed.
- Peak process-tree RSS at or below the grant in every product run. Any excess is reported as a finding with its size.
- Two-frequency run: both frequencies publish; 382 GHz fields within 1e-9 of the single-frequency Dense result.
- Controls: identical attempt lists and bit-identical fields; refusal unchanged.
- If a fixture never reaches the new path, that is reported as the outcome, not rerun at tuned settings.

## Decision rule

- Merge: all criteria pass and the LinAlgError finding is fixed or shown harmless.
- Merge after fix: physical criteria pass; the LinAlgError regression is real and needs a one-line reorder plus a test.
- Hold: a product run exceeds its grant on the new path, publishes a wrong field, or overrides a refusal.

Not covered: Windows, macOS, a 32 GB desktop, worker-booked or HPC schedules, explicit disk-storage overrides.
