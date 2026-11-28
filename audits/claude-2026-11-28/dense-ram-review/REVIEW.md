# Independent review of draft PR #8 (Dense RAM changes)

- **Candidate:** `codex/ghost-dense-ram-review-2026-11-28` at `fd73eb9`, two commits on `main` at `f6e43cf`. I tested exports of `f6e43cf` ("main"), `b889ef6` ("first commit alone") and `fd73eb9` ("candidate").
- **Method:** my own fixtures and scripts, run before opening Codex's result archives. The candidate was not modified; nothing was merged into this branch.

## Decisions

| Commit | Decision |
|---|---|
| `b889ef6` Share immutable monostatic dielectric projection weights with their RHS | **Accept** |
| `fd73eb9` Bound Dense residual-check workspaces by grouping complete RHS columns | **Accept** |

Both are numerically invisible on everything I ran (bit for bit, including sign bits), each lowers peak memory by a resolved amount, and each moves a real allocation-failure boundary. One residual-risk note on the first commit is under "Ownership". Post-factorization batching is a separate decision and was not reviewed; the Windows runner was not executed.

## Fixtures

- **bean:** one homogeneous lossy magnetic body (eps 3.1−0.4j, mu 1.6−0.2j) with an indented, asymmetric, rotated outline. This is the single-dielectric formulation that the first commit changes.
- **bean + PEC ellipse** and **coated core, half PEC and half impedance:** multi-region controls, including a weighted boundary. Neither commit should touch their projection path.
- 4 GHz, specified mesh, one thread, 360 monostatic angles in shuffled order unless stated, both polarizations.

## 1. Public solves: 17 cases, three versions each

Fresh process per run (`job.py`). Every numeric sample column is saved, the result is exported with the production GRIM writer, and the file is reopened and its numeric members saved too.

Cases on the bean: Dense with residuals in memory and on disk (6,144 unknowns); a 257-angle sweep (batches of 256 and 1); batches of 33, 33, 33, 1; right-hand-side compression forced on and off; P2 and P3; hierarchical and tile Compressed; Automatic; a 4 × 120 bistatic grid; two frequencies. Controls: bean + PEC and the coated core, Dense and Compressed.

- **All 17 cases solved on all three versions.**
- **148,820 saved values per version, 11,034 of them reopened complex amplitudes, are bit-identical** between main and each of the other two, in every case. No sign-bit (negative zero) difference anywhere.
- Operator sizes, backends and batch counts are the same on all three.

## 2. Ownership of the plane-wave loads (first commit)

`ownership.py` runs inside a real monostatic batch at P1, P2 and P3. Reference for every projection: the same far-field routine with the load slot emptied, so it walks the geometry.

| Check | main | First commit and candidate |
|---|---|---|
| Ordinary builder returns a writable right-hand side | yes | yes |
| Caller zeroes that right-hand side; projection afterwards | unchanged, bit for bit | unchanged, bit for bit |
| Weighted boundary coefficients: derivative projection vs reference | 2.1e-15 | 2.1e-15 |
| Solver's own right-hand side | writable | read-only, shares memory with both projection weights |
| Writes through the right-hand side, either borrowed view, a fresh slice, `np.asarray`, `np.add.at`, or re-enabling writing on a view | — | all 8 refused |
| Borrowed projection vs ordinary projection | — | bit-identical, single-layer and double-layer, all columns and one column |
| Borrowed projection vs geometry walk | — | at most 2.1e-15 |
| Read-only right-hand side equals the ordinary one | — | bit-identical |
| Slot left by one batch used for other angles, another wavenumber, or an element mask | — | no: each equals the geometry walk exactly |
| Zero density | — | exactly zero |
| Load slot after the solve returns | empty | empty |

**Residual risk, not blocking.** The array that owns the data can switch writing back on (`rhs.flags.writeable = True` succeeds on the owner; NumPy only refuses it on views). I did that deliberately and then doubled one derivative column: the double-layer projection was wrong by 5% to 39%. Nothing in the tree does this (I searched for every place that sets the flag), and every in-place write a solver path could attempt is refused, so the protection holds for the code as it is. It is a convention enforced by NumPy, not a guarantee.

## 3. Dense residual checks (second commit)

`dense_factor_cases.py` builds the production `DenseFactor` directly on fixed matrices and solves many right-hand-side layouts, in separate processes per version.

- **Matrices:** well-conditioned (600 and 3,000), condition numbers 1e10 to 1e17, strongly graded rows, a singular matrix, and a growth family whose first LU solve is inaccurate by a controlled amount.
- **Layouts:** C and Fortran order, every second column of a wider array, reversed columns, reversed rows, read-only, single precision, real, a plain vector, one, two and three columns, zero columns, columns scaled over 300 decades, a nonfinite entry, and widths of exactly two blocks −1, +0, +1, +2 in both orders (the single-column-tail cases).
- **507 cases: 440 returned, 67 refused.** All 880 returned arrays (solutions and per-column relative residuals), every outcome and message, and every event counter are identical between main and the candidate.
- **Near the threshold:** the growth family passes with backward errors from 1e-16 up to 2.9e-13 after refinement, is refused at 3e-12 and above, and is refused as nonfinite at the largest size; identically on both versions.
- **No right-hand side was modified** by a solve on either version.

Reading the change: the formulas, the refinement rule and the limits are untouched; only the reductions are taken over groups of columns, with a minimum group of two and a lone last column folded into the previous group so NumPy's summation order per column cannot change.

## 4. Memory

Peak resident memory of the solving process, three fresh runs per version in alternating order.

| Dense case | main | First commit | Candidate | Saving, candidate vs main |
|---|---|---|---|---|
| 3,072 unknowns, residuals in memory | 465.1–465.5 MiB | 451.4–452.1 | 435.4–439.9 | 25.6 MiB (5.5%) |
| 6,144 unknowns, residuals on disk | 823.9–826.2 MiB | 794.3–801.6 | 786.3–793.0 | 37.6 MiB (4.6%) |

Ranges do not overlap between main and either later version. Each commit contributes: about 13 then 12 MiB at 3,072 unknowns.

**Finite memory.** With a hard virtual-address ceiling set before NumPy loads (3,072-unknown case, two runs per version per ceiling):

| Ceiling | main | First commit | Candidate |
|---|---|---|---|
| 0.700 GiB | fails | fails | fails |
| 0.712 GiB | fails | fails | 1 of 2 completes |
| 0.722 GiB | fails | fails | completes |
| 0.734 GiB | fails | completes | completes |
| 0.746 GiB | completes | completes | completes |

Every failure is a clean `MemoryError` on a 6 or 12 MiB array. Every run that completed, under any ceiling, is bit-identical to the unlimited main run (22 runs compared at 3,072 unknowns, 9 at 6,144). This is an address-space boundary on this process layout, not a physical RAM capacity.

**Time.** Solve times overlap across versions in every repeated comparison (9.0–10.0 s and 38.5–41.6 s). No timing difference is resolved.

## 5. Comparison with Codex's archives

- **Integrity:** the four archives I opened match `ARCHIVES.json`, and all 249 files inside pass their own checksum lists. `WINDOWS_RAM_REPLAY.zip` was not opened.
- **Archived fields:** main and candidate are byte-identical in the free, high-frequency and address-limited runs (23 arrays, 7,563 values each).
- **Memory saving:** Codex reports 17.9 MiB (6.3%) and 8.7 MiB (5.7%); I measure 25.6 MiB (5.5%) and 37.6 MiB (4.6%) on a different body and sizes. Same direction, same order.
- **Capacity boundary:** Codex shows main failing and the candidate completing under one 590 MiB ceiling. I see the same thing as a graded boundary, with each commit moving it by about 12 MiB.
- **Historical prototype defects** (clearing a shared right-hand side; misusing the flag with weighted boundaries): I did not rerun the old prototype. On the candidate, the two corresponding checks pass (rows 2 and 3 of the ownership table).
- **Not reproduced:** the 65.75 → 1.96 MiB traced figure at 23,936 × 180. At 3,000 × 180 my whole-solve traced peak fell from 24.8 to 18.6 MiB, which is consistent but not the same measurement.
- **No disagreement.**

## Not tested

- Native Windows, and the matched two-arm post-factorization runner. No Windows machine is available to me.
- The post-factorization batching patch itself.
- The airfoil at 15 GHz (Codex's run covers it; neither commit touches the multi-region projection path, and my multi-region controls are identical).
- Systems above 6,144 unknowns; more than one thread.

## Reproduce

```sh
for c in f6e43cf:main b889ef6:first fd73eb9:cand; do mkdir -p /path/${c#*:}; git archive ${c%:*} tools GRIM_Backend | tar xf - -C /path/${c#*:}; done
export MAIN=/path/main FIRST=/path/first CAND=/path/cand
./run_cases.sh && python compare_cases.py
for t in main first cand; do BASIS=1 GRIM_ROOT=/path/$t python ownership.py $t results/ownership_${t}_p1.json; done     # BASIS=2, 3 too
GRIM_ROOT=$MAIN python dense_factor_cases.py main results/factor_main
GRIM_ROOT=$CAND python dense_factor_cases.py cand results/factor_cand && python compare_factor_cases.py results/factor_main results/factor_cand
CEILINGS="0.700 0.712 0.722 0.734 0.746" ./run_memory.sh
```

Raw values for every run are under `results/`. The Dense-factor solution arrays (about 800 MiB per version) are not committed; `results/factor_*_array_hashes.json` holds the shape and SHA-256 of each of the 880 arrays, identical for main and candidate, and the script regenerates them. Host details are in `results/host.txt` (Xeon 2.30 GHz, 4 cores, Linux, NumPy 2.4.6).
