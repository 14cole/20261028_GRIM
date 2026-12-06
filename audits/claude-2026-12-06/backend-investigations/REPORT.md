# Five backend investigations on main

Baseline `main` at `414bb11` (PRs #31 and #32 merged), run from a `git archive` export. Runs 2026-12-06.
Plan and pass/fail rules: `PLAN.md`, committed in `cf3917d` before any run in this folder.
Prototypes are overlays on disposable copies of the export. Main is unchanged and nothing is integrated.

Setup for every job: certified Automatic through `run_fresh`, `EFFICIENT_DEFAULTS`, 180 monostatic angles, both
polarizations, 4 threads, one fresh process per run, wall and peak process-tree RSS sampled from outside.
Field metric: max over angles of |F - F_ref| / max|F_ref|.

## Summary

| # | Question | Result | Recommend |
|---|---|---|---|
| 3a | After a quadratic Compressed stall, go straight to Dense on the cubic mesh? | 28–53% less wall time on stalling jobs, same fields, no effect elsewhere | **Yes, integrate** (small change) |
| 3b | Why does Compressed stall? | The approximate inverse is wrong, not weak: halves of the boundary are numerically singular on stalling shapes | **Research item**; tuning will not fix it |
| 1 | Where does assembly time go? | No dominant routine; about 1.6–2.1 of 4 cores used; 40% Python bookkeeping on the multi-region airfoil | Worth a focused effort; not prototyped |
| 2 | Coarser starting mesh? | Safe on all four cases, but a clear gain on only two | No default change |
| 4 | Reuse between quadratic and cubic solves? | Existing switch gives no measurable gain | Leave off |
| 5 | Single precision or looser tolerance in compressed blocks? | No time gain, at most a few percent of memory, 1e-6 breaks a job | Drop |

## 3a. Skip the doomed cubic Compressed attempt

Overlay `build_skip_overlay.py`: in the adaptive controller, when the quadratic step ended on Dense after a Compressed
GMRES stall, and Dense is already in the cubic mesh's admitted list, try Dense first. Compressed stays as the retry.

| Job | Stock | Skip rule | Saving | Fields vs stock (TE / TM) | Peak RAM stock → skip |
|---|---|---|---|---|---|
| Pentagon 500 GHz, 13 GiB | 381 s | 235 s | 38% | bit-identical | 8.23 → 7.95 GiB |
| Tilted strip 382 GHz, 13 GiB | 271 s | 196 s | 28% | bit-identical / 6.9e-16 | 8.16 → 7.77 GiB |
| Pentagon 500 GHz, 5.25 GiB | 523–537 s (PR #32 review runs, different day) | 247 s | about 53% | bit-identical to the 13 GiB result | 4.4–4.9 → 4.78 GiB |
| Untilted strip, 13 GiB (quadratic Compressed works; rule must not fire) | 285 s | 289 s | — | bit-identical | same |
| Chevron 6 GiB, airfoil 13 GiB (no stall) | 165 s, 135 s | 178 s, 135 s | — | bit-identical | same |

- Plan criterion was bit-identical fields; the tilted strip's TM differs by 6.9e-16. Reported as a miss of the letter of
  the criterion.
- In every stalling job I have recorded (this folder and the two PR reviews), a quadratic stall was followed by a cubic
  stall on the same panels. I have no case where the cubic Compressed attempt succeeded after a quadratic stall.
- Not covered: the tight-memory case where Dense is not in the admitted list (PR #31 repricing). The same idea applies
  there but needs the repricing call moved ahead of the Compressed attempt; not prototyped.
- The 5.25 GiB comparison is against runs from another day and another base commit (`0d0ffcb`/`56940a9`).

## 3b. Cause of the stall

Records from an observer on the Compressed factor (`--spy-factor`), forced Compressed, 13 GiB.

**The inverse does not reduce the error at all on stalling shapes.**

| Shape, quadratic mesh | Backward error after first use of the inverse | After further refinement steps |
|---|---|---|
| Chevron (works) | 5.7e-9 | 1.6e-15 after one step |
| Airfoil (works) | 2.9e-11 | 1.7e-14, then 3.4e-18 |
| Tilted strip (stalls) | 5.2e-3 | 4.5e-3 to 7.4e-3 over 12 steps |
| Pentagon (stalls) | 8.5e-3 | 5.0e-3 to 7.8e-3 over 12 steps |

- Rebuilding the inverse at 1e-10 instead of 1e-8 (the stock upgrade) leaves the error at the same level.
- Every inverse block reports compression error near 1e-14, ranks of 110–480 against a cap of 2,048, and under 5% of the
  storage budget used. The pieces are accurate.
- Relaxing the GMRES progress rule from 0.5 to 0.98 and the cap from 120 to 600 iterations (`build_gmres_overlay.py`)
  changes nothing: one cycle improves slightly, the next gets worse, and the solve is rejected at the same point.
  "Slow but converging" is rejected.

**Halves of the boundary are numerically singular on stalling shapes.** Singular values of diagonal sub-blocks of the
retained quadratic-mesh operator, in the inverse tree's order (`--subcond`). The full systems have condition estimates
of 8e3 to 2.5e4.

| Shape | Compressed | First half | Second half | Quarters |
|---|---|---|---|---|
| Tilted strip | stalls P2 and P3 | 9.0e15 | 8.5e15 | 5.0e14, 2.8e14 |
| Pentagon | stalls P2 and P3 | 4.0e15 | 1.5e15 | 8.5e5, 3.1e15 |
| Untilted strip | P2 works, P3 stalls | 4.8e13 | 4.9e13 | 1.8e11, 1.4e10 |
| Chevron | works | 1.2e10 | 1.9e8 | 2.5e7 |
| Airfoil | works | 2.6e7 | 1.1e8 | 2.6e7, 1.9e6 |

The inverse is built by inverting the two halves and correcting. When a half is singular to working precision the
result is not an inverse, whatever the tolerance. The ordering of the table matches the behaviour, including the
in-between case.

Limits: five conductor cases; a correlation plus a mechanism, not a proof. The dielectric cylinder shows 3e12 to 6e12 on
every piece yet works; its unknowns are of mixed kinds on different scales and I did not equilibrate, so its numbers are
not comparable. Sub-block singular values below about 1e-12 of the largest are at the operator's own accuracy.

**Not using an inverse is not an option.** GMRES on the retained operator with no preconditioner, one random right-hand
side, 800 iterations: relative residual 0.75 on the strip, the pentagon and the chevron alike (`--gmres-probe`).

**Dense cross-check.** Forced Dense agrees with Compressed on the three non-stalling shapes to 9e-12 or better.

What this suggests, untested: an inverse that does not require the diagonal blocks to be invertible (a different
elimination order, or a factorization that pivots across the split), or a split chosen so each piece is a closed or
otherwise well-posed sub-problem. A cheap interim detector is available: the first refinement error is 1e-9 or better
on working shapes and 5e-3 or worse on stalling ones, so the solve could give up after one step instead of twelve plus
a rebuild. That saves about 10–20 s of each roughly 100 s wasted attempt; the assembly before it is the larger cost,
and 3a avoids that on the cubic mesh.

## 1. Assembly time

Stack samples of all threads every 0.1 s (`--sample`), plus process CPU time.

| Job | Wall | CPU | Cores used (of 4) | Samples with one busy thread |
|---|---|---|---|---|
| Airfoil | 132 s | 210 s | 1.6 | 28% |
| Chevron | 176 s | 366 s | 2.1 | 40% |
| Dielectric cylinder | 102 s | 189 s | 1.9 | 48% |

Share of busy samples by innermost solver function:

- Chevron: compiled far kernel (`native/far.py:run`) 34%, H-matrix products (`hmatrix.py:visit`) 10%, `_far_tile` 8%,
  sampled compression 8%.
- Dielectric: H-matrix products 23%, far kernel 17%, inverse solves 9%.
- Airfoil: `regional_coefficients.get_with_error` 14%, `combined_regions.fused_outputs` 12%, H-matrix products 11%,
  `regional_coefficients.select` 8%; NumPy `unique`, `full` and wrappers add about 18% of leaf samples.

Reading: no single hot spot, cores are about half idle, and on the multi-region airfoil roughly 40% of busy time is
Python-level selection and de-duplication of coefficients. The sampler sees Python frames only; time inside one native
call is attributed to its Python caller. Sampling overhead was not measured, so these runs are not compared for speed.

## 2. Starting mesh

Overlay `build_coarse_overlay.py` raises only the validity cap on the starting coarsening (stock range 1–8, stock value
8 for these inputs). Certification and thresholds are stock (largest complex change 2e-3).

| Geometry | Start 8 (stock) | 12 | 16 | 24 | Worst field change vs stock |
|---|---|---|---|---|---|
| Airfoil 15 GHz | 135 s, 1.68 GiB | 180 s | 128 s | 132 s, 2.06 GiB | 2.3e-5 |
| Chevron 410 GHz | 165 s, 2.40 GiB | 238 s | 216 s | 147 s, 3.47 GiB | 1.6e-4 |
| Dielectric cylinder 100 GHz | 101 s, 1.88 GiB | 72 s | 65 s | 42 s, 3.26 GiB | 4.3e-7 |
| Pentagon 500 GHz | 381 s, 8.23 GiB | 228 s | 237 s | 65 s, 4.93 GiB | 5.1e-5 |

All 16 runs certified. My rule needed at least three of four geometries at 25% less wall time; only two met it, so no
recommendation. Why: the airfoil's panel count is set by its drawn primitives and a cap on panel electrical length, not
by the starting value; the chevron at 12 and 16 takes an extra refinement step; the two large gains at 24 come mostly
from falling below 10,000 unknowns, where Automatic uses Dense directly (and the pentagon never meets the stall).

## 4. Reuse between the quadratic and cubic solves

The code already has this as `GHOST_POLYNOMIAL_PAIR=auto`, default off. On versus off: airfoil 134 vs 135 s, chevron
179 vs 165–178 s, dielectric 105 vs 101 s, pentagon 395 vs 381 s; fields bit-identical or within 5e-16. No gain; the
default is right. I did not confirm from diagnostics that the switch engaged on the Compressed path.

## 5. Precision and tolerance of compressed blocks

All stored factors are double precision. The H-matrix is compressed to 1e-12, which rules out single-precision storage
as it stands. Overlay `build_tol_overlay.py` makes the compression tolerance, the operator error limit and the solve
backward-error limit adjustable together.

| Tolerance | Airfoil | Chevron | Dielectric | Field change vs stock |
|---|---|---|---|---|
| 1e-12 (stock) | 135 s, 1.68 GiB | 165–178 s, 2.40 GiB | 101 s, 1.88 GiB | — |
| 1e-10 | 127 s, 1.69 GiB | 177 s, 2.16 GiB | 106 s, 1.83 GiB | 1e-10 to 7e-10 |
| 1e-8 | 122 s, 1.68 GiB | 173 s, 2.21 GiB | 106 s, 1.76 GiB | 4e-9 to 2e-8 |
| 1e-6 | 149 s, 1.66 GiB | rejected after 788 s | 125 s, 1.79 GiB | 3e-7 to 3e-6 |

The retained operator is 220–565 MiB of a 1.7–2.4 GiB peak and shrinks by 5–30% across this range; peak RSS barely
moves and time does not improve. Single-precision storage was not prototyped: its ceiling is a few percent of peak.

## Added after the plan

Labelled in the scripts: the tolerance ladder and the reuse switch (found by reading the source), the sub-block and
inverse-free diagnostics (after the first stall records), forced Dense on three shapes, and the 5.25 GiB skip-rule run.

Forced Dense against Compressed on the same job: chevron 144 s / 10.1 GiB vs 165–178 s / 2.4 GiB; airfoil 529 s /
9.5 GiB vs 135 s / 1.7 GiB; dielectric 113 s / 6.8 GiB vs 101 s / 1.9 GiB. Dense is not generally faster at these
sizes, so I make no suggestion about the 10,000-unknown preference.

## Weaknesses

- Linux only: x86-64, glibc 2.39, 4 logical CPUs, about 15 GiB, Python 3.13.18, NumPy 2.4.6, SciPy 1.17.1. No Windows,
  macOS or 32 GB desktop. Core-usage figures in particular may differ on other machines.
- Single runs throughout. Stock chevron wall time ranged 165–178 s across four runs on this host, so differences under
  about 10% are noise.
- Small geometry set: three plain conductors, one layered airfoil, one dielectric cylinder; one frequency each.
- 3b identifies a mechanism but no fix was built or tested.
- The skip rule was not run through the full test suite, and not on a multi-frequency sweep.
- Overlays are text patches on a copy; `cert.py` observers wrap private methods.

## Reproduce

```
S=<scratch dir>; mkdir -p $S/main41; git archive 414bb11 tools/GHOST | tar -x -C $S/main41
for o in coarse gmres skip tol; do mkdir -p $S/ov_$o; cp -r $S/main41/tools $S/ov_$o/; python build_${o}_overlay.py $S/ov_$o; done
S=$S ./run_mesh.sh; S=$S ./run_stall.sh; S=$S ./run_skip.sh; S=$S ./run_sub.sh; S=$S ./run_tol.sh
S=$S ./run_probe.sh; S=$S ./run_prof.sh; S=$S ./run_dense.sh
python summ.py <prefix> -v        # outcomes, meshes, backends, wall, peak RAM
python flog.py stall_strip_stock stall_pent_stock stall_chev_stock stall_air_stock   # error per refinement step, inverse builds
python score.py results/mesh_pent_c8.npz results/skip_pent13.npz results/skip_pent525.npz
```

Raw records: `results/*.json` (outcome, steps, `factor_log`, `sample`, `trace`), `results/m_*.json` (wall, peak RAM),
`results/*.npz` (fields), `results/log_*.txt`.
