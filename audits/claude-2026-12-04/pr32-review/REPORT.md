# Independent review of PR #32: ordinary Dense allocation check and rejection reasons

Product `56940a9`, base `main` `0d0ffcb` (PR #31 merged), both run from `git archive` exports. Plan and decision rule:
`PLAN.md`, committed in `efd0fff` before any run. Runs 2026-12-04/05. Nothing is integrated; no branch of Codex's changed.

## Verdict

**Merge.** All four criteria in my plan passed. I tried to break the new check with a near-budget job, neighbouring
grants and my own refusal fixture, and did not.

## A. Near-budget ordinary disk Dense

Certified Automatic through `run_fresh`, `EFFICIENT_DEFAULTS`, automatic density, 180 monostatic angles, both
polarizations, 4 threads, default scratch, one fresh process per run. Wall and peak process-tree RSS sampled from outside.

| Job | Grant | Tree | Outcome | Wall | Peak RAM | Fields vs funded Dense, same mesh (TE / TM) |
|---|---|---|---|---|---|---|
| Tilted strip, 382 GHz | 4.95 GiB | base | **lost**, over grant | 1,429 s | **5.34 GiB** | — |
| | | product | certified, 4,852 P3 panels | 369 s | 4.14 GiB | bit-identical |
| | | product, repeat | certified | 369 s | 4.19 GiB | bit-identical |
| Pentagon, 500 GHz | 5.25 GiB | base | certified | 537 s | 5.04 GiB | 4.1e-16 / 1.4e-14 |
| | | product | certified, 4,856 P3 panels | 530 s | 4.91 GiB | 5.2e-17 / 9.0e-17 |
| | | product, repeat | certified | 523 s | 4.91 GiB | same to 9e-17 |
| | | product, repeat | certified | 529 s | 4.43 GiB | same to 9e-17 |

- Product: 5 of 5 certified, all under grant. Base lost the strip the same way as before (ordinary cubic Dense, "Dense
  disk residual workspace no longer fits"), 0.39 GiB over its grant.
- Base published the pentagon this time. Yesterday the same ordinary path lost it in 3 of 5 runs on `5d39208` and
  `1f64447`, so one base success is not evidence the problem was absent.

What the new check did at the cubic matrix (recorded by an observer around `admit_regional_matrices`):

| Run | New matrix | Process RSS before check | RSS after check | Reclaimed | Result |
|---|---|---|---|---|---|
| strip 4.95, run 1 | 3.157 GiB | 1.833 GiB | 0.301 GiB | 1.53 GiB | admitted |
| strip 4.95, run 2 | 3.157 GiB | 1.854 GiB | 0.343 GiB | 1.51 GiB | admitted |
| pentagon 5.25, runs 1 and 2 | 3.162 GiB | 1.74 GiB | unchanged | none | admitted |
| pentagon 5.25, run 3 | 3.162 GiB | 2.223 GiB | 0.384 GiB | 1.84 GiB | admitted |
| pentagon 5.5 | 3.162 GiB | 2.075 GiB | unchanged | none | admitted |
| pentagon 13 | 3.162 GiB | 1.842 GiB | unchanged | none | admitted |

The gain comes from releasing unused heap before the matrix is allocated, not from refusing anything.

## B. No unnecessary refusal

| Job | Grant | Base | Product | Fields product vs base |
|---|---|---|---|---|
| Pentagon, 500 GHz | 5.5 GiB | certified, 515 s, 5.07 GiB | certified, 523 s, 5.25 GiB | 3.8e-16 / 1.0e-15 |
| Pentagon, 500 GHz | 13 GiB | certified, 495 s, 8.54 GiB | certified, 491 s, 8.25 GiB | bit-identical |
| Chevron, 410 GHz (Compressed succeeds) | 6 GiB | certified, 217 s, 2.33 GiB | certified, 221 s, 2.34 GiB | bit-identical |
| Tilted strip, 382 GHz | 4.00 GiB | not rerun | refused, no field, 434 s, 3.56 GiB | — |

Same final mesh and backend list in every pair; no Dense rejection recorded on any of them. The 4.00 GiB refusal holds
and stays under its grant.

At 5.5 GiB the product peaked 0.17 GiB above base (still under grant). One run each; I cannot say whether it is real.

## C. Rejection reasons, on my own fixture

Chevron at 100 GHz with a 1.2 GiB grant (Automatic prefers Dense, cubic plan is disk-backed), with unrelated memory
allocated in the same interpreter after the request starts. The ballast sizes were found by trial runs.

| Case | Outcome | Reasons recorded |
|---|---|---|
| Clean | certified via Dense | none; usual report |
| 0.75 GiB ballast | certified via Compressed; fields within 1.5e-12 of the clean Dense run | Dense P2 and P3, 100 GHz, coarsening 8, `MemoryError` with the exact text, once each, in metadata and in the Solve report |
| Same, 100 + 104 GHz in one sweep | both certified | four entries, each with its own frequency and degree; none lost or merged |
| 0.9 GiB ballast | `MemoryError` (nothing fits) | every Dense refusal attached to the error, including the new pre-allocation message, each with degree and coarsening |
| 0.75 GiB ballast, cancelled at 25 s (after the first refusal) | `InterruptedError`, usual message | none attached |
| Base, 0.75 and 0.9 GiB ballast | same outcomes as product | feature absent |

Base refuses Dense under the same ballast, so charging unrelated memory to the only request in an interpreter is
existing behaviour and not introduced here.

## Cross-score against Codex's data (opened after my runs)

Codex's final-head 4.95 GiB strip (`final-head/strip495/case.npz` at `f7f3c3f`) against my product run: TE 6.1e-17,
TM 6.8e-17, same 4,852 panels. Their peak 4.11 GiB, mine 4.14 / 4.19. Their base failure 1,228 s at 5.30 GiB, mine
1,429 s at 5.34 GiB. I did not open their other rows.

## Tests

`test_adaptive_rejection_diagnostics` 1 passed, `test_dense_retry_matrix_admission` 11, `test_certified_dense_retry` 12,
`test_frequency_scratch_admission` 10. Full suite not run.

## Weaknesses and not checked

- **The new check never refused anything in a full-size run.** Its refusal path fired only on my small fixture. I have
  no case where it refuses a matrix that would in fact have fitted, and none where it should have refused and did not.
- **Shared interpreter (two requests at once): not checked.** The request-owned accounting for concurrent solves is
  covered only by Codex's unit tests.
- **Worker-deferred run: not reached.** With two workers requested the sweep still ran sequentially.
- **Recovery manifest (`run.json`) and the GUI error text: not checked**; I read results through the Python entry only.
- **Ordinary versus freshly repriced attempts:** not compared in new runs. Yesterday's repriced strip run at 5.25 GiB and
  today's ordinary strip run at 4.95 GiB both match the same funded Dense file (9.7e-15 and bit-identical).
- Two geometries, conductors only, Linux only (x86-64, glibc 2.39, 4 CPUs, ~15 GiB, Python 3.13.18, NumPy 2.4.6,
  SciPy 1.17.1). No Windows, macOS or 32 GB desktop.
- The small C runs and trials overlapped the first long run (base strip at 4.95 GiB); its wall time is inflated. Peak
  memory is per process tree and unaffected.
- I read the handoff, the PR description and the source diff before writing the plan.

## Suggestions (not blocking)

1. Add a physical multi-request test for the shared-interpreter accounting.
2. The progress line "Adaptive candidate rejected: …" now carries the reason; consider the same for the terminal
   message, which still leads with the last failure rather than the first Dense refusal.

## Reproduce

```
S=<scratch dir>; mkdir -p $S/main0d $S/p32
git archive 0d0ffcb tools/GHOST | tar -x -C $S/main0d; git archive 56940a9 tools/GHOST | tar -x -C $S/p32
S=$S ./run_a1.sh; S=$S ./run_a2.sh; S=$S ./run_a3.sh; S=$S ./run_c.sh
python cert.py $S/p32 results/chevron.geo 100 results/c_interrupt_p32 --budget 1.2 --ballast-late 0.75 --interrupt-after 25
python summ.py -v
python score.py ../dense-reprice-check/results/strip382_6_dense.npz results/strip495_p32.npz results/strip495_p32_r2.npz
python score.py ../pr31-review/results/pent500_13_prod.npz results/pent525_p32.npz results/pent525_p32_r2.npz results/pent525_p32_r3.npz results/pent525_base.npz
python score.py results/pent13_base.npz results/pent13_p32.npz; python score.py results/chev6_base.npz results/chev6_p32.npz
```

Raw records: `results/*.json` (outcome, meshes, backends, `admissions`, `dense_mesh_rejections`, `trace`),
`results/m_*.json` (wall, peak RAM), `results/*.npz` (fields), `results/*.report.txt` (Solve report text).
