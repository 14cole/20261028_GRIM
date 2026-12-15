# Independent review: GHOST 2-D PR #65 (incidence validation, Windows coverage) and PR #66 (inverse workspace)

Date 2026-12-15. Reviewer worked only in detached scratch worktrees and this audit folder. No product branch, PR or main was changed; nothing was merged.

## Verdicts

| Item | Verdict | One-line reason |
|---|---|---|
| PR #65 `127941b` | **Approve** | Closes N63-1 and N61-3 exactly; valid queries unchanged bit for bit; cost about 1 µs per query. |
| PR #66 `cd467c8` | **Approve** | Every result is bit-identical to main; memory falls 6–13 % where inverse blocks are high rank and is unchanged elsewhere; no time change; no protection weakened. |
| #65 + #66 together | **Compatible** | Clean merge, 169 tests pass flags off and on, 63 geometries bit-identical to main. |
| Merge order | Either. Suggested #65 first (smaller, test-only risk), then #66. | The two touch disjoint files. |

No new defect was found in either PR. Everything listed under "Findings" is low severity or informational.

## Revisions and host

| What | Revision |
|---|---|
| main | `1b0771fd844e198853ee5ecece856f9114b289f7` |
| PR #65 head | `127941b3a01572b5f8f15f60a08dbd9edf93719d` (open draft, base = main) |
| PR #66 head | `cd467c850c7d46a71d357a8d5122988427fe0b2a` (open draft, base = main) |
| Combination | local throwaway merge of both heads onto main (never pushed) |

Host: Linux x86-64 container, 4 cores, about 15 GiB RAM, Python 3.13, NumPy 2.4.6, SciPy 1.17.1. One BLAS thread unless stated.
The container was paused and restored by its host at least once during the work; timing data were checked for gaps and the affected comparison was repeated (section 4.3).

**Windows was not executed by me.** Windows statements below come from reading the logs of the two CI runs (`ci/`).

## 1. PR #65

### 1.1 What changed

* `elements_touching` raises `IndexError('Node IDs must be nonnegative.')` when the smallest requested ID is negative, before either incidence layout is indexed.
* The Windows workflow step that compares native direct flux with flag-off dense LU lost its `if: matrix.projection == '1'` condition, so both jobs run it.
* One new test.

### 1.2 Evidence (`scripts/u65.py`, `raw/unit/u65_*.json`)

2,000 random meshes (779 fixed-width, 1,221 variable-width incidence tables), 8 valid query forms each (int64, int32, uint8, uint64, list, tuple, reversed view, repeated IDs), compared with brute force.

| Check | main | PR #65 | combined |
|---|---|---|---|
| 16,000 valid queries wrong | 0 | 0 | 0 |
| Digest of all valid answers | `6173dd1e…` | identical | identical |
| 19 kinds of invalid query × 2,000 meshes rejected | no | **all, with IndexError** | all |

What main did with negative IDs (now fixed):

| Query | main, fixed-width table | main, variable-width table |
|---|---|---|
| single −1 | silent wrong answer, 779/779 | ValueError |
| −n, a later group negative | silent wrong answer | silent wrong answer |
| mixed valid + negative, reversed view, repeated | silent wrong answer | mostly ValueError, sometimes silent |
| uint64 ≥ 2^63, negative float | silent wrong answer | ValueError |
| int8 negative | silent wrong answer, 756/779 | silent wrong answer |

Out-of-range high IDs, `int64` minimum and NaN already raised `IndexError` on main and still do.
Empty queries return an empty mask on both.

Overhead on a 20,000-node mesh: 2.2 → 3.1 µs for a 40-ID query, 74.5 → 78.8 µs for a 20,000-ID query. A solve makes far too few such calls for this to register; the 63-geometry comparison (section 3) shows identical results and the unit suite time is unchanged.

### 1.3 Windows (log inspection only)

Run 49477993966, both jobs on the merge of `127941b` into `1b0771f`, image windows-2022:

| Job | Tests | Skipped | `native_flux_used` | Peak error vs dense LU (VV / HH) |
|---|---|---|---|---|
| projection 0 | 165 OK | 0 | true | 6.39e-12 / 4.66e-12 |
| projection 1 | 165 OK | 0 | true | 6.39e-12 / 4.66e-12 |

Both jobs print the same 4,160-unknown `apart260` comparison with `direct: true`, backend `cpu_hmatrix`. On PR #66's run (which lacks this workflow change) only the projection-1 job prints it, as on main. So the change does what it says.

### 1.4 Remaining observations (all pre-existing, none blocking)

* Non-integer input is truncated, not rejected: `-0.5` becomes node 0 and passes; `2.7` becomes 2. Strings of digits and booleans are also accepted. Unchanged by the PR.
* A two-dimensional ID array works on the fixed-width path and raises `ValueError` on the variable-width path. Unchanged.

## 2. PR #66 — correctness

### 2.1 Algebra (read against main line by line)

| Step | main | PR #66 | Same mathematics? |
|---|---|---|---|
| Projection | `P = (A^H Q)^H`, then QR of `P^H` | `B = A^H Q` built in 64-column chunks in an owned Fortran-order buffer; QR of `B` in place | yes, `B = P^H` |
| Small SVD | of `R^H` | of `R^H` | identical call |
| Left factor | `Q U_r` | `Q U_r`, then `Q`, `U` released | yes |
| Right factor | `S_r (Z_r^H W^H)` | `W` conjugated in place, `Z_r^H W^T`, rows scaled by `S_r` | yes |
| Woodbury matrix | `[[I, v12 e2],[v21 e1, I]]`, allocated before the right-child solve | same matrix, allocated after both child solves | yes |
| Correction LU | LU of a copy | LU in place, only when the buffer is owned, writable and Fortran-ordered | yes |

The other block classes (dense leaves and the older compressed inverse) have no `project_adjoint`, so they take the unchanged path.

### 2.2 Independent tests (`scripts/u66.py`, `raw/unit/u66_*.json`; each run twice per tree)

| Test | Result |
|---|---|
| `compress_sampled` on 13 matrices × 2 seeds (rank 1 to 384, wide, tall, real, graded spectrum, oscillatory kernel, zero) | Factors **bit-identical** main vs #66 in all 26; spectral error within the requested 1e-10 relative tolerance in every case; exact rank recovered for the exact-rank matrices; left factor orthonormal to 5e-14 |
| Operator returns its adjoint product as a view of a buffer it keeps | Buffer never modified (no in-place use of borrowed data) |
| Read-only source matrix | Works; untouched |
| Zero-rank block | Rank 0, no error, identical |
| Rank above capacity (150 > 64) | `HierarchicalCapacityRejected` on both |
| Forced SVD driver failure → `gesvd` retry | Same factors on both; error 7e-15 |
| `MemoryError` injected at every accounting step (15 on main, 16 on #66) | Always propagates; nothing swallowed |
| `KeyboardInterrupt` at every cancellation checkpoint (6) | Always propagates; block usable afterwards |
| `factor(consume=True)` on owned-F, owned-C, view, slice, read-only, complex64, real, 1×1, empty, NaN, singular | In place only for owned + writable + Fortran buffers; every other case copies and leaves the caller's array untouched; NaN → `ValueError`, singular → `LinAlgError` as on main |
| `factor()` without `consume` | Never touches the input (unchanged) |
| Whole inverse, synthetic operator, n = 1,500 / 2,603 / 4,000, tolerances 1e-8 and 1e-10 | Ranks, retained bytes, and forward / transpose / adjoint solves **bit-identical**; errors vs dense solve 1e-9 at 1e-8 and 1e-11 at 1e-10 on both |
| Retained-storage cap at 0.25–0.999 of the needed bytes | `MemoryError` every time; builds at exactly 1.0. Same on both |

### 2.3 Accounting and memory protection (`scripts/u66b.py`, `raw/unit/u66b_*.json`)

Each ledger step was wrapped so that tracemalloc measures the real growth inside it and compares it with the declared figure.

| Question | Answer |
|---|---|
| Any step allocating more than it declares (beyond 16 KiB of object overhead)? | None, on either tree, in five synthetic systems up to n = 6,000 and rank 144 |
| Accounted build peak ≥ traced peak? | Yes in all five, both trees |
| Is the delayed Woodbury allocation still admitted? | Yes: one step declares `16((r+s)² + 2rs)` after both child solves; measured ≤ 83 % of declared |
| Is the retained-storage check still before the work? | Yes, `check_storage` for the correction precedes the right-child solve, unchanged |
| Is the LU step still charged as if it copied? | Yes (`2 × nbytes` with the input counted live). Conservative; real growth is now about 6 % of declared instead of 36 % |
| Were any thresholds, ranks caps or integrity checks changed? | No. The 1,024 cluster cutoff, 2,048 rank cap, tolerances and RAM forecast code are untouched by the diff |

End-to-end budget behaviour, bridge60 with an explicit RAM budget (`raw/memory_limit/`):

| Budget GiB | main | PR #66 |
|---|---|---|
| 0.35, 0.37, 0.39 | refused, same step, same figures | refused, same step, same figures |
| 0.41 | refused (retained-storage cap) | refused (same) |
| **0.43** | **refused** (needs 0.121, 0.114 admitted) | **solved**, peak RSS 341 MiB |
| 0.46 to 2.0 | solved, peak 371 MiB | solved, peak 344 MiB |

So admission is identical or marginally more permissive, and the one extra admitted case really does fit (341 MiB against a 440 MiB budget). No under-counted peak was found.

## 3. End-to-end equality (`scripts/gen15.py`, `covsum.py`, `raw/coverage/`)

63 geometries from the earlier reviews (PEC, IBC, dielectric, magnetic, lossy, coated PEC, nested and multiple dielectrics, impedance sheets, bridges and narrow gaps down to 5e-6, rotated and asymmetric bodies, P1/P2/P3, monostatic and bistatic, one and four workers), each solved by main, #66, combined, and main / combined with `GHOST_2D_DIRECT_FLUX=1 GHOST_HMATRIX_PROJECTION_CHECK=1`.

| Comparison | Result |
|---|---|
| #66 vs main, complex fields | bit-identical 63 / 63 |
| combined vs main | bit-identical 63 / 63 |
| combined vs main, both flags on | bit-identical 63 / 63 |
| Ranks, retained bytes, coefficient evaluations, factorization counts, fallbacks | identical in all |
| Worst field difference from dense LU of main (62 cases) | 1.4e-9 (coated egg), same as main |

One case (16,724 unknowns) has no dense reference: the RAM forecast declined dense LU while other jobs were running. That is my harness, not the product; its compressed results are bit-identical across trees.

All-row audit of the combined tree against dense matrices, 24 geometries plus 6 with both flags on (`raw/audit/`):

| Measure | Worst | Note |
|---|---|---|
| Physical all-row backward error | 3.3e-13 | |
| Equilibrated all-row backward error | 5.6e-12 | above 1e-12 in 9 of 30: **pre-existing** (finding E-1 of the previous review of main; results here are bit-identical to main) |
| Field error vs dense | 1.4e-9 | coated egg, pre-existing conditioning |

Stock commands on the combined tree: `benchmark_twod_direct_flux.py apart260 compressed --direct --check-native` → `native_flux_used: true`, peak error VV 6.3e-12 / HH 4.7e-12, identical digits to main; `benchmark_twod_asymmetric.py foil2 audit` → passes, peak error 9.2e-13 / 5.3e-13.

Unit suites (`raw/suites/`), all OK, none skipped:

| Tree | Flags off | Both flags on |
|---|---|---|
| main | 164 | 164 |
| PR #65 | 165 | 165 |
| PR #66 | 168 | 168 |
| combined | 169 | 169 |

## 4. PR #66 — memory and time

### 4.1 Peak process memory, fresh processes, alternating order (`scripts/bq.py`, `raw/timed/`)

Peak RSS in MiB. "Reproducible" means every candidate run is below (or above) every main run.

| Case | Unknowns | Inverse rank | main | PR #66 | Change | Reproducible |
|---|---|---|---|---|---|---|
| bridge60 (4 pairs) | 4,473 | 460 | 371.0–371.4 | 343.9–344.5 | **−7.3 %** | yes |
| bridge60, both flags on | 4,473 | 460 | 371 | 344 | −7.2 % | yes |
| bridge60, 4 workers | 4,473 | 460 | 467 | 440 | −5.9 % | yes |
| bridge60, P2 | 8,945 | — | 975 | 851 | **−12.8 %** | yes |
| bridge600, 4 workers | 4,479 | — | 475 | 432 | −9.1 % | 1 pair |
| kite24 | 15,322 | — | 1,632 | 1,584 | −3.0 % | yes |
| blob34, 4 workers | 22,007 | — | 4,048 | 3,857 | −4.7 % | 1 pair |
| trap2 | 4,026 | — | 407 | 397 | −2.4 % | yes |
| foil3 | 5,801 | — | 454 | 449 | −1.1 % | yes |
| bridge60, experiment `both` | 4,473 | — | 281 | 279 | −0.8 % | yes |
| foil2, rotated80 (also weighted), sheet192, bodies100mm, tilted60, step, foil2 P3 | 1.8k–12.5k | low | — | — | −0.4 to +0.6 % | no (flat) |
| slabs4 | 5,276 | — | 566.6 | 572.2 | **+1.0 %** | yes |
| foil2, step2, kite34 with 4 workers | 3.6k–21.5k | — | — | — | +2 to +5 % | no (4-worker peaks vary by about 4 % between two main runs) |

Codex's bridge60 figures (360.6 → 333.9 MiB, −7.4 %, ranks 460 and 456, identical amplitudes) are confirmed: I measure 371.2 → 344.2 MiB, −7.3 %, same ranks, identical fields. The absolute offset of about 10 MiB is my wrapper.

In all 24 configurations fields, ranks and retained bytes are bit-identical.

### 4.2 Where the saving comes from, and why it does not generalise

Largest traced growth inside each step, synthetic system n = 6,000, rank 144:

| Step | main MiB | PR #66 MiB |
|---|---|---|
| projected QR | 22.1 | 0.5 |
| block output (left, and right on main) | 20.5 | 6.6 |
| right output (new step) | — | 6.7 |
| correction LU | 1.27 | 0.14 |
| projection itself | unchanged | unchanged |
| small SVD | unchanged | unchanged |

Whole-construction traced peak: −13.9 % (n = 4,000, rank 144), −9.9 % (n = 6,000, rank 144), −4.1 % (rank 72), 0.0 % (rank 31 and 49).

The saving is in three temporary phases of each sampled block. It lowers the process peak only when the peak sits in one of those phases, which needs inverse blocks whose rank is a large fraction of their size (bridges, close contact, P2 on the bridge). On ordinary low-rank geometries the peak is in assembly or elsewhere and nothing changes. Codex's "about 40 % lower temporaries" is consistent with the per-step numbers; "about 20 % lower traced construction" is at the upper end of what I see (0–14 %).

The reproducible +1.0 % (5.6 MiB) on slabs4 has no counterpart in accounted or traced bytes; allocation order changed, so I attribute it to allocator placement. It is small enough to ignore.

### 4.3 Time

| Measurement | main | PR #66 | Reading |
|---|---|---|---|
| 24 configurations above, mean seconds | — | −6 % to +8 % per case | no consistent sign; one to four pairs per case, so individual figures are not significant |
| Stock airfoil at 3 GHz, 8,666 unknowns, 4 workers, 4 alternating pairs | 42.0 s mean (41.1–42.8) | 42.2 s mean (41.2–43.4) | no difference |
| …factorization stage (the only stage that runs changed code) | 5.02 s | 5.04 s | no difference |
| Synthetic inverse build, n = 4,000, rank 144, twice each | 2.0, 1.9 s | 2.0, 1.9 s | no difference |
| Stock airfoil sweep 1–10 GHz, order B A A B | 970.7, 959.3 s | 997.9, 1,040.4 s | **+5.6 %, not attributable to #66** |

The sweep deserves a plain statement. PR #66 was slower in both pairs, and all of the difference is in the `hmatrix_assembly` stage (+7.3 %). The factorization stage, where the inverse is built, is flat (103.8 / 103.7 vs 103.3 / 104.5 s). Assembly executes none of the changed code (`compress_sampled`, `factor`, the build routine are called only from the inverse constructor). The alternating single-frequency test then showed no difference. I conclude host drift, but the sweep alone does not prove it; a repeat on a quiet machine would settle it. All 7,220 complex values and all retry records are bit-identical across the four sweep runs; peak RSS 3,217 vs 3,277 MiB (+1.9 %, within the spread of the two main runs).

No speedup is claimed by Codex and none was found. No slowdown on low-rank ordinary geometries was found.

## 5. Findings, ranked

None is a regression that should block merging.

| ID | Severity | New or pre-existing | Finding |
|---|---|---|---|
| F66-1 | Low | New (limitation of the claim) | The memory reduction is specific to high-rank inverse blocks: −6 to −13 % on bridge cases, −3 to −5 % on two large bodies, flat on ordinary geometries, +1 % on slabs4. The PR text should say so. |
| F66-2 | Low | New (verification gap) | Bit-identity with main is shown on Linux/OpenBLAS only. The right factor now reaches BLAS as a transposed view instead of a copy; another BLAS could round differently in the last bit. Windows CI passes its tolerance-based tests, which is the relevant guarantee. |
| F66-3 | Info | New | `_RangeBlock.project` is no longer called by product code, only by tests. Either keep it as a documented test helper or remove it. |
| F66-4 | Info | New | The evidence field `checks` changes (one more step per sampled block, one fewer per internal node). Nothing consumes it numerically, but saved evidence will differ from main. |
| F66-5 | Info | New, benign | With a tight explicit budget one case is admitted that main refuses (0.43 GiB). Real memory use supports the admission. |
| F66-6 | Info | Pre-existing | The LU step is charged at twice the matrix size even when it now runs in place; the leaf LU still copies. Conservative, costs a little admissible headroom. |
| F65-1 | Info | Pre-existing | Non-integer node IDs are truncated instead of rejected (`-0.5` → 0). |
| E-1 | Low | Pre-existing | Equilibrated all-row error above 1e-12 in 9 of 30 audited cases (max 5.6e-12); coated egg fields 1.4e-9 from dense. Unchanged by either PR; out of scope per the handoff. |
| S-1 | Info | Measurement | Airfoil sweep +5.6 % wall for #66, entirely in a stage that does not run changed code; not reproduced in the controlled alternation. |

## 6. Limitations of this review

* Windows and macOS were not run. CI logs were read, not reproduced.
* Largest system solved: 28,402 unknowns (airfoil 10 GHz, 4 workers). The 22k cases have one pair each.
* Four-worker peak-memory comparisons are noisy (about 4 % between identical main runs); conclusions about memory rest on one-worker runs.
* The shared container was paused at least once. Timing conclusions rest on alternating fresh-process pairs, not on the sweep.
* Synthetic allocation measurements use tracemalloc, which sees NumPy buffers but not LAPACK's internal workspace.
* The block-level stand-in operator in `u66b.py` allocates its own conjugate copies, so its "final phase peak" is dominated by the stand-in for all but one shape; the per-step table uses the real `HMatrixOperator` and is the reliable one.
* The HH reconstruction retries and coated-body conditioning were not re-investigated (out of scope).

## 7. Worthwhile next computational steps

1. Consume the leaf LU buffer too (`system.factor(raw)` still copies an owned block), and charge in-place LU at its real cost. Small gain per leaf, but it also frees admissible headroom.
2. The remaining peak of a sampled block is the projection plus the `gesdd` workspace of the small SVD. Reusing one projection buffer across blocks of the same level, or `lwork`-bounded `gesvd` for large ranks, is the next lever.
3. On ordinary geometries the process peak is in assembly, not the inverse. Any further memory work should start from a per-stage peak profile of foil2 and slabs4 rather than from the inverse.
4. Reject non-integer node IDs in `elements_touching` (one dtype check).
5. Add a CI assertion that fields from the flag-off and flag-on jobs agree, since both now run the native comparison.

## 8. Reproduce

`R` is a scratch directory with detached worktrees `t/main`, `t/p65`, `t/p66`, `t/comb` and the scripts in `s/`.

```
python3 s/u65.py  R/t/p65/tools/GHOST out/u65_p65.json
python3 s/u66.py  R/t/p66/tools/GHOST out/u66_p66.json
python3 s/u66b.py R/t/p66/tools/GHOST out/u66b_p66.json
python3 s/gen15.py OLD_SCRATCH R          # writes the case lists
bash s/trun.sh s/lt2.txt 1 out/t2 bq.py   # alternating memory/time, serial
python3 s/t2sum.py out/t2 out/t2sum.json
bash s/trun.sh s/lcova.txt 2 out/cov ; bash s/trun.sh s/lcovb2.txt 4 out/cov
python3 s/covsum.py out/cov out/covsum.json
bash s/trun.sh s/laud_comb.txt 2 out/aud aud63.py
bash s/trun.sh s/lram.txt 1 out/ram ; bash s/trun.sh s/lram2.txt 1 out/ram
bash s/sweepall.sh ; python3 s/swsum.py out/sw out/sw/summary.json
bash s/ut13.sh comb ut_comb_on GHOST_2D_DIRECT_FLUX=1 GHOST_HMATRIX_PROJECTION_CHECK=1
```
