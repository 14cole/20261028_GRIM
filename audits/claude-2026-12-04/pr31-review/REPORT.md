# Independent review of PR #31: Dense recovery after a certified Automatic stall

Date 2026-12-04. Product `1f64447` (branch `codex/ghost-certified-dense-reprice-2026-12-04`), baseline `main` `5d39208`,
both run from `git archive` exports. Plan and decision rule: `PLAN.md`, committed in `e97b013` before the physical runs.
Nothing here is integrated; main and the PR branch are unchanged.

## Verdict

**Merge after one fix.** The recovery does what it claims on every physical case I ran, through the normal public runner.
One source regression needs a reorder of two `except` clauses and a test before merge.

## The fix that is needed

In the per-mesh backend loop of `twod/adaptivity.py`, the PR adds `except (ValueError, OSError)` ahead of the existing
`except (MemoryError, BackendNumericalError, np.linalg.LinAlgError)`. `numpy.linalg.LinAlgError` is a subclass of
`ValueError`, so it is now caught by the new clause and re-raised. On main the same error falls through to the next
admitted backend.

| Tree | Compressed raises `LinAlgError`, Dense is admitted next | Attempts |
|---|---|---|
| main `5d39208` | job completes | P2 compressed → dense, P3 compressed → dense |
| product `1f64447` | **raises `LinAlgError`** | P2 compressed only |

Witness: `witness_linalg.py` (a synthetic controller test built on the PR's own test harness). Fix: put the existing
clause first, or exclude `LinAlgError` from the new one, and add this case to `tests/test_certified_dense_retry.py`.
I did not find a physical job that raises `LinAlgError` from Compressed, so I cannot say how often users would meet it.

## Physical results

Certified Automatic through `run_fresh` with `EFFICIENT_DEFAULTS`, automatic density, 180 monostatic angles, both
polarizations, one fresh process per run, wall time and peak process-tree memory sampled from outside.

### New path: recovery, fields, memory, ledger

| Job | Grant | Outcome | New recovery used | Fields vs funded Dense, same mesh (TE / TM) | Wall | Peak RAM |
|---|---|---|---|---|---|---|
| Tilted strip, 382 GHz | 5.25 GiB | published, certified, 4,852 P3 panels | P2 9,704 and P3 14,556, both admitted | 1.6e-16 / 9.7e-15 | 452 s | 5.08 GiB |
| Tilted strip, 382 + 383 GHz in one interpreter | 6 GiB | both published, certified | all four meshes admitted | 382 GHz: bit-identical | 803 s | 5.35 GiB |
| Tilted strip, 382 GHz | 4.00 GiB | refused, no field | P2 9,704 and finer P2 13,384 admitted; P3 declined (4.89 GiB) | — | 493 s | 3.64 GiB |

- The Dense forecast recorded for the second frequency equals the first (4.89 / 4.90 GiB against a 6 GiB budget), and
  the job stayed under its grant with the first result retained. That is the "correct request is charged" check.
- The two single-frequency rows are my reruns of Codex's archived cases. Codex reports 4.986 GiB peak and certification
  at 5.25 GiB, and a 3.627 GiB peak with refusal at 4.00 GiB. Mine agree: 5.08 and 3.64 GiB, same outcomes, same panel
  count. Codex's `EVIDENCE.zip` at `111f88b` does not hold those two runs' raw files, so this is a comparison of my runs
  with their reported numbers, not file against file.
- At 4.00 GiB the finer quadratic Dense matrix (forecast 3.86 GiB) was admitted and the job peaked 0.36 GiB under the
  grant. Codex reports 4.19 GiB for the same allocation before the guard was added; I did not rerun the pre-guard build.

### Jobs that should not change

| Job | Grant | Stock | Product |
|---|---|---|---|
| Chevron, 410 GHz (Compressed succeeds) | 6 GiB | published | bit-identical fields, 242 s, 2.43 GiB, no recovery |
| Pentagon, 500 GHz (ordinary Dense fallback) | 13 GiB | published | bit-identical fields, 545 s, 8.29 GiB, no recovery |
| Dielectric cylinder, 100 GHz (added after plan) | 6 GiB | published, 141 s, 1.84 GiB | published, 147 s, 1.84 GiB, fields within 1.1e-15, no recovery |
| Nested two-material pentagon, 18 GHz | 13 GiB | refused, condition 3.54e6 | same refusal |
| Dielectric cylinder, 200 GHz | 6 GiB | refused at entry | same refusal |

No refusal became a publication.

### Pentagon at 5.25 GiB: unstable on both trees, not caused by the PR

| Run | Tree | Outcome | Wall | Peak RAM |
|---|---|---|---|---|
| 1 | stock | published | 544 s | 5.06 GiB |
| 2 | stock | **lost** | 1,749 s | **5.53 GiB** |
| 1 | product | **lost** | 1,629 s | **5.34 GiB** |
| 2 | product | published | 561 s | 4.99 GiB |
| 3 | product | **lost** | 1,794 s | **5.57 GiB** |

On this job Dense is already in the admitted list, so the new recovery is not involved. Every lost run failed in the
ordinary cubic Dense fallback with "Dense disk residual workspace no longer fits the remaining solve RAM budget"
(recorded by `--trace`). The controller then restarted finer, and the request ran a second time, which is why lost
runs take three times as long. The two published runs (one stock, one product) end on the same 4,856-panel mesh and agree to 4.1e-16.

Two consequences:

- My plan criterion "peak RAM at or below the grant in every product run" **failed** on two product runs. Stock fails
  it the same way, on the same path. Under my decision rule this is not a hold, because the rule is about the new path;
  I am reporting the miss rather than hiding it.
- This is the stock defect Codex already described at 4.95 GiB: ordinary Dense can allocate the matrix before the spool
  check refuses. It is a real user-facing problem (a job that passes or fails on repetition, and exceeds its grant by up
  to 0.32 GiB) and it is not fixed by this PR.

## Tests

`tests/test_certified_dense_retry.py`: 11 passed. `tests/test_dense_retry_matrix_admission.py`: 5 passed. I did not run
the full suite.

## Weaknesses

- **No multi-region job reached the new path.** The 200 GHz dielectric was refused at entry and the 100 GHz one never
  stalled. The region guard, the already-available-matrix guard, the optional paired allocation and the protected
  worker booking are covered only by Codex's unit tests, which I ran but did not write.
- **The two-frequency run is one sweep**, tilted strip only, serial.
- **All recoveries are on one geometry family** (the tilted strip) in this review; the pentagon and untilted strip
  recoveries were on the research overlay earlier today, not on `1f64447`.
- **Single runs** except the 5.25 GiB pentagon. That job shows outcomes near a grant can flip between runs.
- **Linux only**: x86-64, glibc 2.39, Python 3.13.18, NumPy 2.4.6, SciPy 1.17.1, 4 logical CPUs, 15 GiB container.
  No Windows, macOS or 32 GB desktop run by me.
- I read Codex's handoff, plan, report and the PR diff before writing my plan, and ran the `LinAlgError` witness before
  it. The dielectric 100 GHz pair, the pentagon repeats and the two strip reruns were added after the plan.

## Requested next steps for Codex

1. Reorder the `except` clauses (or exclude `LinAlgError`) and add the witness case as a test; then merge.
2. Fix the ordinary Dense pre-spool allocation separately. The 5.25 GiB pentagon is a ready reproducer on stock: two of
   five runs across both trees published, three lost, and the lost runs exceeded the grant.
3. Record the reason when an ordinary Dense candidate is rejected. The first lost run showed only "candidate rejected";
   I needed a wrapper to learn why.
4. Find one multi-region job that stalls, so the region guard gets a physical run.

## Reproduce

```
S=<scratch dir>; mkdir -p $S/main5d $S/prod
git archive 5d39208 tools/GHOST | tar -x -C $S/main5d; git archive 1f64447 tools/GHOST | tar -x -C $S/prod
python witness_linalg.py $S/main5d; python witness_linalg.py $S/prod
S=$S ./run_all.sh; S=$S ./run_repeat.sh; S=$S ./run_diel.sh; S=$S ./run_strip.sh
python score.py ../dense-reprice-check/results/strip382_6_dense.npz results/strip382_525_prod.npz results/strip2f_6_prod.npz
python score.py results/diel100_6_stock.npz results/diel100_6_prod.npz
```

Raw records: `results/*.json` (outcome, meshes, backends, `dense_retry`, `trace`), `results/m_*.json` (wall, peak RAM),
`results/*.npz` (fields), `results/log_*.txt`.
