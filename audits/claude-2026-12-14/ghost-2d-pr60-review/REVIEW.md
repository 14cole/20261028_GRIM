# Independent review of GHOST 2-D PR #60 (earlier checksum baseline, optional projection check)

| | |
|---|---|
| Repository | `14cole/20261028_GRIM` |
| PR | #60, branch `ghost-2d/projection-validation`, head `81b8aedf9ceeb01bcf7b6dc1760ce6b3b04c0850` |
| Base | `main` at `f388d65bb7ab1353f552c73bb6153b7b1608bc7d` (merge base = main) |
| Windows CI inspected | run 49216480786, job 151407982945 (logs only) |
| Host for everything executed here | Linux x86-64, 4 cores, about 15 GiB, Python 3.13, NumPy 2.4.6, SciPy 1.17.1 |
| Windows / macOS | not executed; no such machine was available |
| Product code | not modified. All behaviour changes (fault injection, prototypes) are in-memory patches inside the scripts in `scripts/` |

Everything in this folder was produced with my own harness (`scripts/hx.py` and helpers), not with Codex's
audit scripts, except section 9 where Codex's own four commands are repeated for comparison.

## 1. Verdicts

| Question | Verdict |
|---|---|
| Earlier CRC32 baseline (always on) | **Approve.** It does what it says: corruption during indexing, norm calculation and both validation passes is now caught on rows the samples never see (far lists, main: 41 of 74 such injections accepted silently; PR: 0 of 98). No measurable cost, results bit-identical. Its limits are listed as findings F2 to F4. |
| Optional projection check (`GHOST_HMATRIX_PROJECTION_CHECK=1`) | **Approve as an opt-in.** The mathematics is right, 0 false rejections in 11,586 comparisons over 173 clean runs (and 95 dense-audited runs), every injection placed before the comparison that was large enough to change the fields was caught (143 of 143; 16 smaller ones were harmless), results bit-identical to main when it passes, overhead within timing noise (−1.6 % to +1.8 % wall time at 15k to 30k unknowns, no change in peak memory). |
| Should either become standard? | The earlier baseline already is, and should stay. The projection check: **yes, I recommend making it the default, after F2 is closed and Windows CI runs the suite with it enabled** (F6). Reasons and reservations in section 10. |
| Merge-blocking defects introduced by PR #60 | **None found.** |
| Most important finding | **F1, pre-existing on main and unchanged by the PR:** a checksum failure raised during an optional inverse upgrade is swallowed and the run returns a result with a field error of 1 to 2.5 %. The statement "validation failures cannot silently produce accepted inaccurate results" is therefore **not** confirmed. |

## 2. Ranked findings

| # | Severity | Introduced by #60? | Blocks #60? | Finding |
|---|---|---|---|---|
| F1 | High | No (same on main) | No, but fix soon; the PR touches the same check | A checksum mismatch raised inside the optional "more than three refinements" inverse upgrade is caught by that upgrade's `except (MemoryError, HierarchicalRejected, ...)`, the old inverse is kept, and the solve is accepted. 5 of 24 post-factorization injections on main and 5 of 24 on the PR ended this way, with field errors up to 2.4e-2 against dense LU, quality gate true, no warning. The only trace is `preconditioner_upgrade.reason` in the evidence. |
| F2 | Medium | Gap in the new design | No | Between the projection comparison (in the worker) and the checksum baseline (after all levels are assembled) the retained factors are protected by neither. A change there is seen only if it touches a sampled row: with the projection on, 52 of 133 such injections were accepted silently (worst field error 9.4e-4), the same rate as main. For the finest levels this window lasts most of the assembly. |
| F3 | Medium | No | No | The checksum covers only low-rank far lists. Near blocks and far lists retained dense are covered by neither the checksum nor the projection: 8 of 8 near-block injections after the baseline were accepted on main and on the PR, field error up to 5.7e-2. |
| F4 | Medium | No | No | After the first factorization nothing re-checks the operator unless a rebuild happens: 19 of 24 injections there were accepted silently on both (the other 5 are F1). The refinement residual is computed with the damaged operator, so every backward-error gate agrees with it. |
| F5 | Low | Partly | No | Outcomes after detection differ by layer under an explicit `compressed` request: a projection or sampled-row rejection falls back to tiles (accurate result), a checksum rejection ends the run with an error. Both are loud. Where tiles cannot represent the case (bridge60: "Off-diagonal rank exceeds 256") every rejection ends the run. Under the Automatic profile (compressed forced by a 1 GiB budget) the same holds: projection and sampled-row rejections were recovered with tiles, checksum rejections ended the run with an error in 4 of 4 tests. |
| F6 | Low | Yes (coverage) | No | Windows CI ran the 131 tests once, with the projection at its default (off) except inside the three new tests, and ran the foil2 audit with it off. The enabled mode has not been executed on Windows at all outside those three unit tests. |
| F7 | Info | – | No | Sensitivity. The bound is a worst-case one; a single unit vector sees a change `E` as about `‖E‖_F/√m`. On synthetic lists a change of up to 5 times the truncation allowance was never detected, 20 times in about 40 % of trials, 100 times in 90 to 100 %. In the solver this is still well below what matters: isolated coefficient changes were detected from 1e-6 of the list's RMS coefficient, and fields only move (above 1e-9) from about 1e-5 to 1e-4. |
| F8 | Info | – | No | At fit tolerances of 1e-14 and below the roundoff allowance is larger than the truncation allowance (up to 316 times at 1e-15), so the comparison loses sensitivity there but does not reject wrongly. Synthetic lists with an ill-conditioned skeleton fit (coefficient growth 1e4 and more, far beyond anything a GHOST run produced) are rejected although nothing is wrong; in the product this would cost a fallback, not accuracy. |
| F9 | Info | No | No | The equilibrated all-row backward error of 3.83e-12 Codex asked about: same class reproduced on 13 standard-mode cases (up to 8.1e-11), on main too. Cause is the unweighted compression of quiet rows, not the solve; section 7. Separate corrective work is warranted. |
| F10 | Info | – | No | "Unqueried coefficient" limitation: fundamental for any scheme that does not read the coefficient. Section 8. |

## 3. What the two changes do (as read from the diff)

* `_assemble` now stores `far_checksum` for every target directly after the last level is retained, before `_index`, `_norms` and
  both `_validate` passes; `HMatrixFactor._build` compares it before every (re)factorization, as before. The message changed.
* With `GHOST_HMATRIX_PROJECTION_CHECK=1` each far list gets a unit vector `v` on its row cluster (`exp(2πi·U)/√m`, seeded by
  `(operator seed, node, 78237)`, a stream separate from the fit's). Direct SVD path: `expected = ((v·r) @ A) · c` from the
  evaluated list. Cross path: `expected = basis @ (coeff @ v)` from the fit before QR/SVD (the fit is of the transposed, scaled
  list). After unscaling and block construction: `action = (((v·r) @ U) @ V) · c`, rejected when
  `‖action − expected‖₂ > svd_fraction·tol + 32·eps·max(m, rank, 1)·‖expected‖₂` or anything is not finite.
  Lists retained dense are not compared. Temporary memory is charged as `16·(8+targets)·(m+w)` bytes for the duration of the fit.

## 4. A. Mathematical correctness

Checked by reading the code against the algebra and by `scripts/proj60.py` (product functions on synthetic lists).

* **Formulation and transposes.** Cross path: `recompress(basis, coeff)` returns `(vt, ut)` with `vt @ ut ≈ basis @ coeff = Sᵀ_fit`
  (shape w×m); the block keeps `u = utᵀ / r`, `v = vtᵀ / c`. Then `((v·r) @ u) @ v · c = v @ S_k` and
  `basis @ (coeff @ v) = Sᵀ_fit v = v @ S_fit`. Both sides are the same bilinear (unconjugated) product, so there is no
  conjugation mismatch. Direct path: identical with `S = R A C`. Correct.
* **Bound.** `‖vᵀ(S − S_k)‖₂ ≤ ‖v‖₂ ‖S − S_k‖₂ ≤ ‖S − S_k‖_F ≤ tail ≤ svd_fraction·tol`. In the cross path the fit tolerance and
  `svd_fraction/fit_fraction` multiply to the same `svd_fraction·tol` the comparison uses, with and without paired densities. Correct.
* **Scaling.** The comparison is made in the scaled (dimensionless) space in which the truncation is defined, for standard and
  weighted scales alike; clean synthetic lists with scale ranges up to 1e12 behaved the same as unscaled ones.
* **Zero rank, tiny lists, nonfinite values.** Rank-0 results compare `0` with an `expected` that is below the allowance (tested
  1×1, 1×40, 40×1, 3×3, 200×2; none rejected). NaN anywhere rejects. Injected NaN and bit-62 flips were caught (section 5).
* **What it covers.** Only the path from "fit/evaluated list" to "retained block": QR/SVD truncation, transposition, unscaling,
  block construction. It cannot see a wrong fit input (both sides use it), a coefficient the fit never read, lists kept dense,
  near blocks, or anything that happens after the worker returns. The documentation in the PR says the first two honestly.
* **False rejections of legitimate approximations.** None in the solver: 173 clean runs with the comparison traced
  (`tables/projection_margins.txt`), 11,586 comparisons, largest `difference/bound` 0.21, so at least a factor 4.8 of margin,
  over standard, weighted, contact+weighted, product-tight (`GHOST_HMATRIX_COATING_ACCURACY=tight`), in-memory fit tolerances
  1e-13, 1e-14, 1e-15, P1 to P3, paired memory/disk, 1 and 4 threads. Without the roundoff term the largest ratio would have
  been 0.62 (at 1e-15), so the term is needed and is large enough.
  Synthetic stress (`raw/proj60.json`): with a well-conditioned skeleton no rejection down to a relative tolerance of 1e-16;
  with interpolation coefficients inflated by 1e4 rejections start at 1e-13 (1 to 2 of 60) and are certain at 1e8. That is
  rounding in `basis @ coeff` of size `eps·‖basis‖·‖coeff‖`, which the allowance (scaled by `‖expected‖`) does not model.
  I did not see coefficient growth anywhere near that in GHOST lists, so this is a theoretical exposure only.
* **Blind directions.** An error `E` passes when `‖vᵀE‖` is small. For an isolated coefficient the test is deterministic
  (`|E_ij|·r_i·c_j/√m` against the bound). For equal and opposite errors in two rows it fails only if the two phases nearly
  coincide: 4,096 of 4,096 detected with continuous phases, 3,029 of 4,096 (74 %) with a four-phase alphabet, matching Codex's
  2,048/2,048 and 1,529/2,048. The vector is the same on every run (fixed seed), which is fine for random faults.

## 5. B. Fault injection

Method (`scripts/hx.py`, key `inj=STAGE,KIND,MAGNITUDE,SEED`): one retained far list (or near block) is changed in memory at a
chosen point of the product's own solve, the run continues through the product's normal validation, factorization, solve and
fallback logic, and the fields are compared with a dense-LU reference of the same mesh. Magnitude is relative to the RMS
coefficient of the list. Each run is a fresh process, one thread. Cases: rotated dielectric pair (2,896 unknowns, standard and
weighted), mixed PEC/sheet scene (1,527), sheet-dielectric bridge (4,473, separate and disk pairing, TE and TM targets).

Stages: `recompress` (output of QR/SVD or direct SVD, before unscaling), `blockrow` (block just constructed, before the
comparison), `store` (worker has returned, block not yet retained), `index` (after the baseline, before indexing), `validate`
(between the two validation passes), `postasm` (after assembly), `postfactor` (after the first factorization).
Kinds: single coefficient, equal-and-opposite pair, eight scattered coefficients, one row, one column, dense rank-one,
single bit flips (bits 20 to 62), NaN, whole-list scaling, near-block coefficient.

Outcome classes: *recovered* = rejected and an accurate result returned by a fallback; *aborted* = run ended with an error;
*ignored* = rejection raised but an inaccurate result (> 1e-9 from dense LU) returned; *silent* = no rejection, inaccurate
result; *harmless* = no rejection, result within 1e-9.

### 5.1 By stage (all kinds and magnitudes, campaigns A, B, C; `tables/fault_injection_by_stage.txt`)

| Stage | main | PR #60, projection off | PR #60, projection on |
|---|---|---|---|
| recompress | 20 silent / 28 | 11 silent / 16 | **0 silent / 28**, all by projection, all recovered |
| blockrow | 30 silent / 55 | 35 silent / 90 | **0 silent / 131**: 115 by projection, 16 harmless (too small to matter) |
| store | 27 silent / 52 | 9 silent / 12 | **52 silent / 124** (F2) |
| index | 28 silent / 54 (24 far, 4 near) | **0 / 12**, checksum | 4 silent / 54: all four are near-block injections (F3); far lists 0 of 50 |
| validate | 17 silent / 24 | **0 / 12**, checksum | **0 / 24** |
| postasm | 4 silent / 44 (near blocks) | 0 / 12 | 4 silent / 44 (near blocks, F3) |
| postfactor | 19 silent + 5 ignored / 24 | 9 + 3 / 12 | 19 silent + 5 ignored / 24 (F1, F4) |

The "store" row excludes the nine runs with my per-block checksum prototype, which were all caught (section 11).
Worst accepted field errors: 9.4e-4 (store), 2.1e-3 (index, near), 5.7e-2 (postasm, near), 2.4e-2 (postfactor).

Clean controls: 95 dense-audited regression runs and 173 traced runs with the projection on; no rejection attributable to
the projection or the checksum.

### 5.2 Magnitude (rotated pair, `blockrow` and `store`, four seeds each)

| Relative size of change | single coefficient: projection on | off | field error if accepted |
|---|---|---|---|
| 1e-9, 1e-7 | not detected | not detected | none (harmless) |
| 1e-6, 1e-5 | 4/4 detected | not detected | none (harmless) |
| 1e-4 | 4/4 | 3 of 4 silent | 4.5e-9 |
| 1e-3 | 4/4 | 4 of 4 silent | 4.5e-8 |
| 1e-1 | 4/4 | 4 of 4 silent | 4.5e-6 |

Equal-and-opposite pairs: detected from 1e-7 (2/4), 1e-6 (3/4), 1e-5 and above 4/4. Dense rank-one changes are caught at
every magnitude by the sampled rows already (they touch every row), with or without the projection.
So in the stage it covers, the projection has no harmful false negative in these tests: its detection floor is about two
decades below the level at which the fields change.

### 5.3 Bit flips, NaN, scaling

Bits 20 and 40: harmless. Bits 51 and 55 (about 10 to 50 % change of one factor element): field effect up to 8e-9; at
`blockrow` the projection caught 3 of 4 (the fourth was a factor element of a negligible singular direction and harmless),
at `index` the checksum caught 4 of 4, at `store` nothing did. Bit 62 (value becomes 1e303): caught by the projection at
`blockrow`; without it the solve overflows and the run ends with "Compressed GMRES did not converge", loudly. NaN and a 1e-6
scaling of a whole list are always caught (projection, sampled rows or checksum depending on the stage).

### 5.4 Wrong and unqueried input coefficients

A spike added to one coefficient of the oracle outside the calibration rows (`spike=`; 16 runs per branch): in 2 of 16 the
fit read the coefficient and reproduced it, which no comparison against the fit can or should flag; in 14 of 16 the fit never
read it, and the only chance of noticing is that the random validation sample contains that row (1 of 14 on main, 0 of 14
on the PR; expectation 2.2 % per sample of 64 rows in 2,896). The projection changes nothing here, as documented.

### 5.5 Disk-spooled factors

Corrupted, truncated, unwritable, unreadable and out-of-space scratch with the projection on: TM (or TE) is rebuilt
separately, fields within 5.2e-11 of dense LU, scratch directory empty afterwards in every case, including a cancel during
reload. A projection rejection during paired assembly ("Joint sheet assembly rejected. Retrying TE and TM independently")
also ends accurate. In disk mode a TM list is spooled when its worker's result is retained and gets a SHA-256 at that moment,
so TM is protected earlier than TE, whose in-memory factors wait for the end-of-assembly baseline (F2).

## 6. C. Accuracy and regression (main, PR off, PR on)

`tables/regression.txt`, 95 configurations, 144 right-hand sides each (bistatic: 12 incidence × 36 receivers), every one
audited against dense LU of the same mesh with the projection on:

* **Fields bit-identical in 95 of 95** across main, PR off and PR on. Coefficient counts, query counts, operator and inverse
  storage, ranks, list counts, refinements, factorization counts and conditioning identical in all 95. (Evidence that contains
  the exact sample-row error differs between any two runs, even of the same code, because the second validation sample is
  drawn from system entropy; one case shows this in its reported maximum backward error.)
* Coverage: PEC and impedance bodies, sheets alone, sheet + PEC, sheet + dielectric (bridge, tilted), dielectric and magnetic
  bodies, rotated pairs with gaps from 5e-6 to 2e-2, three bodies, nested TYPE 5 with ε from 9 to 100 and lossy cores, TYPE 3
  nested, coatings (incl. magnetic, lossy, high ε, egg-shaped), 0.3 to 3 GHz variants, P1/P2/P3, standard, weighted, contact,
  both, separate/memory/disk pairing, monostatic and bistatic.
* Worst values with the projection on: field 1.4e-9 (egg coating, condition 2.5e6), physical backward error 5.1e-13,
  equilibrated backward error 8.1e-11 (standard mode, nested ε=100; section 7).
* Codex's table: my harness gives 4.61e-12 for the weighted rotated pair and 1.06e-11 for sheet40 with disk pairing, the same
  as Codex; foil2 and kite3 were repeated with Codex's script (section 9).

## 7. The 3.83e-12 equilibrated backward error

I could not identify Codex's exact case (the distorted TYPE 4 coating of the examples gives 1,989 unknowns at P3 and 5 GHz
with my settings, not 1,866; equilibrated error there 4.9e-13 on all three configurations). The effect itself is easy to
reproduce: 13 of my standard-mode cases have an equilibrated all-row error above 1e-12 with a physical error near 1e-13,
identically on main.

| Case (standard) | equilibrated | rows with relative operator error > 1e-11 (TE, TM) | weighted | fit tol 1e-14 (in memory) |
|---|---|---|---|---|
| nested TYPE 5, ε=100 | 8.1e-11 | 1,672 / 724 of 3,320 | 2.0e-12, 0 rows | 2.1e-12 |
| nested, lossy ε=25 | 5.6e-12 | 1,651 / 792 | 7.4e-14, 0 rows | 7.1e-14 |
| rotated pair ε=100 | 6.1e-12 | 272 / 678 | 1.7e-13, 0 rows | 1.7e-13 |
| two unequal dielectrics | 2.3e-12 | 476 / 648 | 1.2e-13, 0 rows | 8.5e-14 |
| egg coating | 1.2e-12 | 2 / 1,876 | 8.2e-14, 2 rows | 5.2e-15 |
| distorted TYPE 4 coating P3, 5 GHz | 4.9e-13 | 0 / 57 | 1.7e-13, 0 rows | 1.5e-15 |

Conclusions:

* It is an operator-compression effect on quiet rows, not a solver or refinement defect: the product's own backward error
  against the retained operator is about 1e-16, its exact-sample-row error about 1e-13, and its two operator checks
  (row error relative to the largest row norm, and the dimensionless one at 1e-11) pass, while hundreds of rows have a
  relative error above 1e-11 in their own norm.
* Weighted compression removes it at the same cost class; a tighter fit removes it at higher cost.
* The remaining 2.0e-12 for ε=100 does not move with the tolerance: that part is conditioning (2.8e5).
* Fields stayed within 1.4e-9 of dense LU in all of these, so this is a diagnostic gap more than an accuracy failure.
* Recommendation: separate corrective work, yes. The gate reports numbers one to two decades better than the all-row
  equilibrated truth in standard mode. Either adopt the weighted fit where it is safe (the "selective weighted tolerances"
  Codex mentions is the right direction), or add the per-row relative (equilibrated) error of the sample rows to the
  operator validation so that the evidence at least reports it. Not related to PR #60.

## 8. The "unqueried coefficient" limitation

A coefficient that neither the fit nor a sample row reads cannot influence any decision; a check that reads a fraction `f` of
a list's coefficients finds an isolated wrong one with probability `f`. Reaching even 50 % would cost half a dense assembly.
There is no affordable fix for isolated coefficients, and I recommend not spending on one: with a deterministic, piecewise
smooth oracle an isolated wrong value is not a realistic failure of the fit.

What is realistic is a *structured* feature the skeleton missed. Those are already addressed in three ways (fresh probe rows
and columns in every fit pass, the density-aware initial sample of #56, the sample rows), and a structured error that spans
a column of the list is seen by every sample row (all "column" and "rank-one" injections were caught by the sample rows
alone). Possible low-cost additions, in order of expected value, none of them tested here:

1. Bias part of the second (random) validation sample toward rows whose points are closest to the partner clusters of lists
   that only satisfy the extended admissibility rule. That is where a non-smooth oracle is most likely, and it costs nothing
   extra because the number of rows is unchanged.
2. Report the cross fit's final probe residual per list in the evidence (it is already computed) so that marginal fits can
   be seen.
3. Keep the row count but draw the validation rows with probability proportional to list count per leaf rather than one per
   leaf, so that rows carrying many far lists are tested more often.

## 9. Codex's reported numbers

| Claim | My result |
|---|---|
| 131 Linux tests pass, projection off and on | Confirmed: main 127 OK, PR off 131 OK, PR on 131 OK (`raw/unit_tests_*.log`) |
| Windows CI passed | Confirmed from the job log: 131 tests OK in 115 s, foil2 audit VV 8.61e-13, HH 5.53e-13. Projection off (F6) |
| Dense-reference audits bit-identical across main / off / on | Confirmed and extended: 95 of 95 |
| Accuracy table | Reproduced exactly with Codex's script on main, PR off and PR on (identical on all three, `tables/codex_commands.txt`): foil2 4,162 unknowns 9.18e-13; rotated pair weighted 2,896: 4.61e-12; sheet40 disk pairing 1,571: 1.06e-11; kite 2,322: 5.29e-13. Distorted P3 coating with 1,866 unknowns: case not identified (section 7) |
| Fault injection: main 114/200, PR 200/200 | Direction confirmed for the stages Codex names. With my injection points the PR with the projection on is **not** complete: `store` 52 of 124 silent, near blocks 8 of 8, post-factorization 24 of 24 (section 5) |
| Equal-and-opposite: 2,048/2,048 continuous, 1,529/2,048 four-phase | Confirmed in kind: 4,096/4,096 and 3,029/4,096 |
| No extra coefficient evaluations | Confirmed: counts identical in 95 of 95 |
| Solver acceptance limits unchanged | Confirmed by diff; no limit constant is touched |

## 10. D. Efficiency, E. Memory and recovery

Timing (`tables/timing.txt`): fresh process per run, nothing else running, two repeats in alternating order, mixed
PEC/sheet scenes at 4.34 GHz, compressed solve, 24 right-hand sides. "proto" is the PR with the projection on plus my
per-block checksum prototype of section 11.

| Unknowns | Threads | Config | Wall s (two runs) | CPU s | Peak RSS MiB | Assembly s | Factorization s |
|---|---|---|---|---|---|---|---|
| 15,026 | 1 | main | 82.4 (83.3, 81.5) | 82.7 | 760 | 67.3 | 7.3 |
| | | PR off | 82.9 (83.9, 81.9) | 83.2 | 757 | 67.9 | 7.3 |
| | | PR on | 82.8 (82.8, 82.7) | 83.0 | 757 | 67.6 | 7.4 |
| 15,026 | 4 | main | 49.7 (48.7, 50.7) | 103.9 | 956 | 37.2 | 7.3 |
| | | PR off | 49.6 (48.5, 50.7) | 104.1 | 912 | 37.2 | 7.3 |
| | | PR on | 49.6 (48.9, 50.3) | 104.4 | 949 | 37.3 | 7.2 |
| | | proto | 50.2 (48.3, 52.1) | 106.0 | 1,229 | 37.8 | 7.1 |
| 21,819 | 4 | main | 89.3 (87.0, 91.6) | 180.6 | 1,104 | 68.9 | 11.5 |
| | | PR off | 90.7 (89.1, 92.4) | 183.3 | 1,117 | 70.4 | 11.5 |
| | | PR on | 92.3 (91.4, 93.2) | 185.4 | 1,098 | 71.0 | 12.2 |
| | | proto | 94.6 (93.5, 95.8) | 190.9 | 1,587 | 73.0 | 12.1 |
| 29,974 | 4 | main | 120.1 (118.6, 121.5) | 252.1 | 1,630 | 90.1 | 16.4 |
| | | PR off | 122.5 (122.8, 122.2) | 256.0 | 1,641 | 92.0 | 16.7 |
| | | PR on | 120.5 (121.9, 119.1) | 252.2 | 1,604 | 90.8 | 16.3 |
| | | proto | 122.9 (124.6, 121.3) | 259.5 | 2,344 | 92.8 | 16.4 |
| 29,974, disk pairing | 4 | main | 93.3 (91.4, 95.1) | 191.1 | 1,737 | 60.4 | 17.1 |
| | | PR on | 92.2 (90.4, 94.0) | 189.1 | 1,730 | 58.3 | 17.5 |

* Projection on against off: 0.0 %, +1.8 %, −1.6 % wall time at 4 threads and −0.1 % at one thread; peak memory −2.3 % to
  +4 %. Run-to-run spread is about 2 to 4 %, so no overhead is resolved. PR off against main: −0.1 % to +2.0 %, also inside
  the spread (the only code on that path is one environment lookup and the moved checksum pass).
* Coefficient evaluations (7.04e7, 1.06e8, 1.60e8), query counts, operator storage (720, 963, 1,518 MiB), inverse storage
  (377, 550, 823 MiB), far rank (43, 38, 38) and inverse rank (73, 76, 78) are identical across all configurations.
* Memory forecast (1,517, 2,063, 3,082 MiB) is the same for all configurations and above the measured peaks by a factor
  of 1.6 to 1.9, as before the PR.
* Scratch use with disk pairing is unchanged (same spooled bytes).
* Small and medium systems (1,200 to 13,000 unknowns): 95 regression runs, not timed under controlled conditions; no
  difference beyond noise in the recorded wall times.
* The prototype's extra peak memory is an artifact of my test patch (its lookup table keeps the first polarization's blocks
  alive while the second is solved); its real cost is the checksum time, 0.9, 1.2 and 2.0 s in total at the three sizes.

Recovery with the projection on (`tables/recovery.txt`):

* Explicit `compressed`: projection rejection → tiles, accurate (4.9e-13, 4.7e-12); MemoryError inside the comparison →
  handled like any assembly MemoryError; KeyboardInterrupt → propagates, no scratch left behind (memory and disk pairing).
* Paired memory/disk: rejection or MemoryError → TE and TM rebuilt independently, accurate (5.2e-11).
* Automatic profile with the compressed backend forced by a 1 GiB budget (`a1_*` rows): projection rejection, repeated
  rejection of every list, and MemoryError in the comparison → tiles, accurate (3.3e-14 to 4.7e-12) for the PEC/sheet scene; for
  bridge60 the tiles fail ("Off-diagonal rank exceeds 256") and the run ends with that error; paired disk assembly →
  independent rebuild, accurate. Checksum rejection (injection at `index` or after assembly) → the run ends with
  "Low-rank factors changed ..." in 4 of 4, no retry (F5). Post-factorization injection → accepted with field errors 1.6e-3
  and 3.4e-3, the second with the swallowed checksum rejection in its evidence (F1, F4).
* With the unforced Automatic profile my small cases select dense LU, so the projection is not exercised there.
* RAM budgets of 1 and 2 GiB with the projection on: selection and results as without it.
* Scratch faults: section 5.5.
* Construction memory: the charge `16·(8+targets)·(m+w)` bytes covers the vectors actually created (`v`, `v·r`, one
  `expected` and one `action` per target, the residual); peak RSS differences are within run-to-run noise (table above).
* Checksum timing in disk mode: the baseline for TM reads every spooled TM far block back once (each verified by its
  SHA-256). That read existed before the PR at a later point; the PR moves it, it does not add one.

Should the projection become standard? For: no false rejection in 11,586 real comparisons with a margin of 4.8; cost within
noise; it is the only check that looks at every far list rather than a row sample; it turns a class of silent errors
(main: 50 of 83 construction-stage injections accepted) into recoveries; it would also catch a future programming error in
recompression, transposition or unscaling on every list of every run. Against: a false rejection, if one ever occurs, costs a
tiled rebuild or (where tiles fail, as for bridge60 under explicit `compressed`) the run; Windows has not run it; with F2 open
it protects only the first milliseconds of each list's life. My recommendation: close F2 (and preferably F1, F3, F4, which
are a few lines each), run the suite on Windows with the variable set, then make it the default with the variable kept as an
off switch.

## 11. Recommended corrections (prototyped where stated)

1. **F1.** Give integrity failures their own exception type that optional paths do not catch, or re-raise in
   `_try_upgrade`-style handlers when the failure is the checksum. Minimal alternative: do the checksum comparison in the
   callers that are allowed to fail, not inside `_build`.
2. **F4.** Compare the checksum once more before a frequency's solutions are accepted. Prototype (`proto=endcrc`): the F1
   case ends with a loud error instead of a 2 % field error. Cost: one CRC pass, measured 2.2 GiB/s on this host.
3. **F2.** Take a CRC32 of each block where it is constructed (in the worker, right after the comparison), keep it with the
   block, and verify all of them when the baseline is formed. Prototype (`proto=rowcrc`): 9 of 9 `store` injections caught
   and recovered through the normal fallback; clean runs unchanged; overhead in the timing table (it moves CRC work into the
   workers, where zlib releases the GIL).
4. **F3.** Include near blocks and dense far lists in the checksum. Same prototype: 6 of 6 near-block injections caught.
5. **F6.** Add a second Windows test pass with `GHOST_HMATRIX_PROJECTION_CHECK=1`, or at least the foil2 audit.
6. **F8.** If the check becomes standard, scale the roundoff allowance with `‖basis‖_F·‖coeff @ v‖₂` (cross path) or
   `Σ_k |(v·r)@u_k|·‖v_k·c‖` instead of `‖expected‖`, so that an ill-conditioned but legitimate fit cannot be rejected.
7. F9: section 7. F10: section 8.

Further efficiency ideas outside this PR are unchanged from my earlier reports (M1 to M3 of the #56 to #59 review).

## 12. Limitations of this review

* Nothing was executed on Windows or macOS. The Windows statements come from the job log only; the artifact download host
  is blocked here.
* Fault injection used three geometries of 1,500 to 4,500 unknowns, one thread, and one damaged list per run. Large systems,
  multi-threaded assembly (apart from one run) and multiple simultaneous faults were not injected.
* Injection changes arrays between Python statements. It does not model a fault inside a BLAS call or inside the native
  coefficient library.
* The `store`, `recompress` and `blockrow` injectors pick the n-th list by count (seed mod 16), so they exercise the finer
  levels more than the coarsest.
* Counts per cell are small (2 to 28); the percentages are indications, not rates.
* The projection's false-rejection rate is bounded only by "0 of 11,586 comparisons on 173 runs up to 13,044 unknowns"; the
  timed runs at 15k to 30k add clean passes but were not traced.
* Timings are from a shared 4-core container; two repeats per configuration, alternating order.
* I could not identify Codex's 1,866-unknown distorted coating case; section 7 uses my nearest equivalent and other cases
  showing the same effect.
* The Automatic profile chooses dense LU for my small cases unless the RAM budget is forced to 1 GiB; Automatic recovery was
  therefore tested only in that forced configuration.
* Improvements in section 8 are untested suggestions. The prototypes in section 11 are test patches, not reviewed product code.

## 13. Reproduce

```
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
ROOT=<checkout>/tools/GHOST      # main or PR 60
# clean run with comparison margins, audited against dense LU
python scripts/hx.py $ROOT geo/rotated80.geo 1.46 meters audit out.json env=GHOST_HMATRIX_PROJECTION_CHECK:1 projtrace=1
# dense reference, then one injection (stage,kind,relative magnitude,seed)
python scripts/hx.py $ROOT geo/rotated80.geo 1.46 meters dense ref.json save=ref.npz
python scripts/hx.py $ROOT geo/rotated80.geo 1.46 meters compressed a.json ref=ref.npz env=GHOST_HMATRIX_PROJECTION_CHECK:1 inj=store,entry,1e-2,3
# F1: checksum failure swallowed (field error about 2 %), then with the end-of-solve prototype
python scripts/hx.py $ROOT geo/rotated80.geo 1.46 meters compressed b.json ref=ref.npz inj=postfactor,rank1,1e-2,0
python scripts/hx.py $ROOT geo/rotated80.geo 1.46 meters compressed c.json ref=ref.npz inj=postfactor,rank1,1e-2,0 proto=endcrc
# F2/F3 prototype
python scripts/hx.py $ROOT geo/rotated80.geo 1.46 meters compressed d.json ref=ref.npz env=GHOST_HMATRIX_PROJECTION_CHECK:1 inj=store,entry,1e-2,0 proto=rowcrc
# synthetic property tests, campaign lists, summaries
python scripts/proj60.py $ROOT proj60.json
python scripts/figen.py <scratch> A > A.list ; scripts/firun.sh A.list 3 ; python scripts/fisum.py <outdir> A_ by=stageonly
```

Raw data: `raw/` (one JSON per run), tables in `tables/`, Windows log excerpt in `ci/`.
