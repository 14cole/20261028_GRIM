# GHOST 2D — tiled compression integrity, support-aware QR risks, PR #77, accuracy policy

Independent review, 2026-12-16. Everything in this folder was produced by my own scripts on my own
host. Product code was never modified: behaviour changes are either in-memory replacements made by
the audit scripts in their own process, or the published research patch applied in a disposable
worktree. No product branch, pull request or workflow was touched or triggered.

Wording used below: **measured** = I ran it and the number is in `raw/`; **read** = I inspected code
or a CI log but did not execute it; **claimed** = stated in the handoff, not reproduced here.

## 0. Verdicts

| # | Question | Verdict |
|---|---|---|
| 1 | Is the tiled backend exposed to the angular-QR leak? | **Yes (measured).** coatLarge, forced tiled: 15 of 722 delivered columns exceed 1e-12 all-row equilibrated error (1.44e-12); direct solves give 9.5e-15. |
| 2 | Does the tiled backend lack an all-row equilibrated acceptance? | **Yes, except for sheet-dielectric systems (read + measured).** Nested εr 100/200/400 deliver 65 / 337 / 361 of 722 columns over 1e-12 even with direct solves, while the backend's own reported error is 1.2e-14 to 1.4e-14. |
| 3 | Premature stop of refinement on tiles? | **Yes for εr 100 and 400 (measured).** One extra correction on the retained operator takes the retained-system term from 2.9e-12 to 1.2e-14 (εr 100) and 4.0e-12 to 1.1e-13 (εr 400). |
| 4 | Operator error in weak rows on tiles? | **Yes for εr 200 and 400 (measured)**, 1.4e-12 and 2.6e-12. Not visible from the retained operator. Cured by a tighter tile fit (1e-15), at the cost of storing essentially the dense matrix. |
| 5 | Wrong acceptance after hierarchical fallback? Forced tiled vs Automatic recovery? | **No additional defect (measured).** Recovery and forced tiled give bit-identical fields in 4 of 4 cases; recovery inherits gaps 1–4 unchanged. |
| 6 | Can the protections be shared? | **Yes.** Support-aware proposal shared in memory fixes item 1 on tiles (9.5e-15). The tiled factor's existing sheet-only equilibrated check and correction, applied to every geometry, fixes item 3. |
| 7 | Support-aware QR production readiness | **Correct and safe to make the internal default, after three changes**: apply it for every factor class (today only the hierarchical factor reads the flag), remove the "fewer active rows than columns" exclusion (it leaves the leak in place), add regression tests. It is necessary but not sufficient: it needs the all-row equilibrated acceptance beside it. |
| 8 | PR #77 | **Merge.** Bit-identical fields, ranks, retained bytes and coefficient counts in 53 of 53 Linux comparisons; no accuracy change of any kind. Peak memory at 30,212 unknowns: disk-paired mode −12.3 % to −14.0 % (Windows CI and my Linux rerun agree); separate mode +1.0 % on Windows CI, −3.9 % to −6.9 % on Linux. Time unchanged within noise. |
| 9 | Accuracy policy | **Separate the three roles, relax nothing.** Residual limits stay as the runtime gate. The 1e-10 field comparison is not implied by the residual limits (amplification 14 to 17,652 measured) and should be a tracked regression metric, not an acceptance gate. The proposed engineering targets are a sound validation criterion, with two corrections (§5.2, §5.5). |

No result in this review supports relaxing any production threshold. All existing thresholds were
left as they are in every run.

## 1. Revisions and environment

| Item | Value |
|---|---|
| Baseline (main) | `9031e3af37857db4cd78c330b57722d0f03885a4` |
| Support-aware QR patch | `support-9031e3af.patch` from evidence commit `9253e580a9db8fccbd4b1fd1bb369d9631de5c24`, sha256 begins `cad0915f`, applied in a scratch worktree to 9031e3af and, separately, to the PR #77 head (applies cleanly to both) |
| PR #77 head | `92aeac9a7ae52eabbd8ec7e11b2b40163e7b86ac` |
| Previous review | `4374455e` (`audits/claude-2026-12-16/ghost-2d-angular-qr-weighted-review/`) |
| Host | Linux x86-64, 4 cores, about 15 GiB, Python 3.13, NumPy 2.4.6, SciPy 1.17.1, one BLAS thread per audit process |
| Windows / macOS | **Not run by me.** Windows evidence is CI-log reading only (§4.4). |

Runs were made up to four at a time on four cores, so the wall-clock times of the small cases are
noisy (several per cent, occasionally much more); they are not used for any timing claim. Timing and
peak-memory statements for PR #77 rest on the Windows CI logs and on the PR's own benchmark rerun
alone on this host (§4.3).

## 2. Priority 1 — tiled compression

Method: `scripts/rq.py` runs the product solver with `GHOST_HMATRIX_MIN_UNKNOWNS=1000000` (forces the
tiled backend, `cpu_compressed`), captures every delivered batch (361 angles, two polarisation
systems, 722 columns per case) and then checks each delivered column on every row against the dense
matrix of the same mesh, with the product's own dense error routine. `r_A = b − A x` uses the dense
matrix, `r_H = b − H x` the retained tiled operator; the split "retained-system term" / "operator
term" is the equilibrated error of `r_H` and of `r_A − r_H`.

### 2.1 Results at 9031e3af (measured, `raw/tiled/`)

`off` = every column solved directly, `auto` = baseline angular reconstruction,
`shared` = patched tree with the support-aware proposal switched on for the tiled factor in memory.

| Case | Unknowns | Mode | Backend's own error | All-row equilibrated | Columns > 1e-12 | Retained-system term | Operator term | Field vs dense (peak-normalised, worst channel) |
|---|---|---|---|---|---|---|---|---|
| coatLarge | 5,832 | off | 4.1e-15 | 9.5e-15 | 0 | 8.9e-17 | 9.5e-15 | 1.0e-13 |
| coatLarge | 5,832 | auto | 1.3e-13 | **1.44e-12** | **15** | 1.44e-12 | 9.5e-15 | 8.6e-12 |
| coatLarge | 5,832 | shared | 4.1e-15 | 9.5e-15 | 0 | 1.5e-16 | 9.5e-15 | 1.0e-13 |
| egg_coat | 5,801 | off / auto / shared | 3.6e-15 | 1.1e-14 | 0 | 1.0e-14 | 2.9e-15 | 2.2e-11 |
| nested εr 100 | 3,320 | off | 1.2e-14 | **2.93e-12** | **65** | 2.87e-12 | 2.7e-13 | 4.1e-10 |
| nested εr 100 | 3,320 | auto / shared | 1.2e-14 | **1.31e-12** | **38** | 1.22e-12 | 2.7e-13 | 8.4e-11 |
| nested εr 200 | 3,304 | off / auto / shared | 1.4e-14 | **1.40e-12** | **337** | 4.2e-14 | 1.39e-12 | 1.1e-11 |
| nested εr 400 | 3,288 | off / auto / shared | 1.3e-14 | **5.32e-12** | **361** | 4.04e-12 | 2.63e-12 | 8.5e-10 |
| bodies100mm | 4,348 | all | 3.9e-15 | 3.7e-15 | 0 | ≤1.6e-16 | 3.7e-15 | 3.8e-13 |
| tilted60 (near contact) | 4,473 | all | 9.5e-15 | 1.1e-15 | 0 | 1.0e-15 | 7.7e-17 | 4.9e-12 |
| rotated80 (asymmetric) | 2,896 | all | 3.1e-15 | 1.3e-15 | 0 | 1.1e-16 | 1.2e-15 | 5.0e-13 |
| sheet100 (sheet + dielectric) | 1,566 | all | 6.2e-14 | 6.2e-14 | 0 | 6.2e-14 | 1.9e-16 | 9.2e-11 |
| s48_100 (sheet + dielectric) | 1,211 | all | 4.8e-13 | 4.8e-13 | 0 | 4.8e-13 | 3.3e-16 | 5.5e-10 |
| pec800 (PEC control) | 3,248 | all | 7.0e-15 | 5.0e-16 | 0 | ≤3.4e-16 | 4.1e-16 | 3.8e-14 |
| d_three (dielectric control) | 3,148 | all | 8.8e-15 | 1.4e-15 | 0 | ≤7.3e-17 | 1.4e-15 | 2.3e-13 |
| d_nested (dielectric control) | 3,272 | all | 3.7e-15 | 1.9e-16 | 0 | ≤1.9e-16 | 7.8e-17 | 4.1e-15 |
| bodies600, bridge60 | 4,348 / 4,473 | all | — | — | — | — | — | tiled assembly refuses: "Off-diagonal rank exceeds 256" (no solution delivered) |

Reading of the table:

1. **Angular-QR leak (coatLarge).** Same mechanism as in the hierarchical backend: 1,960 rows have
   exactly zero excitation, the reconstruction basis leaks into them, and the tiled factor accepts on
   the physical residual only. The backend reports 1.3e-13 and accepts; the all-row equilibrated error
   is 1.44e-12. The far field is not visibly affected (8.6e-12).
2. **No all-row equilibrated acceptance outside sheets (nested εr ≥ 100).** `CompressedFactor`
   computes the equilibrated error and applies one correction only when the operator is a
   sheet-dielectric system (`compressed/factor.py`, `_sheet_errors`, `_sheet_refine`,
   `reconstruction_errors`; read). For every other geometry the acceptance is the physical residual.
   The nested high-contrast cases therefore pass natively at 1.2e-14 to 1.4e-14 while 9 % to 100 % of
   the columns are above 1e-12 on all rows. This happens with direct solves too, so it is not a
   reconstruction problem.
3. **Two different causes inside item 2.** εr 100 is dominated by the retained-system term (the tile
   solve stops once the physical criterion is met). εr 200 is dominated by the operator term (the
   tiles are fitted to 1e-14 relative to the block, which is too coarse for weak rows). εr 400 has
   both. Only the first is observable at run time from the retained operator.
4. **Sheet systems are protected already** and pass (sheet100, s48_100), as do the PEC and ordinary
   dielectric controls and the asymmetric / near-contact cases that the tiled assembly accepts.
5. The field error of nested εr 400 on tiles (8.5e-10) exceeds the 1e-10 field target while the
   backend reports 1.3e-14. This is the one case in this section where an unreported residual becomes
   a failed strict field comparison.

### 2.2 Automatic recovery versus forced tiled (measured)

`reject=assembly` makes the hierarchical assembly raise its normal rejection (in memory), so that the
product's own recovery path builds tiles.

| Case | Fields identical to forced tiled | All-row equilibrated | Columns > 1e-12 | Seconds (recovery / forced) |
|---|---|---|---|---|
| coatLarge | yes (bit for bit) | 1.44e-12 | 15 | 85 / 73 |
| egg_coat | yes | 1.1e-14 | 0 | 91 / 78 |
| nested εr 100 | yes | 1.31e-12 | 38 | 36 / 28 |
| bodies100mm | yes | 3.7e-15 | 0 | 46 / 40 |
| bridge60 | — | — | — | both refuse (rank limit) |

The recovery path adds no numerical behaviour of its own. The warning "GHOST switched from
hierarchical to tiled compression" was emitted in every recovery run. Whatever is fixed for forced
tiled is fixed for recovery.

Limit of this test: the rejection was forced at the first interaction list. A rejection late in the
assembly, or one caused by a real `MemoryError`, was not exercised.

### 2.3 Shared protections, in-memory prototypes (measured, `raw/tiled_prototype/`)

Prototype A: the support-aware proposal of the research patch used by the tiled factor
(`supportall=1`). Prototype B: the tiled factor's existing sheet-only equilibrated check and
correction applied to every geometry (`eqall=N`, up to N corrections, nothing raised).
Prototype C: tiles fitted to 1e-15 or 1e-16 instead of 1e-14 (`tiletol=`).

| Case | Prototype | All-row equilibrated | Columns > 1e-12 | Retained-system | Operator | Field vs dense | Corrections used |
|---|---|---|---|---|---|---|---|
| coatLarge | A | 9.5e-15 | 0 | 1.5e-16 | 9.5e-15 | 1.0e-13 | — |
| coatLarge | A + B | 9.5e-15 | 0 | 1.5e-16 | 9.5e-15 | 1.0e-13 | 0 (never triggered) |
| nested εr 100 | A + B (auto) | 2.7e-13 | 0 | 1.2e-14 | 2.7e-13 | 1.9e-12 | 1 per batch (3.7e-12 → 1.4e-16 on the retained operator) |
| nested εr 100 | B (direct) | 2.7e-13 | 0 | 1.2e-14 | 2.7e-13 | 1.9e-12 | 1 |
| nested εr 200 | A + B | 1.40e-12 | 337 | 4.2e-14 | 1.39e-12 | 1.1e-11 | 0 (retained operator already passes) |
| nested εr 200 | A + B + C (1e-15) | 5.3e-14 | 0 | 4.2e-14 | 2.2e-14 | 1.0e-11 | 0 |
| nested εr 400 | A + B | 2.63e-12 | 361 | 1.1e-13 | 2.63e-12 | 8.2e-11 | 1 (4.0e-12 → 3.4e-15) |
| nested εr 400 | A + B + C (1e-15) | 2.0e-13 | 0 | 1.1e-13 | 2.0e-13 | 1.4e-11 | 1 |
| nested εr 400 | A + B + C (1e-16) | 1.1e-13 | 0 | 1.1e-13 | 1.1e-16 | 1.4e-11 | 1 |
| egg_coat, d_three, pec800, sheet100 | A + B | unchanged, all pass | 0 | | | unchanged | 0, 0, 0, sheet path as before |

Allowing six corrections instead of one changed nothing: one was always enough when any was needed.
Prototype B cost no measurable time (28 s with and without, nested cases).

Prototype C is a diagnosis, not a proposal: at 1e-15 the retained tiles are 172 MB and 175 MB for a
dense matrix of 175 MB. A uniform tighter tile tolerance is equivalent to storing the dense matrix.
The correct form is the one the hierarchical backend is getting: a row-scaled (equilibrated) fit, so
that only weak rows are fitted more tightly.

### 2.4 Cost of the tiled backend at these sizes (measured)

| Case | Backend | Seconds | Retained bytes (two systems) | Dense equivalent per system |
|---|---|---|---|---|
| coatLarge | hierarchical | 37 | 131 MB | 544 MB |
| coatLarge | tiled | 73 | 543 MB + 414 MB | 544 MB |
| nested εr 100 | tiled | 28 | 158 MB + 174 MB | 176 MB |

At 3,000 to 6,000 unknowns the tiled backend stores 76 % to 100 % of the dense matrix and is about
twice as slow as the hierarchical one. This is relevant to the owner's direction: for systems this
size, a rejected hierarchical assembly would be better served by dense LU when it fits, which the
memory forecast can decide. I did not measure tiles above 6,000 unknowns, where they are meant to
pay off.

### 2.5 Remediation recommendations for tiles

1. Make the all-row equilibrated error part of `CompressedFactor.reconstruction_errors` and
   `CompressedFactor.solve` for **every** geometry, not only sheets: the code exists
   (`_sheet_errors`, `_sheet_refine`) and prototype B is exactly that. Keep the limit at 1e-12 and
   keep "one correction, then reject" as it is for sheets.
2. Use the support-aware proposal for the tiled factor (prototype A). Best done by removing the
   per-factor flag altogether (§3).
3. Operator term in weak rows: tiles need a row-scaled fit, as planned for the hierarchical backend.
   Until then, a case such as nested εr 200 cannot be detected at run time from the retained
   operator; the equilibrated check of item 1 does not see it. The honest interim behaviour is the
   existing one for the hierarchical backend: exact sample rows in the acceptance (the tiled
   `reconstruction_errors` returns no sample-row result at all today).
4. After a rejection by item 1, the next step should be chosen by the forecast (dense LU if it fits),
   not presented as a user choice. The current message for bodies600 / bridge60 tells the user to
   "Select Automatic, or Dense explicitly"; under the one-solver direction that selection should not
   exist.

## 3. Priority 2 — support-aware QR patch

What the patch does (read): `HMatrixFactor.__init__` reads `GHOST_HMATRIX_SUPPORT_QR`; `sweep.solve`
calls `_support_qr` instead of `_sweep_qr` when `factor.support_qr` is true. `_support_qr` finds rows
that are exactly zero in the remainder after both projections, runs the original proposal on the
other rows only, and scatters the result into a zero matrix. It falls back to the original proposal
when every row is active or when the active rows are fewer than the columns.

All tests below are measured: synthetic systems through the product's `sweep.solve` with the dense
factor (`scripts/syn3.py`, `syn4.py`, `syn5.py`, `raw/support_qr/`), plus the product runs of §2 and
§4. "Fallback columns" are columns the product re-solved directly after rejecting a reconstruction.
Every delivered column in every synthetic test passed the dense acceptance (≤ 1e-12): with a dense
factor the patch can only change cost, never delivered accuracy.

### 3.1 Findings

| # | Topic | Result | Severity |
|---|---|---|---|
| S1 | Factor classes | The flag is read only by the hierarchical factor. With the flag set, the tiled backend still leaks (coatLarge 1.44e-12, 15 columns), and the dense factor still pays avoidable fallbacks. Setting `support_qr` on the tiled and dense factors in memory works (coatLarge 9.5e-15, 0 columns). | High |
| S2 | Fewer active rows than columns | The exclusion leaves the leak in place. 100 active rows, 144 columns, weak zero-excitation rows: flag off and patch are identical (284 of 288 columns fall back). Without the exclusion: 0 fall back, 21 direct solves instead of 326. Same for 100/256, 40/144, 3/144. The proposal works on a short matrix; the exclusion is not needed. With a factor that has no all-row acceptance, the excluded case would be a delivered error rather than a cost. | High |
| S3 | Row scaling frozen at the first batch | Rows with zero excitation in batch 1 get scale 1 forever. When a later batch excites them weakly, reconstruction quality drops: with matrix rows scaled 1e-8 and entries 1e-6 in batch 2, the patch falls back for 55 of 144 columns (flag off: 143); with entries 1e-10, 130 (flag off: 286). A prototype that gives such rows the scale of the first batch that excites them (only rows whose retained basis entries are all exactly zero, so nothing retained is re-weighted) gives 0 fallbacks in all seven changing-support cases. Efficiency only, not accuracy, as long as the acceptance is all-row. | Medium |
| S4 | Temporary memory of `value[active]` | Peak live memory of one `sweep.solve` call, in units of one batch (16·n·columns bytes), n = 4,000, 256 columns: flag off 4.13 (first batch) and 3.02 (later). Patch: 4.13 with full support, **5.13 with a single zero row** (worst case: one extra batch-sized copy), 4.09 with one third zero rows, 3.46 with 90 % zero rows. | Low |
| S5 | Forecast and refusal | `hmatrix_forecast` budgets 32 MiB + 12 batch-sized arrays for the right-hand-side workspace (read). The worst case above is 5.13, so the patch fits the existing budget and needs no forecast change. The forecast is advisory for this workspace (`forecast_is_hard_limit=False`), so an allocation failure is handled by S6, not by refusal. | Low |
| S6 | `MemoryError` and cancellation | Injected at both internal calls, in the first batch and in a later batch: both propagate to the caller unchanged, the retained basis is bit-identical afterwards, and a retry of the same batch succeeds (4.99e-16). `ValueError` / `LinAlgError` are absorbed as before and the batch is solved directly (5.1e-16). One wrinkle: after a failure in the very first batch the row scale stays frozen from the failed batch. Harmless if the batch is retried; relevant only if a different batch follows. | Low |
| S7 | Releasing / reusing the scaled buffer | Not done by the patch; the scaled remainder stays alive while the active-row copy is factored. That is the +1 batch of S4. It can be avoided by compacting active rows in place when the support is not full, but it is inside the budget and I would not spend complexity on it. | Low |
| S8 | Retained basis reuse and restart | Capacity 40, six batches, weak zero rows: patch accepts 6 of 6 batches with 26 direct solves; flag off accepts 0 with 580. No restart anomaly. | None |
| S9 | Full, sparse, zero, near-zero support | Full support: bit-for-bit the original path. Denormal entries in otherwise-zero rows: rows count as active, patch inactive, behaviour equals flag off (declines to compress, all direct). One 1e-30 entry in one row: handled. The patch never drops a nonzero by magnitude; that is the right, conservative rule. All-zero batch: handled by the caller before the proposal. | None |
| S10 | Multi-batch through the product driver | Every product run in this review is two batches (256 + 105 angles) per system through `twod/fields.py`. Patch on the PR #77 head with weighted fitting: coatLarge 4.97e-13, 0 of 722 columns over (without the patch 1.89e-12, 47 columns); egg_coat and bridge60 unchanged and passing. | None |

### 3.2 Verdict

The correction is mathematically right (a basis vector with a nonzero entry in a row where every
right-hand side is exactly zero can only add error there) and I found no input for which it delivers
a worse answer than the original. It should become the unconditional internal behaviour of
`sweep.solve` for dense, hierarchical and tiled factors, with no flag, after:

1. applying it in `sweep.solve` itself rather than through a per-factor attribute (S1);
2. removing the "fewer active rows than columns" exclusion, keeping only "all rows active" and
   "no active row" as the cases that use the original proposal (S2);
3. regression tests through `sweep.solve`: zero-row leak with weak rows; fewer active rows than
   columns; support changing between batches; restart; `MemoryError` and cancellation leave the
   basis untouched; full support is bit-identical to the old path.

Optional, efficiency only: the row-scale rule of S3.

It is not a substitute for the all-row equilibrated acceptance. It removes one source of error; the
acceptance is what turns the other two (early stop, weak-row operator error) into a correction or a
rejection instead of a delivered column.

## 4. Priority 3 — PR #77

### 4.1 What the PR changes (read)

The default of `hmatrix_compact_sampling()` goes from off to on; documentation and one test follow; a
manual / path-triggered Windows workflow and its driver script are added. The compact code path
itself is already on main. It replaces the list of scaled row samples plus `np.vstack` by one
preallocated array that is filled with `np.divide(..., out=...)` and then consumed by the pivoted
factorisation. The arithmetic performed on each element is the same operation on the same operands,
so equality of results is expected bit for bit, not merely to rounding. It applies only when all
sampled values are double-precision complex; otherwise the legacy path runs.

### 4.2 Equivalence on Linux (measured, `raw/pr77/`)

Three variants per case: baseline tree (legacy), baseline tree with the flag set, PR head with nothing
set. "Identical" means the 722 complex field values are bit-identical, and maximum rank, retained
bytes and every coefficient / block counter agree.

| Case | Unknowns | Max rank (two systems) | Flag on main vs legacy | PR head vs legacy | All-row equilibrated (same in all three) | Columns > 1e-12 |
|---|---|---|---|---|---|---|
| coatLarge | 5,832 | 38 / 35 | identical | identical | 5.53e-12 | 722 |
| egg_coat | 5,801 | 42 / 41 | identical | identical | 1.18e-12 | 46 |
| bridge60 (near contact) | 4,473 | 42 / 41 | identical | identical | 3.0e-14 | 0 |
| tilted60 (near contact, rotated) | 4,473 | 47 / 45 | identical | identical | 2.0e-14 | 0 |
| bodies600 | 4,348 | 32 / 29 | identical | identical | 1.54e-12 | 722 |
| nested εr 100 | 3,320 | 47 / 50 | identical | identical | 8.09e-11 | 722 |
| d_nested | 3,272 | 63 / 62 | identical | identical | 4.2e-14 | 0 |
| pec800 | 3,248 | 13 / 15 | identical | identical | 3.3e-14 | 0 |
| rotated80 (asymmetric) | 2,896 | 49 / 48 | identical | identical | 8.6e-13 | 0 |
| airfoil | 2,166 | 61 / 57 | identical | identical | 2.5e-13 | 0 |
| sheet100 | 1,566 | 32 / 32 | identical | identical | 1.6e-14 | 0 |

Interactions, PR head against baseline with the same option, on coatLarge, bridge60 and egg_coat:

| Option | Result |
|---|---|
| Projection check on | identical (3 of 3); the check ran (`projection_check: True`) |
| Direct flux on | identical (3 of 3) |
| Weighted fitting | identical (3 of 3) |
| Coating accuracy tight (coatLarge) | identical; rank 108 / 54 in both |
| PR head with the flag set to 0 | identical to baseline (3 of 3): the kill switch works |
| PR head + support-aware QR patch + weighted | runs; coatLarge 4.97e-13 with 0 columns over; differs from the unpatched result by design (3.5e-11 in the field) |

Total: 53 comparisons, 53 bit-identical. The failures in the last two columns of the first table
(coatLarge, bodies600, nested εr 100, egg_coat) are the known baseline failures of the hierarchical
backend. They are the same number before and after; PR #77 neither causes nor cures them.

### 4.3 Resources

Small systems on this host (measured, runs shared the machine): peak resident memory differs by −2 %
to +3 % between legacy and PR head with no consistent sign (for example coatLarge 685 / 702 MiB,
egg_coat 659 / 649 MiB, d_nested 436 / 425 MiB). Below about 6,000 unknowns the change is not
measurable.

The PR's own benchmark (`scripts/benchmark_twod_compact_sampling.py` at the PR head, sheet-scale case,
30,212 unknowns, 4 threads, hierarchical backend, each solve in a fresh process), rerun by me with
nothing else running on this Linux host (measured, `raw/pr77_benchmark/`):

| Mode | Order | Bit-identical | Peak, legacy → compact | Peak change | Seconds, legacy → compact | Time change |
|---|---|---|---|---|---|---|
| disk | legacy first | yes | 3,348 → 2,879 MiB | −14.01 % | 268 → 255 | −4.9 % |
| disk | compact first | yes | 3,287 → 2,864 MiB | −12.86 % | 250 → 250 | −0.1 % |
| separate | legacy first | yes | 2,839 → 2,644 MiB | −6.89 % | 304 → 298 | −1.7 % |
| separate | compact first | yes | 2,720 → 2,615 MiB | −3.88 % | 284 → 296 | +4.1 % |

The separate / compact-first configuration is the one the Windows CI matrix does not contain. The
time differences change sign with the order of the two runs, so they are an order effect, not an
effect of the change. The peak reduction does not change sign.

### 4.4 Windows CI evidence for 92aeac9a (read from the job logs, not run by me; `raw/ci/`)

| Job | Result | Bit-identical | Peak, legacy → compact | Peak change | Time change |
|---|---|---|---|---|---|
| compare (disk, legacy first) | success | yes | 2,917 → 2,549 MiB | −12.60 % | −1.41 % |
| compare (disk, compact first) | success | yes | 2,915 → 2,556 MiB | −12.34 % | +0.46 % |
| compare (separate, legacy first) | success | yes | 2,391 → 2,415 MiB | **+1.01 %** | −1.43 % |
| windows (0) | success | — | 188 tests, 212.9 s | | |
| windows (1) | success | — | 188 tests, 129.3 s | | |

Observations: one run per configuration, so the ±1.5 % time differences are within what a shared
runner produces and carry no information. The disk-mode benefit agrees with my Linux rerun (§4.3).
In separate mode Windows shows +24 MiB where Linux shows −105 to −195 MiB; with one Windows run I
cannot say whether that is a platform difference or run-to-run variation. There is no separate /
compact-first job on Windows. One mesh (sheet scale) only.

### 4.5 Failure paths (read)

Cancellation checkpoints, the rejection path and the `MemoryError` path are those of the existing
code; the PR changes which branch is taken by default, not the handlers. The compact branch holds one
sample array where the legacy branch briefly holds the list and its stacked copy, so its transient
demand is lower, never higher; a memory refusal that passes for legacy passes for compact. A
`MemoryError` in either branch reaches the same handler in `runtime.hierarchical` and leads to the
tiled recovery of §2.2. I did not inject failures into the compact branch specifically.

### 4.6 Recommendation

Merge PR #77. It is a pure resource change with exact numerical equivalence in everything I could
measure. Three notes for the description, none blocking:

1. State the benefit as "12 % to 14 % lower peak in disk-paired mode; between +1 % and −7 % in
   separate mode; no time change", which is what the PR's CI and my rerun show together.
2. Keep `GHOST_HMATRIX_COMPACT_SAMPLING=0` as a kill switch for one release, then delete the legacy
   branch and the variable. Under the one-solver direction a permanent second sampling path is
   untested surface.
3. The new workflow runs three 30,000-unknown Windows jobs when its own two files change or on manual
   dispatch. That is a reasonable scope; it should not be widened to every solver change.

## 5. Priority 4 — accuracy policy

### 5.1 What the three current targets measure

| Target | Observable at run time? | What it bounds |
|---|---|---|
| Physical residual ≤ 1e-12 | yes | the equations in the units they were assembled in; dominated by the strongest rows |
| Equilibrated residual ≤ 1e-12 (all rows) | yes, on the retained operator; on the exact operator only with a dense matrix or exact sample rows | every equation relative to its own scale; the only one of the three that sees weak rows |
| Peak-normalised complex field ≤ 1e-10 | no (needs a dense reference) | the delivered quantity, but only where a reference exists |

### 5.2 The proposed engineering targets, in the same units

| Engineering limit | Equivalent relative error of the complex field at that sample |
|---|---|
| magnitude 0.00001 dB | 1.15e-6 |
| phase 0.00001° | 1.75e-7 |

A peak-normalised complex error ε at a sample L dB below the channel peak is a relative error
ε·10^(L/20) there. So the proposal allows ε = 1.75e-7 at the peak, 1.75e-9 at −40 dB and
**1.75e-11 at −80 dB**. Two consequences:

1. The phase clause is always the binding one (6.6 times tighter than the magnitude clause). The
   magnitude clause adds nothing as long as both are stated at the same number.
2. The proposal is not uniformly looser than the present 1e-10 field target. At a −80 dB sample it is
   5.7 times **tighter**. It is looser only for samples above about −65 dB.

Whether the −80 dB clause matters depends on whether such samples exist. In the 25 distinct cases of
this review the deepest monostatic null is −51 dB (d_nested at 10 GHz), then −48 dB (egg_mid) and
−40 dB (airfoil, rotated80, d_three); **no case has a single sample below −80 dB**. A magnitude null
of that depth needs the complex amplitude to pass through zero, which on a one-parameter angle sweep
happens only by symmetry. The clause is therefore untested by this evidence and, I expect, by most of
the 88 comparisons in the handoff; that should be checked by counting samples below −60 dB in that
set before the clause is advertised as verified.

### 5.3 Replication of the 88-comparison claim (measured, `raw/policy/engineering_metrics_compressed_vs_dense.txt`)

Claimed: 88 dense-reference comparisons, 23,430 columns, all pass the engineering targets, 56 pass
every strict check. Mine, from the runs of §2.3 and §4 that stored both fields: 74 runs, 53,428
columns (many are the same case under configurations that proved bit-identical, so about 25 are
independent).

| Check | Passing runs of 74 |
|---|---|
| Engineering targets (dB and phase through −80 dB) | **74** |
| Strict field ≤ 1e-10 | 57 |
| All-row residuals ≤ 1e-12 on every column | 46 |

Worst engineering values: 3.1e-8 dB (rotated80) and 1.9e-7° (egg_coat, baseline hierarchical), that
is 300 times and 50 times inside the limits. The pattern of the claim is reproduced: everything
passes the engineering targets while a third fails a strict check.

### 5.4 How residual error becomes field error (measured, `scripts/pol.py`, `raw/policy/`)

Dense LU on the product mesh; the delivered solution is replaced in memory by the first-order
solution of a system whose matrix entries are each perturbed by a relative amount η with random
phase, which is a solve with backward error about η on every row. Amplification = peak-normalised
field error ÷ realised equilibrated error (it was constant over η = 1e-12, 1e-10, 1e-8 in every case).

| Case | Condition estimate | Amplification | Deepest null | Field error if equilibrated error sits at the 1e-12 limit | Phase error then (limit 1e-5°) |
|---|---|---|---|---|---|
| pec800 | 9.7e2 | 14 | −5 dB | 1.4e-11 | 1.2e-9° |
| s48_100 (sheet) | 1.8e4 | 127 | −31 dB | 1.3e-10 | 7.2e-8° |
| sheet100 | 2.5e4 | 229 | −31 dB | 2.3e-10 | 2.5e-7° |
| d_three | 2.1e4 | 394 | −36 dB | 3.9e-10 | 4.3e-7° |
| nested εr 400 | 1.1e6 | 429 | −16 dB | 4.3e-10 | 1.1e-7° |
| nested εr 25 | 1.0e5 | 432 | −15 dB | 4.3e-10 | 1.0e-7° |
| nested εr 100 | 2.8e5 | 472 | −11 dB | 4.7e-10 | 4.0e-8° |
| cyl_strong | 1.2e4 | 616 | 0 dB | 6.2e-10 | 3.3e-8° |
| c_base (coating) | 1.0e5 | 1,015 | −18 dB | 1.0e-9 | 2.9e-7° |
| d_nested | 4.0e4 | 1,211 | −21 dB | 1.2e-9 | 3.6e-7° |
| rotated80 | 2.7e4 | 2,004 | −40 dB | 2.0e-9 | **1.0e-5°** |
| egg_mid | 6.6e6 | 17,652 | −48 dB | 1.8e-8 | **1.15e-5°** |

Findings:

1. **The strict targets are not mutually consistent.** A solve that sits at the residual limit fails
   the 1e-10 field target in 11 of 12 cases. Passing the residual gates does not imply passing the
   field comparison; this, not a solver defect, explains most of the "passes residuals, fails field"
   rows (for example tilted60 on the production path: equilibrated 2.0e-14, field 1.8e-10).
2. **The residual limit is not over-strict for the engineering targets.** For rotated80 and egg_mid a
   solve at exactly 1e-12 lands on the phase limit (1.0e-5° and 1.15e-5°). Loosening the residual
   limit by a factor of ten would put both outside the engineering target. The present limit is about
   where the engineering target needs it for the worst-conditioned cases, and has 30 to 10,000 times
   margin for the others.
3. Amplification is not predicted by the condition estimate (nested εr 400: 1.1e6 and 429; rotated80:
   2.7e4 and 2,004). A conditioning-based rule for when to trust residuals would be unreliable.
4. The surface unknowns are far more sensitive than the field for sheet and coating systems
   (solution change ÷ field change of 1e5 for sheet100 and s48_100). A test that compares solution
   vectors instead of fields would be needlessly strict there.

### 5.5 Discretisation error (measured)

Same solver, two meshes, dense LU.

| Case | Panels per wavelength | Peak-normalised difference | Largest magnitude difference | Largest phase difference |
|---|---|---|---|---|
| pec800 | 10 → 20 | 2.4e-3 | 0.024 dB | 0.20° |
| pec800 | 20 → 40 | 1.5e-3 | 0.012 dB | 0.14° |
| s48_100 | 10 → 20 | 8.9e-4 | 0.10 dB | 0.61° |
| s48_100 | 20 → 40 | 3.9e-4 | 0.055 dB | 0.36° |
| c_base, d_nested, nested εr 100 | 10 → 20 → 40 | exactly 0 | — | — |

The last row is a negative result: for those files the mesh is fixed by the segment counts in the
geometry, the density setting had no effect, and the comparison says nothing. For the two cases that
did refine, the discretisation error is 0.01 to 0.1 dB and 0.1° to 0.6°: three to four orders of
magnitude above the engineering targets and eight to nine above the solver limits. The solver limits
are therefore not what bounds physical accuracy; their value is that they are exact, cheap, mesh-
independent tripwires for implementation errors.

### 5.6 Counterexamples searched for

"Negligible numerical error, meaningful physical error" — none found at engineering scale. The
largest solver-induced field error anywhere in this review is 1.4e-9 peak-normalised (egg_coat,
baseline hierarchical backend, 46 columns over the residual limit), which is 2.1e-8 dB and 1.9e-7°.
The nearest things to a counterexample:

- nested εr 400 on tiles: backend reports 1.3e-14, true all-row equilibrated error 5.3e-12, field
  8.5e-10. The danger is not the size but that the reported number is wrong by a factor of 400.
- egg_mid and rotated80: no margin between the residual limit and the engineering phase limit.
- any channel that is small by symmetry (a deep null or a cross-polarised term): the engineering
  proposal then demands more than the present strict target, and no fixture exercises it.

Not examined in this round: interior resonances and a frequency scan through one (the highest
condition estimate here is 6.6e6); bistatic patterns, which have genuine deep nulls; higher basis
order; losses close to zero.

### 5.7 Recommendation

1. **Run-time gates (production): unchanged.** Physical and all-row equilibrated residual ≤ 1e-12,
   enforced identically by dense, hierarchical and tiled factors (§2.5, §3.2). These are the only
   quantities the solver can see, and §5.4 shows the limit is where the engineering target needs it.
2. **Field comparison with dense LU at 1e-10: keep the measurement, change its role.** Record it in
   every validation run and alert on change against the stored value for that fixture, but do not use
   1e-10 as a pass / fail gate: it is unreachable for well-behaved solves on 11 of 12 cases here. This
   is a change to test bookkeeping, not to any solver threshold.
3. **Engineering acceptance for validation reports: adopt, with two corrections.** State it as one
   complex criterion (relative error ≤ 1.75e-7 for samples at or above −80 dB of the channel peak,
   absolute error ≤ 1.75e-11 of the peak below it); the separate dB clause is redundant. And add at
   least one fixture with samples below −60 dB (a bistatic or symmetric-null case) before calling the
   −80 dB clause verified.
4. **No user-facing accuracy setting.** Nothing here calls for one. The solver should hold the gates
   and choose its own route to them.

## 6. Findings by severity

| # | Severity | Finding | Where |
|---|---|---|---|
| F1 | High | Tiled factor accepts on the physical residual only (except sheets): nested εr 100/200/400 deliver 65/337/361 of 722 columns over 1e-12 all-row equilibrated while reporting 1.2e-14 to 1.4e-14; εr 400 field error 8.5e-10. | §2.1 |
| F2 | High | Tiled backend has the angular-QR leak; the research patch does not reach it because only the hierarchical factor reads the flag. | §2.1, §3 S1 |
| F3 | High | Support-aware proposal skips the case "fewer active rows than columns", where the leak remains. | §3 S2 |
| F4 | Medium | Tile fit at 1e-14 relative to the block is too coarse for weak rows (εr 200, 400); invisible from the retained operator; the tiled acceptance has no exact sample rows. | §2.1, §2.3 |
| F5 | Medium | Row scaling frozen at the first batch costs avoidable direct solves when support changes; also frozen by a failed first batch. | §3 S3, S6 |
| F6 | Medium | Strict field target 1e-10 is inconsistent with the residual limits; used as a gate it fails healthy solves. | §5.4 |
| F7 | Medium | Engineering proposal's −80 dB clause is untested (no sample below −51 dB in any fixture) and is tighter than the present field target there. | §5.2 |
| F8 | Low | At 3,000 to 6,000 unknowns the tiled backend stores 76 % to 100 % of the dense matrix and takes about twice the hierarchical time; dense LU would be the better recovery when it fits. | §2.4 |
| F9 | Low | PR #77 memory benefit is firm in disk-paired mode (−12 % to −14 %) and small or absent in separate mode (+1 % Windows CI, −4 % to −7 % Linux). | §4.3, §4.4 |
| F10 | Low | Support-aware proposal can hold one extra batch-sized copy (5.13 vs 4.13 batch units, worst case); inside the forecast's 12-batch budget. | §3 S4 |
| — | None | PR #77 numerical equivalence: 53 of 53 bit-identical. Automatic recovery equals forced tiled. `MemoryError` and cancellation in the proposal propagate and leave the basis intact. | §4.2, §2.2, §3 S6 |

## 7. Implementation priorities

In order of value for "one automatic solver":

1. One acceptance for all factor classes: all-row equilibrated error on the retained operator, one
   correction, then reject. Tiles already contain the code for sheets; lift the restriction (F1).
2. Support-aware proposal unconditional in `sweep.solve`, exclusion removed, with the regression
   tests of §3.2 (F2, F3). Then delete the flag.
3. Merge PR #77; schedule removal of the legacy sampling branch.
4. Row-scaled fitting for tiles as for the hierarchical backend, and exact sample rows in the tiled
   acceptance (F4).
5. Forecast-driven choice after a rejection (dense LU when it fits) instead of a message asking the
   user to choose a method (F8).
6. Reclassify the 1e-10 field comparison as a tracked metric; add a deep-null fixture (F6, F7).
7. Row-scale rule for rows first excited in a later batch (F5).

Items 1 and 2 reduce elapsed time as well as risk: every rejected reconstruction is paid for twice,
and the synthetic cases show 284 of 288 columns re-solved where none need be.

## 8. What I did not check, and weaknesses of this review

- Nothing was run on Windows or macOS. Windows statements are from CI logs.
- Tiles above 6,000 unknowns; spooled (on-disk) tiles; `GHOST_TILE_PROCESSES` above one.
- A hierarchical rejection that happens late, or from a real out-of-memory condition.
- Failure injection inside the compact-sampling branch.
- Cloud Codex's planned implementations (full-row refinement, automatic contact ordering, geometry-
  aware forecast) were not available and are not reviewed. The claim that refinement plus weighted
  fitting removes 695 residual failures on nested εr 100/200/400 is **not reproduced here**; my tiled
  prototypes address the tiled backend only.
- The prototypes of §2.3 are in-memory replacements of a few lines, tested on 6 to 8 cases each. They
  show that the approach works; they are not implementations.
- Synthetic tests of §3 use a dense factor and random well-conditioned matrices with one block of
  weak rows; they probe the control flow, not every physical structure.
- The airfoil is in the PR #77 comparison (0.65 GHz, inches, 2,166 unknowns) but not in the
  perturbation study: the entry I queued there used 1 GHz in metres, which the product refused on
  memory grounds (111,332 unknowns), correctly.
- The perturbation study of §5.4 uses one random perturbation per case; amplification for a specific
  structured error (a compression error, say) can differ. The measured compressed-versus-dense cases
  of §5.3 are consistent with it (tilted60: about 9,000).
- Two earlier versions of my perturbation script reused one perturbation matrix for both polarisation
  systems. Their outputs are kept in `raw/policy_discarded/` and are not used.
- Bit-identity was checked on fields and summary counters, not on every stored block.
- bodies600 and bridge60 could not be examined on tiles (assembly refuses).

## 9. Reproduction

```
# worktrees (disposable)
git worktree add --detach W/base  9031e3af37857db4cd78c330b57722d0f03885a4
git worktree add --detach W/sup   9031e3af37857db4cd78c330b57722d0f03885a4 && (cd W/sup && git apply support-9031e3af.patch)
git worktree add --detach W/p77   92aeac9a7ae52eabbd8ec7e11b2b40163e7b86ac
git worktree add --detach W/sup77 92aeac9a7ae52eabbd8ec7e11b2b40163e7b86ac && (cd W/sup77 && git apply support-9031e3af.patch)
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1

# tiled, forced / shared support proposal / recovery
python scripts/rq.py W/base/tools/GHOST geo/coatLarge.geo 1 meters out.json rhs=auto env=GHOST_HMATRIX_MIN_UNKNOWNS:1000000
python scripts/rq.py W/sup/tools/GHOST  geo/coatLarge.geo 1 meters out.json rhs=auto supportall=1 env=GHOST_HMATRIX_MIN_UNKNOWNS:1000000
python scripts/rq.py W/base/tools/GHOST geo/coatLarge.geo 1 meters out.json rhs=auto reject=assembly
# tiled prototypes
python scripts/rq.py W/sup/tools/GHOST geo/n5_cw_m400.geo 1 meters out.json rhs=auto supportall=1 eqall=1 tiletol=1e-15 env=GHOST_HMATRIX_MIN_UNKNOWNS:1000000
# full lists (TAG ROOT GEO FREQ UNITS OUT options); edit the paths in the lists first
bash scripts/trun.sh scripts/lt1.txt 3 out/t1 rq.py     # tiled matrix
bash scripts/trun.sh scripts/lt2.txt 1 out/t2 rq.py     # prototypes (lt3.txt likewise)
bash scripts/trun.sh scripts/lp1.txt 3 out/p1 rq.py     # PR #77
python scripts/cmp77.py out/p1 ; python scripts/sm.py "out/t1/*.json" dofs native physical equilibrated columns_over_1e12 field
# support-aware proposal
python scripts/syn3.py W/sup/tools/GHOST syn3.json ; python scripts/syn4.py W/sup/tools/GHOST syn4.json ; python scripts/syn5.py W/sup/tools/GHOST syn5.json
# policy
bash scripts/trun.sh scripts/lpol.txt 1 out/pol pol.py ; python scripts/polsum.py out/pol ; python scripts/eng.py out/p1 out/t2
# PR's own benchmark on Linux
(cd W/p77/tools/GHOST && python scripts/benchmark_twod_compact_sampling.py separate --reverse --threads 4 --out sep_rev.json)
```

Geometry files are in `geo/` here and in `../ghost-2d-angular-qr-weighted-review/geo/` (coatLarge,
egg_coat, nested εr 100/200/400, bridge60, tilted60, bodies100mm). Paths inside the list files were
replaced by `SCRATCH` and must be edited.

| Evidence | Location |
|---|---|
| Tiled matrix, 45 runs + 5 recovery | `raw/tiled/` |
| Tiled prototypes, 20 runs | `raw/tiled_prototype/` |
| PR #77 Linux comparisons, 59 runs + summary | `raw/pr77/` |
| PR #77 own benchmark on Linux | `raw/pr77_benchmark/` |
| PR #77 Windows CI extract | `raw/ci/pr77_windows_ci_extract.json` |
| Support-aware proposal tests | `raw/support_qr/` |
| Policy: perturbation, mesh, engineering metrics | `raw/policy/` |
| Discarded policy outputs (script error) | `raw/policy_discarded/` |
