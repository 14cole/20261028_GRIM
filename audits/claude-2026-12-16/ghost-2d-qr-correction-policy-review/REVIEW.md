# GHOST 2D — support-aware angular QR, equilibrated correction, accuracy policy, tiled sharing, cost

Independent review of evidence commit `09e4b381625f73e384ac921a199be70666e70e36`
(branch `benchmarks/ghost-2d-qr-review-c88ee17c`), baseline
`9031e3af37857db4cd78c330b57722d0f03885a4`, follow-up to my review `c88ee17c`.

Everything in this folder was measured by me unless a line says "reported" or "by reading".
No product code, threshold, default, branch or pull request was changed. The two patches were
applied only in disposable worktrees that no longer exist.

## 0. Verdicts

| | Question | Verdict |
|---|---|---|
| A | Patch 01 (support-aware QR) ready? | **Yes, for the hierarchical factor.** All five defects I reported against the earlier research patch are fixed. Two small follow-ups are recommended (§2.3, §2.4); neither is a correctness defect. |
| B | Patch 02 (equilibrated correction) ready? | **Yes, with one gap to close first or immediately after:** a correction that fails its check ends the run with no retry (§3.4). The correction itself is correct, costs nothing when not needed, and caused no change in 23 control pairs. |
| C | Combined ready? | **Yes.** 695 → 0 reproduced exactly (44 / 303 / 348 → 0). No regression found. |
| D | Extend unconditionally to all factor classes? | **QR proposal: yes** (tiled and dense), after the in-place rescale of §2.3. **Correction: yes for the tiled factor.** Shared in memory it fixed every reconstruction leak on tiles (§5). It does not fix weak-row operator error, on either backend. |
| E | Engineering criterion technically justified? | **Yes as a statement of output agreement, no as a replacement for the residual gates.** It passed in 157 of 157 archived comparisons and 95 of 95 of my runs, including 34 runs that fail the 1e-12 residual limit by up to 500×. Its null fixture does not test null accuracy (§4.3). |
| F | 1e-10 field criterion suitable as a regression metric? | **Yes, as a tracked metric, not a hard gate.** It fails with all residuals passing in 14 of my runs, purely from conditioning; near a resonance the gap is unbounded (measured 7.1e-9 at residual 2.4e-13). |
| G | Recommended tiled remediation? | Share the QR proposal and the checked correction; add exact sample rows to the tiled acceptance; when the sample rows fail or the tile storage forecast approaches dense, go to dense LU. **Do not row-scale tile fits**: it removes the error and all of the compression (§5.2). |
| H | Remaining efficiency opportunities? | Five, ranked in §7. The largest is not in the patches: the default (standard) fit still delivers 722 of 722 columns over the limit on nested and thick-coating cases, and the weighted fit that fixes them costs +2 % to +30 % operator storage. |

Claimed "≈6 % additional time on tight-coating and nested cases": **not reproduced as a total, and
not excludable on this host.** Every deterministic cost counter is identical with and without the
patches. The only attributable cost is in the solve phase: 0.0 to +0.7 s, which is 0 % to +3 % of
the run. Run-to-run spread on this host was 5 % to 38 %, so a 6 % total cannot be resolved here
(§6).

## 1. What was tested

| Item | Value |
|---|---|
| Baseline | `9031e3af` (worktree `base`) |
| Patch 01 | `patches/01-support-qr.patch`, SHA-256 `43d584ca…` (worktree `qr`) |
| Patch 02 on 01 | `patches/02-retained-check.patch`, SHA-256 `21d5e137…` (worktree `chk`) |
| Kit | ZIP SHA-256 `dfdf5060…f1ec4` verified; all files in `SHA256SUMS` match. The earlier `support-9031e3af.patch` was not applied. |
| Host | Linux x86-64, 4 cores, 15 GiB, Python 3.13, NumPy 2.4.6, SciPy 1.17.1, one BLAS thread |
| Windows, macOS | **Not tested.** |
| Kit scripts | Read, not executed. Archived arrays loaded with pickling disabled. |
| Product unit tests | `tests/test_twod_support_qr.py` 7 of 7 pass, `tests/test_twod_sheet_refinement.py` 11 of 11 pass, in the patched tree. The full suite was not run. |

Harness: `scripts/rq.py` runs one case through the public solver with compression forced, captures
every delivered batch, and then solves the same discretisation with dense LU. For each delivered
column it computes the all-row equilibrated backward error against the exact dense matrix, and
splits it into a retained-system term (residual on the compressed operator) and an operator term
(the difference between compressed and exact operator applied to the solution).

## 2. Priority 1 — patch 01, support-aware QR

### 2.1 Synthetic tests through `sweep.solve` (`raw/synthetic/syn6.json`)

Dense factor, 1,000 unknowns, direct solves counted. "Off" is the baseline behaviour.

| Case | Direct solves off → on | Worst equilibrated error off → on | Note |
|---|---|---|---|
| Stable support, weak zero-excitation rows, 3 batches | 513 → 28 | 5.2e-16 → 4.9e-16 | off falls back every batch |
| Silent rows receive 1e-3 / 1e-6 / 1e-10 in batch 2 | 199 / 199 / 513 → 56 | 7.7e-16 / 2.5e-13 / 3.0e-13 → 5.0e-16 | 1 support restart, 0 fallbacks |
| One entry of 1e-30 appears in a silent row | 513 → 57 | unchanged | never dropped by magnitude |
| 100 active rows, 144 columns (rows < columns) | 326 → 21 | 1.0e-12 → 4.7e-16 | exclusion removed, works |
| 3 active rows, 144 columns | 124 → 3 | 1.0e-12 → 4.7e-16 | |
| Retained capacity 40, 6 batches (restart path) | 580 → 26 | 8.8e-13 → 4.7e-16 | |
| Denormal entries in otherwise-zero rows | 288 → 288 | unchanged | rows are active, as they must be |
| Full support, 144 and 256 columns | bit-identical solutions | | |
| Support grows by 150 rows per batch | 731 → 168 | 9.2e-13 → 5.0e-16 | 5 support restarts |
| Support shrinks by 150 rows per batch | 735 → 161 | 9.8e-13 → 2.0e-15 | |
| **Support alternates between two halves** | **71 → 171** | unchanged | **regression, see §2.3** |

Failure injection (first batch and a later batch):

| Injected | Result |
|---|---|
| `MemoryError` inside the QR | propagates, basis unchanged, retry succeeds |
| `InterruptedError` (cancellation) | propagates, basis unchanged, retry succeeds |
| `ValueError` in the basis routine | absorbed, batch solved directly, 5.2e-16 |
| Ledger refuses "active rows" (1.39 MB asked) | **propagates as `MemoryError` out of `sweep.solve`** |
| Ledger refuses "basis expansion" (0.46 / 0.30 MB asked) | **same** |
| Failed first batch, then a different support | 1 support restart, 4.9e-16 |

Workspace, in units of one batch (4,000 unknowns, 256 columns): 3.48 with the patch off; with it on
3.48 at full support, 3.48 with one third zero rows, 3.46 with 90 % zero rows, and **4.13 in the
worst case (a single zero row)**. The worst case equals the previous research patch's cost; the
common cases cost nothing extra.

### 2.2 Real geometries

Support-aware QR was used in 15 of the 23 control cases (those with a region that receives no
direct illumination). Support restarts: 0 in every real run. Fallback batches: 0 in every run.

| Case (weighted fit unless stated) | Columns over 1e-12, base → patch 01 | Worst error, base → patch 01 |
|---|---|---|
| coatLarge | 47 → 0 | 1.89e-12 → 4.97e-13 |
| coatLarge, tight coating fit | 28 → 0 (measured with 01+02; correction did not fire) | 1.70e-12 → 2.70e-13 |
| coatLarge, standard fit | 722 → 722 | 5.53e-12 → 4.25e-12 (operator error remains) |
| nested εr 100 / 200 / 400 | 44 / 303 / 348 → 44 / 303 / 348 | unchanged |

Patch 01 alone removes the leak wherever the leak is the only problem. It does nothing on the
nested cases because there the leak is not from the proposal (§3.1).

### 2.3 Finding: a changing support discards the whole basis (low; efficiency only)

When a row that was silent at the last reset becomes active, the patch resets the retained basis.
That is safe, and it is why accuracy is intact. But the basis rows of those silent rows are exactly
zero, so the basis remains valid if the row is simply given its scale. Prototype in memory
(`scripts/syn7.py`, five lines replacing the reset):

| Case | Direct solves: off / patch 01 / prototype |
|---|---|
| Support alternates between two halves | 71 / 171 / **58** |
| Same, one half weak rows | 398 / 171 / **58** |
| Support grows by 150 rows per batch | 731 / 168 / **107** |
| One 1e-30 entry appears | 513 / 57 / **29** |
| Silent rows receive 1e-3 or 1e-10 | 199, 513 / 56 / 56 |
| Stable support; capacity 40; shrinking support | identical to patch 01 |

Worst equilibrated error with the prototype: 2.0e-15. It is never worse than patch 01 and never
worse than off. No real geometry I ran triggers the reset, so this matters only for unconditional
use (verdict D): a dense or tiled factor on a geometry whose illuminated rows change through the
sweep.

### 2.4 Finding: a ledger refusal for optional scratch aborts the solve (low to medium)

The active-row copy and the basis expansion are optional; the batch can always be solved directly.
When the memory ledger refuses either request the patch raises `MemoryError`, and nothing between
`sweep.solve` and the public entry point catches it (by reading; the propagation out of
`sweep.solve` is measured). A run that would have completed at the baseline can therefore abort at
the memory limit. Recommendation: on refusal, return "no proposal" so the batch is solved directly,
and count it in the evidence.

### 2.5 Should it be unconditional?

Yes, after §2.3. It is a property of the right-hand sides, not of the factor. In memory on the
tiled factor it removed the leak (coatLarge 15 → 0 columns, §5). On the dense factor the synthetic
tests above are the evidence: full support is bit-identical, and every other case is equal or
better except the alternating one that §2.3 removes.

## 3. Priority 2 — patch 02, equilibrated correction

### 3.1 Reproduction of the nested cases

1 GHz, first-order elements, 361 azimuths, both polarisations, one thread, right-hand-side
compression automatic, weighted hierarchical fit. Columns over 1e-12 of 722 delivered.

| Case | Base | Patch 01 | 01 + 02 | Reported |
|---|---|---|---|---|
| nested εr 100 | 44 | 44 | **0** | 44 / 44 / 0 |
| nested εr 200 | 303 | 303 | **0** | 303 / 303 / 0 |
| nested εr 400 | 348 | 348 | **0** | 348 / 348 / 0 |
| Total | 695 | 695 | **0** | 695 → 0 |

Exactly reproduced.

| Case | Worst error base → 01+02 | Retained-system term after | Operator term after | Field vs dense, base → after | Corrected |
|---|---|---|---|---|---|
| εr 100 | 1.14e-12 → 2.86e-14 | 3.8e-16 | 2.9e-14 | 3.1e-11 → 5.1e-12 | 40 columns, one batch, system 1 |
| εr 200 | 2.01e-12 → 9.62e-14 | 2.2e-16 | 9.6e-14 | 1.9e-10 → 1.7e-11 | 40 columns |
| εr 400 | 2.61e-11 → 4.00e-13 | 1.9e-15 | 4.0e-13 | 1.1e-9 → **4.8e-10** | 40 columns |
| εr 100, compression off | 2.10e-12 (95 columns over) → 2.85e-14 (0) | 6.9e-16 | 2.9e-14 | 4.4e-11 → 5.1e-12 | 361 columns |

The failing columns here come from the retained-system solve being accepted on the physical
criterion while its equilibrated error is above the limit. That is why patch 01 changes nothing and
patch 02 removes all of them.

### 3.2 What the patches do not fix

The default fit is `standard`, not `weighted`. With the default fit, with or without the patches:

| Case, standard fit | Columns over | Worst error | Term | Field vs dense |
|---|---|---|---|---|
| nested εr 100 / 200 / 400 | 722 / 722 / 722 | 8.1e-11 / 1.2e-10 / 5.1e-10 | operator | 6.7e-10 / 3.1e-9 / 1.7e-8 |
| coatLarge | 722 | 4.25e-12 | operator | 1.9e-11 |
| bodies600, bodies100mm | 722, 713 | 1.5e-12, 1.6e-12 | operator | 1.5e-11, 7.9e-12 |
| egg_coat | 46 | 1.18e-12 | operator | 1.4e-9 |
| ringB (second-order elements) | 86 | 1.04e-12 | operator | 2.6e-11 |

The correction fires on the nested cases (40 columns) and passes its own check, because the check
uses the compressed operator, where the weak-row error is invisible. This is not a defect of patch
02. It is the remaining, larger problem: these cases need the weighted fit (or an equivalent) to be
the automatic behaviour.

### 3.3 The εr 400 case, separated by error source

| Source | Size | How measured |
|---|---|---|
| Reconstruction leak / retained solve accepted on the wrong criterion | 2.6e-11 before, **1.9e-15 after** 01+02 | retained-system term |
| Compressed-operator error in weak rows | **4.0e-13** equilibrated | operator term |
| Amplification from residual to field | ≈ 1,200 (condition 1.1e6) | field ÷ equilibrated |
| Field difference from dense | 4.8e-10 = 4.0e-13 × 1,200 | direct |
| Dense-reference uncertainty | dense residual 1.7e-16, so ≈ 2e-13 in the field | same amplification |
| Discretisation error | not measured for this body (no closed form); 2.7e-4 for the cylinder fixture at similar mesh density (§4.3) | — |

So the remaining field failure is operator error multiplied by conditioning, not solve error.
Tightening only the weighted fit, in memory:

| εr 400, 01+02 | Fit 1e-12 (now) | Fit 1e-13 | Fit 1e-14 |
|---|---|---|---|
| Worst equilibrated error | 4.0e-13 | 3.5e-14 | 1.5e-14 |
| Field vs dense | 4.8e-10 | **1.7e-11** | 2.6e-12 |
| Operator storage (two systems) | 179 MB | 220 MB (+23 %) | 300 MB (+68 %) |
| Largest rank | 96 | 256 | 436 |
| Seconds | 20 | 24 | 44 |

At 1e-13 on the baseline (no patches) the result is still 343 columns over: the tighter fit and the
correction are both needed. The standard fit at 1e-14 still has 361 columns over (2.3e-12): a
uniform tighter tolerance is not a substitute for weighting.

The condition failure (1.1e6 against a limit that passes 5.5e5) is a property of the discretised
problem. The dense matrix is the same matrix. No solver change can remove it; only the formulation
or the mesh can.

### 3.4 Finding: a failed correction ends the run (medium)

Injection in memory: the correction raises its rejection whenever it is needed
(`raw/injection/`).

| Run | Result |
|---|---|
| nested εr 100 and εr 400, compression forced | run ends with `HMatrixRejected`; message says dense would fit in 0.77 GiB, "automatic_retry: false" |
| coatLarge tight (correction not needed) | unaffected |
| Same with the Automatic policy | dense LU is selected at this size, so the path is not reached; not exercised at a size where Automatic picks the hierarchical backend |

By reading `execution/options.py`: a tile replay is added only for the sheet-specific rejection
class and for integrity errors. The non-sheet correction raises the plain rejection class, so no
replay is added; remaining admitted candidates are tried, and if there are none the run fails.
Before patch 02 the same columns would have been delivered (above the limit); after it, a failed
correction is a hard stop. That is the right direction for integrity, but the automatic solver
should recover. Recommendation: treat a failed non-sheet correction like the sheet one (one
retry on the next admitted backend, dense LU first when it fits).

### 3.5 Safeguards (by reading, plus the unit tests)

After a correction the code recomputes the residual on the retained operator and re-evaluates
physical, scaled, exact-sample-row and equilibrated errors; any value over 1e-12 or non-finite
raises. The release integrity check is untouched. The sample-row maximum is recorded. One
difference from the uncorrected path: a sample-row failure after a correction raises instead of
triggering the one-time operator rebuild at a tighter tolerance. I did not find a case that
reaches it.

### 3.6 Controls, baseline against 01+02

23 pairs: airfoil, rotated80, bodies600, bodies100mm, bridge60, tilted60, d_nested, d_three,
pec800, sheet100, s48_100, c_base, c_mag, circ_mag, egg_mid, egg_coat (standard and weighted),
coatLarge (standard, weighted, tight), ringB, res384, null544. In every pair the delivered error
is identical or lower, the field difference is identical or lower, ranks and storage are identical,
and there are no fallbacks, no restarts and no rejections. The correction fired in one control
(airfoil, 35 columns, 3.9e-12 → 1.6e-16 on the retained operator).

## 4. Priority 3 — accuracy policy

### 4.1 Independent recomputation of the 157 records (`scripts/arch.py`, `raw/policy/`)

| | Study 1 | Study 2 | Reported |
|---|---|---|---|
| Comparisons | 88 (27 distinct cases, 25,418 points) | 69 (14 distinct cases, 29,466 points) | 88, 69 |
| Strict (field 1e-10 and numerical) | 56 | 43 | 56, 43 |
| Engineering (0.00001 dB and 0.00001°) | 88 | 69 | 88, 69 |
| Engineering and numerical | 59 | 46 | 59, 46 |
| Complex criterion `sin(1e-5°)` with 1e-4 floor | 88 | 69 | — |
| Field 1e-10 alone | 76 | 58 | — |
| Numerical fails, field passes | 20 | 15 | — |
| Numerical passes, field fails | 3 | 3 | — |

No disagreement with any archived flag. The complex criterion and the separate dB/phase pair never
disagree on these records. Worst complex value: 1.61e-8 (limit 1.745e-7, margin 11×). The 157
records are 41 distinct cases; only the null fixture (2 records per study) has any sample below
−60 dB.

### 4.2 What the complex criterion is

`sin(1e-5°)` = 1.745e-7. Above the floor it is the phase limit applied in every direction, which
makes it 6.6 times tighter than the dB clause radially (0.00001 dB is 1.151e-6 relative). Below the
floor (1e-4 of the channel peak, −80 dB) it is an absolute limit of 1.745e-11 of the peak. It is a
single number, has no discontinuity at nulls, and I would use it in place of the two separate
clauses.

### 4.3 The null fixture (`scripts/nullcheck.py`)

| Quantity | Mine | Reported |
|---|---|---|
| Observation angles per polarisation | 498 | 498 |
| Samples below −80 dB (VV) | 112 | 112 |
| Deepest sample | −84.9615 dB | ≈ −84.96 dB |
| My dense field against archived reference | bit-identical (difference 0.0) | — |
| Compressed against dense, peak-normalised | 6.56e-13 | — |
| Complex criterion value | 4.75e-9 (margin 37×) | passes |

Reproduced. But my own series solution for the same cylinder has an **exact zero** at that angle
(−298 dB in double precision). The dense solution differs from the series by 5.7e-5 of the peak
there (2.7e-4 at worst). So the "−84.96 dB null" is the discretisation error itself sitting where
the true field vanishes. The fixture shows that the compressed solver reproduces the dense solver
in a region of tiny values; it does not show that either is accurate in a null. Measured against
the series, the complex criterion value is 0.57, against a limit of 1.7e-7. This is expected and
not a solver defect, but the fixture should be described as a consistency test.

Deeper and finer: 1,088 panels gives a −97 dB floor, complex value 6.6e-9 (margin 26×);
second-order elements 5.2e-9 (margin 33×).

### 4.4 My own runs: 95 audited runs (`raw/policy/engc_all.txt`)

Coatings, magnetic media (c_mag, circ_mag), asymmetric and rotated pairs, near-contact, nested
high contrast, resonance, deep nulls, hierarchical and tiled.

| | Count of 95 |
|---|---|
| Complex criterion passes | 95 |
| dB clause passes, phase clause passes | 95, 95 |
| Field 1e-10 passes | 66 |
| Residual limit passes (no column over 1e-12) | 61 |
| Residual fails, complex criterion passes | **34 of 34** |
| Residual passes, field 1e-10 fails | **14** |
| Residual fails, field 1e-10 passes | 19 |

Smallest margins of the complex criterion: 5.1× (nested εr 400, standard fit, residual 5.1e-10),
7.8× (egg_mid), 11.6× (nested εr 200 standard). Worst phase 1.3e-6°, worst magnitude 2.7e-7 dB.

Two conclusions follow directly.

1. The engineering criterion cannot replace the residual gates. It accepts a solution whose
   equilibrated residual is 500 times over the limit. It measures the output of one sweep; the
   residual measures whether the equations were solved.
2. The 1e-10 field criterion is not implied by the residual gates. The 14 runs are c_base and
   tilted60 (1.8e-10), egg_coat weighted (1.4e-10), egg_mid (5.8e-10), nested εr 400 (4.8e-10),
   res384 (2.1e-9) and the resonance case below. All have residuals between 2e-14 and 5e-13. None
   is caused by the patches: each of these cases also fails the field criterion at the baseline.

### 4.5 Resonance counterexample (`scripts/resfind.py`, `scripts/pol.py`, `raw/resonance_null/`)

Lossless εr 16 cylinder, radius 0.14 m, 544 panels. Analytic H-parallel resonance of order 9 at
1.129275464636 GHz, quality factor ≈ 6.6e4. Dense LU perturbation study: amplification (field
change ÷ equilibrated residual) is ≈ 125 away from the resonance and rises to 81,686 at
f₀·(1 + 1.1e-5), where the condition number is 5.7e7; it grows without bound toward the pole
(roughly condition ÷ 700).

Compressed solver at that frequency, baseline and 01+02 identical:

| Quantity | Value |
|---|---|
| Worst equilibrated error | 2.4e-13 (0 of 722 columns over) |
| Field vs dense | **7.1e-9** (71× over 1e-10) |
| Complex criterion | 7.1e-9 (margin 25×), phase 4.0e-7° |
| Same body 0.1 % off resonance | field 2.2e-11 |

Extrapolated, not measured: a residual sitting exactly at the 1e-12 limit at this frequency would
give about 8e-8 in the field and 4.4e-6° in phase, still inside the engineering limit by a factor
of two; closer to the pole, or with a sample 60 dB down in the same sweep, it would not be. So no
fixed residual limit guarantees either field criterion for all problems. The existing condition
warning is the correct guard for this regime and should stay.

### 4.6 Recommendation

- Keep as hard gates: the residual limits as they are, the sampled-row and integrity checks, the
  condition warning.
- Keep field-vs-dense 1e-10 as a tracked regression metric per fixture, compared with its own
  history, not with a universal limit. It is the most sensitive detector of operator error
  (§3.3), which is exactly why it also reacts to conditioning.
- If an engineering acceptance is wanted, use the complex form with the floor, state that it is
  output agreement with the dense solution of the same discretisation, and require the numerical
  gates alongside it ("engineering and numerical", 59 + 46 of the archived records).
- No new user-facing setting is needed for any of this.

## 5. Priority 4 — tiled backend

All runs force the tiled backend in the 01+02 tree; "shared" switches on, in memory, the QR flag
for the tiled factor and routes its existing sheet-only check through the generalised correction.

### 5.1 Sharing (`raw/tiled/`)

| Case | Unknowns | Columns over: tiles as patched → shared | Worst error → shared | Operator term (shared) |
|---|---|---|---|---|
| coatLarge | 5,832 | 15 → **0** | 1.44e-12 → 9.5e-15 | 9.5e-15 |
| nested εr 100 | 3,320 | 38 → **0** | 1.31e-12 → 2.7e-13 | 2.7e-13 |
| nested εr 200 | 3,304 | 337 → 337 | 1.40e-12 → 1.40e-12 | 1.4e-12 |
| nested εr 400 | 3,288 | 361 → 361 | 5.32e-12 → 2.63e-12 | 2.6e-12 |
| egg_coat, d_three, pec800, sheet100 | | 0 → 0 | pass | |

The patches as submitted do not reach the tiled factor at all (first column equals my previous
review). Sharing is safe and removes every reconstruction and retained-solve failure. What remains
on εr 200 and 400 is tile operator error in weak rows, which the tiled acceptance cannot see
because it has no exact sample rows; its own reported error is about 1e-14 on those runs.

### 5.2 Row-scaled tile compression: a negative result

Prototype: tiles compressed in row-equilibrated units (row multipliers 1 ÷ row maximum, taken from
a first pass), both existing gates kept.

| Case | Columns over | Worst error | Tiles still compressed | Operator storage vs dense |
|---|---|---|---|---|
| nested εr 100 | 0 | 1.8e-16 | 0 of 128 (was 36) | 177 + 177 MB vs 176 MB |
| nested εr 200 | 0 | 7.9e-15 | 0 of 128 (was 36) | 175 + 175 vs 175 |
| nested εr 400 | 0 | 3.4e-15 | 1 of 128 (was 44) | 172 + 173 vs 173 |
| coatLarge | 0 | 1.6e-16 | 4 of 512 (was 188) | 545 + 539 vs 544 |
| pec800 | 0 | 4.3e-16 | 56 of 128 (unchanged) | 169 + 34 vs 169 |

It is accurate because almost nothing is compressed any more. At the tile tolerance of 1e-14,
equalising the rows makes the off-diagonal tiles numerically full rank. This is the dense matrix
stored in tiles, with tile overhead. A first attempt of mine attached the hook in the wrong place
and had no effect; those six runs are kept in `raw/tiled_discarded/` and must not be read as
results.

Caveat: I scaled rows only, with unit column multipliers and the existing 1e-14 tolerance. A
two-sided scaling or a looser scaled tolerance might retain some compression; I did not test that.

### 5.3 Recommendation, in order

1. Share the support-aware proposal and the checked correction with the tiled factor. Two small
   changes; removes all leak and retained-solve failures on tiles.
2. Add exact sample rows to the tiled acceptance, with the same equilibrated measure the
   hierarchical backend uses, so that weak-row operator error is detected (εr 200 and 400 above).
3. On detection, or when the tile storage forecast is above roughly three quarters of dense, use
   dense LU when it fits. At 3,000 to 6,000 unknowns the tiled operator is already 76 % to 100 % of
   dense, so nothing is lost. This keeps the memory advantage where tiles have one (large problems
   with well-separated tiles) and gives it up only where it does not exist.
4. Do not tighten or row-scale the tile fit globally.

## 6. Priority 5 — performance

Alternating fresh processes, one at a time on an otherwise idle machine, order rotated between
repetitions (base-qr-chk, chk-qr-base, qr-base-chk), compression forced, no dense reference, no
capture hook. 173 runs. `raw/bench/`, summary in `raw/bench/_summary.json`.

| Case | Unknowns | Reps | CPU s median base / 01 / 01+02 | Fastest rep base / 01 / 01+02 | Spread within base | Solve + reconstruction s, median base / 01 / 01+02 | Peak MiB base / 01+02 | Operator MB base / 01+02 | Inverse MB | Max rank | Direct solves base / 01 / 01+02 | Refinement steps base / 01+02 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| airfoil | 2166 | 3 | 9.78 / 10.29 / 9.84 | 9.77 / 9.27 / 8.90 | 5 % | 1.19 / 1.33 / 1.31 | 245 / 245 | 58 / 58 | 38 | 61 / 61 | 72 / 70 / 70 | 16 / 16 |
| rotated80 | 2896 | 3 | 12.48 / 12.44 / 11.82 | 12.37 / 12.15 / 10.96 | 11 % | 1.91 / 2.04 / 1.71 | 316 / 316 | 107 / 107 | 57 | 49 / 49 | 80 / 80 / 80 | 38 / 38 |
| bodies100mm | 4348 | 3 | 17.36 / 17.97 / 17.16 | 17.24 / 17.49 / 17.04 | 8 % | 2.80 / 2.50 / 2.83 | 384 / 384 | 133 / 133 | 62 | 33 / 33 | 80 / 80 / 80 | 46 / 46 |
| bridge60 | 4473 | 3 | 38.22 / 37.98 / 38.41 | 36.41 / 36.73 / 38.30 | 19 % | 3.50 / 3.59 / 3.20 | 429 / 431 | 172 / 172 | 224 | 42 / 42 | 80 / 80 / 80 | 17 / 17 |
| tilted60 | 4473 | 3 | 30.87 / 31.45 / 31.90 | 28.06 / 28.27 / 29.15 | 26 % | 2.99 / 2.72 / 2.80 | 396 / 381 | 178 / 178 | 122 | 47 / 47 | 80 / 80 / 80 | 12 / 12 |
| d_three | 3148 | 3 | 13.71 / 12.65 / 13.30 | 11.97 / 12.25 / 11.76 | 21 % | 1.82 / 1.92 / 2.17 | 347 / 349 | 116 / 116 | 83 | 43 / 43 | 80 / 80 / 80 | 17 / 17 |
| pec800 | 3248 | 3 | 11.81 / 11.14 / 11.01 | 9.05 / 9.41 / 9.60 | 35 % | 1.35 / 1.37 / 1.41 | 295 / 297 | 57 / 58 | 34 | 15 / 15 | 73 / 73 / 73 | 21 / 21 |
| coatLarge, standard | 5832 | 3 | 28.15 / 29.72 / 29.32 | 28.07 / 27.41 / 28.48 | 23 % | 4.21 / 4.22 / 4.74 | 588 / 588 | 260 / 261 | 121 | 38 / 38 | 72 / 72 / 72 | 30 / 32 |
| coatLarge, tight | 5832 | 6 | 51.31 / 49.70 / 50.97 | 45.37 / 48.59 / 46.24 | 21 % | 4.28 / 4.14 / 4.27 | 625 / 624 | 291 / 291 | 121 | 108 / 108 | 72 / 72 / 72 | 30 / 32 |
| coatLarge, weighted | 5832 | 6 | 29.13 / 29.83 / 30.36 | 25.42 / 27.02 / 28.32 | 37 % | 3.89 / 3.96 / 4.57 | 592 / 592 | 264 / 264 | 121 | 39 / 39 | 72 / 72 / 72 | 30 / 32 |
| egg_coat, weighted | 5801 | 3 | 31.91 / 32.67 / 31.51 | 31.08 / 29.39 / 29.47 | 21 % | 8.35 / 7.80 / 7.68 | 560 / 561 | 214 / 215 | 121 | 47 / 47 | 284 / 284 / 284 | 32 / 32 |
| nested εr 100, standard | 3320 | 6 | 13.91 / 13.90 / 14.28 | 13.02 / 11.90 / 12.42 | 17 % | 2.36 / 2.27 / 2.55 | 363 / 363 | 140 / 140 | 71 | 50 / 50 | 80 / 80 / 80 | 46 / 46 |
| nested εr 100, weighted | 3320 | 6 | 16.22 / 15.40 / 15.78 | 14.56 / 14.39 / 14.71 | 25 % | 2.85 / 2.73 / 3.18 | 401 / 401 | 179 / 180 | 71 | 82 / 82 | 80 / 80 / 80 | 46 / 46 |
| nested εr 400, weighted | 3288 | 6 | 15.85 / 16.22 / 16.46 | 13.87 / 15.49 / 15.34 | 38 % | 2.17 / 2.41 / 2.64 | 441 / 424 | 179 / 179 | 116 | 96 / 96 | 80 / 80 / 80 | 31 / 31 |
| egg_coat 2.6 GHz, weighted | 13186 | 1 | 105.95 / — / 110.33 | — | — | 35.82 / — / 36.73 | 1312 / 1311 | 568 / 569 | 321 | 43 / 43 | 722 / — / 722 | 52 / 52 |

Reading it:

- **Deterministic counters are identical** in all 15 cases: operator and inverse storage (within
  1 MB, the cached scaling vectors), maximum rank, geometry coefficient evaluations, direct solves
  (airfoil 72 → 70), fallbacks, rebuilds (none). Refinement steps rise from 30 to 32 on coatLarge.
  Peak memory is unchanged within 4 %.
- **Totals are inside the noise.** Sum of medians: 426.7 s base, 432.4 s with 01+02 (+1.4 %). Per
  case −6.8 % to +4.2 %, with both signs, while the spread among repetitions of the same code is
  5 % to 38 %. Assembly, which the patches do not touch, moves by ±20 % between repetitions.
- **Attributable part.** The patches can only change the solve and reconstruction stages. Median
  change there: nested εr 100 weighted +0.33 s, nested εr 400 weighted +0.47 s, nested standard
  +0.19 s, coatLarge weighted +0.68 s, coatLarge standard +0.53 s, coatLarge tight −0.01 s, large
  egg +0.92 s; others −0.7 to +0.35 s. That is 0 % to +3 % of the run. It is consistent with what
  was added: one more operator product and error evaluation per batch, and one extra batch solve
  when a correction fires.
- **The reported ≈6 %**: not reproduced. Tight coating shows no change in six repetitions. Nested
  cases show +2 % to +3 % attributable, +4 % at most in totals. A 6 % effect on Windows cannot be
  excluded from here; it would have to come from the same solve-stage work, which is small in
  absolute terms on these cases.

Limits of this benchmark: one host, shared hardware, short runs (10 to 110 s), three or six
repetitions. It can bound the effect, not measure a 2 % difference.

## 7. Ranked findings and recommendations

| # | Severity | Finding | Recommendation |
|---|---|---|---|
| 1 | High (pre-existing, not caused by the patches) | The default standard fit delivers 722 of 722 columns over the limit on nested εr 100/200/400, coatLarge, bodies600, and partial failures on egg_coat and ringB. All from weak-row operator error, invisible to every check on the compressed operator. Patches do not change this. | Make the weighted fit the automatic behaviour where a region receives no direct illumination, or wherever exact sample rows show equilibrated error near the limit. Cost measured here: +2 % (coatLarge) to +30 % (nested) operator storage, +1 to +3 s. |
| 2 | Medium | A failed non-sheet correction ends the run; no retry. (§3.4) | Give it the same recovery as the sheet correction, dense LU first when it fits. |
| 3 | Medium | Tiled factor: patches do not apply; after sharing, weak-row operator error remains and is undetected (εr 200: 337, εr 400: 361 columns). (§5) | §5.3 steps 1 to 3. |
| 4 | Medium (negative result) | Row-scaled tile compression is accurate only by storing the dense matrix. (§5.2) | Do not adopt. |
| 5 | Medium | εr 400 weighted still fails field 1e-10 (4.8e-10) from operator error × conditioning. Fit 1e-13 gives 1.7e-11 at +23 % storage. (§3.3) | Tighten the weighted fit to 1e-13 when the condition estimate is above about 1e5, or leave as a tracked metric. The condition warning itself is intrinsic. |
| 6 | Low to medium | Ledger refusal for optional QR scratch aborts the solve. (§2.4) | Degrade to a direct solve. |
| 7 | Low | Changing support discards the basis; 171 against 71 direct solves in one synthetic case. (§2.3) | In-place rescale, five lines, prototype in `scripts/syn7.py`. Needed before unconditional use. |
| 8 | Low | The null fixture measures consistency, not null accuracy; its null depth is the discretisation error. (§4.3) | Describe it so. Add the series solution as a second reference if null accuracy is to be claimed. |
| 9 | Low | Field 1e-10 and the residual gates are independent in both directions (14 and 19 of 95 runs). (§4.4) | Field 1e-10 as tracked metric. |
| — | None | Patch 01 defects from my previous review: all fixed. 695 → 0 reproduced. No regression in 23 control pairs. Full support bit-identical. | |

Remaining efficiency opportunities (verdict H), in order of value:

1. Automatic weighting (finding 1) removes the largest number of failing columns for the least
   cost; it is an accuracy fix that also avoids later fallbacks.
2. Dense LU instead of tiles when the tile forecast is near dense (previous review: tiles take
   about twice the hierarchical time and 76 % to 100 % of dense storage at these sizes).
3. In-place rescale (finding 7).
4. Run the equilibrated check on the product already computed for the residual rather than a
   second pass; the measured solve-stage cost of patch 02 (up to 0.7 s on coatLarge with no
   correction fired) is mostly this.
5. Correct only the columns that fail instead of the whole batch (40 of 256 on the nested cases).
   Small; do it only if the solve stage ever matters.

## 8. Not checked, and weaknesses of this review

- Windows and macOS. All timing is one Linux host with 5 % to 38 % run-to-run spread.
- The full product test suite. Only the two test files the patches touch were run.
- The failed-correction path under the Automatic policy at a size where Automatic selects the
  hierarchical backend. My statement about it rests on reading the code.
- The post-correction sample-row failure path (§3.5): no case reached it.
- Two-sided or looser-tolerance tile scaling (§5.2).
- Discretisation error for anything but the circular cylinder.
- Resonance: one body, one mode. The extrapolation in §4.5 to a residual exactly at the limit is a
  calculation, not a run.
- Largest problem: 13,186 unknowns, one repetition, baseline against 01+02 only.
- The 95 policy runs are mine and are not independent of each other: many are the same geometry
  under different fits or trees.
- Kit scripts were read, not run; I recomputed from the archived arrays with my own code, so an
  error in how the archive was produced would not be detected, except for the null fixture, where
  my dense field is bit-identical to the archive.

## 9. Reproduce

```
# W = a directory of worktrees; base = 9031e3af, qr = base + patch 01, chk = qr + patch 02
git worktree add --detach W/base 9031e3af37857db4cd78c330b57722d0f03885a4      # likewise qr, chk
git -C W/qr  -c core.whitespace=cr-at-eol apply patches/01-support-qr.patch
git -C W/chk -c core.whitespace=cr-at-eol apply patches/01-support-qr.patch patches/02-retained-check.patch
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0

# one audited run (compressed, then dense reference); options are key=value
python scripts/rq.py W/chk/tools/GHOST geo/n5_cw_m400.geo 1 meters out.json rhs=auto env=GHOST_HMATRIX_EXPERIMENT:weighted
#   fit=1e-13            replace the hierarchical fit tolerance in memory
#   env=GHOST_HMATRIX_MIN_UNKNOWNS:1000000   force the tiled backend
#   tileshare=1          share QR flag and checked correction with the tiled factor (in memory)
#   tilerows=1           row-scaled tile compression prototype (two passes)
#   failcorr=1           make the correction fail whenever it is needed
#   bistatic=null        the 498-angle null fixture grid
#   dense=0 bench=1      timing run
python scripts/sa.py DIR            # table of a directory of results
python scripts/engc.py out.json DIR # policy metrics of a directory of results
python scripts/bs.py BENCH_DIR out.json

python scripts/syn6.py W/chk/tools/GHOST out.json   # patch 01 synthetic tests and injections
python scripts/syn7.py W/chk/tools/GHOST out.json   # in-place rescale prototype
python -I scripts/arch.py KIT_DIR out1.json out2.json   # 157 records from the archived arrays
python -I scripts/nullcheck.py ...                       # null fixture against dense and series
python scripts/resfind.py ; python scripts/pol.py ...    # resonance locator and dense perturbation study
# batch lists used: scripts/l1c.txt (controls), l2.txt, l2r.txt (tiled), l3.txt (resonance, nulls),
# l4.txt, l5.txt (injection), lb.txt, lb2.txt (benchmark); run with scripts/trun.sh LIST PARALLEL OUTDIR rq.py
```

Geometries not included here (`n5_cw_m*.geo`, `coatLarge.geo`, and the other controls) are in
`audits/claude-2026-12-16/ghost-2d-tiled-pr77-policy-review/geo/` or earlier audit folders on this
branch; the five generated for this review are in `geo/`.
