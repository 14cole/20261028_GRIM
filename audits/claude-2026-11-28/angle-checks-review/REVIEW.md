# Independent review of PR #7 (reconstructed-angle checks and setup cleanup)

- **Candidate:** `codex/ghost-angle-checks-cleanup-2026-11-28` at `97de9b2` (commits `555cbe7`, `b9b3690`, `97de9b2`). **Baseline:** `main` at `c11417f`.
- **Method:** my own fixture and scripts on exports of both commits, then Codex's archive (`834e6be`). The candidate was not modified and nothing was merged into this branch.
- **Recommendation: merge.** The accuracy repair does what it says on every case I built: it closes a real acceptance gap in main, recovers when recovery is possible, and returns nothing when it is not. Production output is unchanged. I found no defect. Limits and two observations are at the end.

## Fixture

A PEC lobed ellipse (0.32 m long) and a lossy dielectric rod at 1.5 GHz, specified P1 mesh, 5,760 unknowns per polarization, 360 monostatic angles (1° steps), both polarizations, forced Compressed, automatic right-hand-side compression, two threads. Small in wavelengths and heavily sampled, so the hierarchical operator is used and the angles span a low-rank space: of 360 angles, 60 (TE) and 58 (TM) were actually solved and the rest reconstructed, in batches of 256 and 104 with the basis reused across batches.

## 1. Every reconstructed column, checked independently

`angle_checks.py` captures each batch of the real solve and recomputes, with its own formulas and none of the factor's error routines: the residual on the retained operator (physical and scaled units), and the residual on exact rows evaluated fresh from the coefficient oracle, for the operator's own sample rows and for 96 other rows the solver never sampled. The stored sample rows equal the freshly evaluated ones exactly.

| Budget | Batch widths per polarization | Columns checked | Largest exact-row error, sampled rows | Largest on rows never sampled | Columns over 1e-12 |
|---|---|---|---|---|---|
| none | 256, 104 | 720 | 7.0e-14 | 5.4e-14 | 0 |
| 0.60 GiB | 128, 128, 104 | 720 | 1.9e-13 | 2.8e-13 | 0 |
| 0.45 GiB | 11 × 32, 8 (all solved directly) | 720 | 1.9e-13 | 2.8e-13 | 0 |

Retained-operator errors were at most 3.6e-16. The same holds on main: in ordinary production the reconstructed columns were already accurate; the gap is in what main would accept, shown next.

## 2. A case a basis-only check passes

`controlled.py` takes over at the first real batch (real factor, real 256 plane-wave columns) and injects a discrepancy between the retained operator and its exact rows, `residual += eps·(wᴴx)`, with `w` and `eps` chosen so that all 47 basis solutions stay under the limit (largest 8.2e-13) while 39 of the 256 requested columns exceed it (largest 1.37e-12). Each case ran in its own process on each version.

| Case | main (`c11417f`) | Candidate (`97de9b2`) |
|---|---|---|
| Discrepancy never goes away | Returned all 256 columns; 39 above the exact-row limit; no fallback, no rebuild | Direct retry of the batch, one rebuild at a tenth of the tolerance, then `HMatrixRejected`; nothing returned |
| Discrepancy removed by a rebuild | Returned all 256; 39 above the limit | Direct retry, one rebuild, returned 256 columns; largest exact-row error 5.2e-15; old basis discarded |
| Rebuild forced while the second half-batch's new basis is solved, first half's basis retained | Kept the 31 old basis solutions and mixed them with solutions from the rebuilt operator; all columns still passed (retained error 4.5e-14, about 300 times the usual) | Discarded the old basis and solved the 128 columns directly on the rebuilt operator (retained error 1.4e-16) |

Then the same discrepancies left in place while the public solve continued:

| Case | main | Candidate |
|---|---|---|
| Never goes away | Accepted the first batch with 39 bad columns, then failed on a later direct solve; nothing published | Failed on the first batch; nothing published |
| Removed by a rebuild | **Published 720 samples; 39 columns of the first batch were above the exact-row limit** | Published 720 samples; none above the limit |

So main can publish reconstructed angles that fail the exact-row test, and the candidate cannot in these cases. In the unrecoverable case the public solve raises with the usual message offering Dense; it does not fall back silently.

## 3. Production output, memory and time

Two fresh runs per version per budget (`angle_checks.py`), order main, candidate, candidate, main.

| Budget | All 18 numeric columns, all four runs | Peak RSS main / candidate | Right-hand-side stage, main / candidate | Elapsed main / candidate |
|---|---|---|---|---|
| none | bit-identical | 517–519 / 518 MiB | 2.2–2.5 / 2.7–2.8 s | 25.4 / 25.4–26.9 s |
| 0.60 GiB | bit-identical | 388–390 / 386–388 MiB | 2.4–2.5 / 2.6–2.7 s | 34.5–35.3 / 34.5–34.6 s |
| 0.45 GiB | bit-identical | 330–332 / 329 MiB | 5.7 / 5.6–5.7 s | 65.9–67.2 / 65.7–67.0 s |
| 0.35, 0.25 GiB | both refuse before assembly, same message | — | — | — |

- **The added checks cost about 0.3 s in the right-hand-side stage** when reconstruction is active, on a 25 to 35 s job. Elapsed time is unchanged within run spread. That is the only timing statement my host supports.
- **No memory cost is visible.** These timings include my own independent re-checks, which are the same for both versions.

## 4. Cross-check with Codex's archive

- **Archive:** SHA-256 matches; all 165 files pass `SHA256SUMS`.
- **Archived fields:** main and final candidate are byte-identical in all 18 columns at both budgets, and so are their per-column check arrays.
- **Tight-budget rerun on my host** (Codex's `run.py`, 8,240-unknown PEC square, 360 angles, one thread): main and candidate byte-identical at 2.0 GiB (256 + 104) and at 0.80 GiB with a 1.2 GiB address limit (128 + 128 + 104); both refuse at 0.25 GiB with a 0.44 GiB forecast. All 720 reconstructed columns pass its independent check.
- **My rerun against the archived arrays:** complex fields agree to 1.0e-13 of peak (VV) and 2.4e-15 (HH). The stored residual columns differ by up to 29% of their own size, which is expected for quantities near 1e-14 on a different host.
- **Agreement on the controlled case.** Codex: main accepted 58 of 60 columns above tolerance with the basis passing. Mine, by a different construction on a real factor: 39 of 256. Same failure, same repair.
- **One portability note:** `run.py` reads `/sys/fs/cgroup/memory.max` unconditionally and fails on a cgroup-v1 host. I ran a copy with a fallback (`results/codex_large_rerun/run.py`); nothing else was changed.

## 5. The other two commits

- **`b9b3690` (regional weights, mesh preparation).** My 33-region rod farm (lossy and magnetic media, 16 weighted impedance requests per polarization, 240 angles) is bit-identical between main and the candidate in all 18 columns for Compressed and Dense. Recursive metadata key sets of a Dense and a Compressed solve are identical (713 and 1,006 keys), so removing the node diagnostics does not change what a result records. Reading the diff: the per-interface masses equal the old per-request sums provided `robin_alpha_elements` is zero off its interface; the identical outputs are consistent with that, but I did not confirm that the attenuation branch executed on my fixture.
- **`97de9b2` (desktop submission).** Read only; I did not drive the GUI. The checks that used to sit in the Run handler are still enforced by the setup validators it now relies on: CFIE alpha range in `bor_setup`, "at least one observation angle" in `two_d_request`. Two behaviour notes: the worker now receives BoR options after validation rather than the raw widget value, and an empty CFIE field becomes 0 and is rejected by the validator rather than by the handler. No remaining callers of the removed methods.

## Observations, not blocking

- **Stricter means a whole-batch retry.** A single failing reconstructed column now re-solves the entire batch on the hierarchical path (256 solves in my case) where main re-solved nothing. That is the intended trade; it only costs time when something is actually wrong.
- **One near-limit value under injection.** In the "removed by a rebuild" production run, the candidate's second batch, solved on the rebuilt operator with the discrepancy gone, had a largest exact-row error of 9.7e-13, against 1.6e-14 for main's second batch. It passed the 1e-12 limit and no clean run showed anything like it, but I have not explained it.

## Not tested

- Native Windows, the desktop GUI, body-of-revolution paths, bistatic.
- Nonfinite reconstructed columns and the scaled-only failure outside the sampled rows (Codex reports both; I did not build them).
- Systems above 8,240 unknowns; Automatic mesh search on this change (Codex's airfoil run covers it).

## Reproduce

```sh
git archive c11417f tools GRIM_Backend | tar xf - -C /path/main
git archive 97de9b2 tools GRIM_Backend | tar xf - -C /path/cand
GRIM_ROOT=/path/cand python angle_checks.py cand results/prod_cand            # add 0.6 or 0.45 for a RAM cap
GRIM_ROOT=/path/cand python controlled.py cand uncorrectable results/ctl.json  # or correctable, rebuild,
                                                                               # production_uncorrectable, production_correctable
GRIM_ROOT=/path/cand python metadata_keys.py results/keys.json
```

`results/` holds every run's JSON record, all numeric sample columns and the per-column error arrays; `results/host.txt` the host (Xeon, 4 cores, cgroup v1, 16 GiB limit).
