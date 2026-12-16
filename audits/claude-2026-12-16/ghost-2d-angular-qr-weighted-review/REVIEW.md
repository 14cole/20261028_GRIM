# GHOST 2-D: angular reconstruction (zero-row QR) and weighted H-matrix fitting — independent review

Baseline reviewed: `9031e3af37857db4cd78c330b57722d0f03885a4` (main). Host: Linux x86-64, 4 cores, ~15 GiB,
Python 3.13, NumPy 2.4.6, SciPy 1.17.1, one BLAS thread. **No Windows run was made.**

## 0. What could and could not be reviewed

**The attachment `GHOST-2D-Windows-fit-review.zip` did not reach this session.** `support-9031e3af.patch`, the
`coatLarge` fixture and the supplied scripts are not on the file system, in any upload folder, or on any
branch of the repository. Consequently:

* The candidate patch itself was **not read and not run**. Everything below about "zero-row removal" refers to
  my own in-memory prototype (`scripts/rq.py`, `scripts/syn.py`: the QR helper factors only the rows that are
  not exactly zero and re-inserts exact zeros). It implements the one-sentence description in the handoff; the
  real patch may differ (thresholds, copies, interrupt handling, memory accounting, tests).
* `coatLarge` was replaced by my own coated body `egg_coat` — 5,801 unknowns (coatLarge: 5,832), P1, 1 GHz,
  361 azimuths, VV+HH, standard coating potential, batches 256 and 105. It is a different geometry.
* Windows measurements (37,544/37,544 columns, timings, working set, commit) were not reproduced.

Product code was not modified. All behaviour changes are in-memory patches inside my scripts.

## 1. Verdicts

| | Question | Verdict |
|---|---|---|
| A | Mathematical validity of zero-row QR | **Valid.** Exactly equivalent in exact arithmetic; in floating point it removes a real contamination of the baseline. No accuracy counterexample in 45 synthetic cases and 12 solver runs. |
| B | Production readiness of the candidate patch | **Cannot be given — patch not seen.** My prototype is ready in the sense of "never worse"; the real patch needs the checks in §3.4. |
| C | Weighted fitting for selected material configurations | **Recommended as an experiment-to-default candidate** for multi-region dielectric and coated bodies: all-row audit failures fall from 16 of 44 runs to 1 of 44, at +2 % storage (median). |
| D | Weighted fitting as universal default | **Safe to enable, not sufficient alone.** Never worse than standard in 44 pairs. One audit failure remains (nested dielectric, εr ≥ 100) — and there the weighted *operator* is accurate (2.7e-14); what fails is the solve's stopping rule (§4.2). It misses the 1e-10 field criterion on 3 coated runs. |
| E | Continued usefulness of tight coating fitting | **Yes.** It is the only setting that met the 1e-10 field criterion on the coated body at 1.0 and 1.3 GHz. Cost: +45–65 % time at 5.8–7.2k unknowns, ×2.7 time and ×2.6 operator storage at 13k. Weighted + tight together is the most accurate (§4.3). |
| F | Adequacy of the reconstruction acceptance | **Not adequate against the stated 1e-12 equilibrated requirement** for H-matrix factors — but this is a property of the H-matrix solve acceptance in general, not of reconstruction: direct solves are accepted with the same failures (§2). |
| G | Memory forecasting reliability | **Inverse forecast unreliable near contact**: retained inverse 1.60× (bridge60), 1.52× (bridge600), 1.10× (bodies600) of forecast, accounted build bytes up to 2.53×. A 0.6° rotation of the same body gives 0.87×. Operator forecast fine except under tight fitting (1.18× at 5.8k, 1.66× at 13k). |
| H | Automatic selection strategy | See §7. Short form: adopt zero-row QR unconditionally; do not auto-select fitting from conditioning; add an all-row equilibrated check on the retained operator and escalate standard → weighted → tight on it. |

## 2. Main finding: the coating failure is not caused by the angular QR (on my fixture)

Coated body `egg_coat`, 5,801 unknowns, 722 columns per run, all rows audited against the same-mesh dense matrix
(`raw/q1/`). "auto" is the baseline reconstruction, "zero-row" my prototype, "off" direct solves.

| fitting | RHS mode | solver's own error | all-row physical | all-row equilibrated | columns > 1e-12 | field VV / HH |
|---|---|---|---|---|---|---|
| standard | off | 6.7e-14 | 2.1e-13 | **1.18e-12** | **46** | 5.0e-10 / 1.4e-9 |
| standard | auto | 5.7e-14 | 2.1e-13 | **1.18e-12** | **46** | 5.0e-10 / 1.4e-9 |
| standard | zero-row | 8.7e-14 | 2.1e-13 | **1.18e-12** | **46** | 5.0e-10 / 1.4e-9 |
| weighted | off / auto / zero-row | 1.5–2.1e-14 | 4.5e-14 | 8.2e-14 | 0 | 1.3e-10 / 1.4e-10 |
| tight | off / auto / zero-row | 3.7–6.6e-15 | 9.5e-15 | 6.3e-14 | 0 | 6.3e-11 / 3.6e-11 |

Batch 105 gives the same numbers to three digits. A second coated body (`egg_mid`, 5,636 unknowns) shows the same
independence from the RHS mode (standard 5.2e-13, weighted 4.9e-14, tight 4.5e-14 in all three modes).

Residual decomposition b − Ax = (b − Hx) + (H − A)x, Frobenius norms relative to ‖b‖, standard fitting, batch 256:

| RHS mode | b − Hx | (H − A)x | b − Ax |
|---|---|---|---|
| off | 4.1e-13 | 3.5e-9 | 3.5e-9 |
| auto | 9.6e-13 | 3.5e-9 | 3.5e-9 |
| zero-row | 9.5e-13 | 3.5e-9 | 3.5e-9 |

The operator term is four decades larger than the retained-system residual. No change to the QR can alter
(H − A)x. Reconstruction roughly doubles the (tiny) retained-system residual; that is immaterial.

**Why the solver accepts what the external audit rejects** (`raw/q2/eggdiag_*.json`, failing polarization):

* 94 % of the equilibrated numerator comes from the 1,879 rows with exactly zero excitation (the interior-interface
  equations). Their equilibration row scale is 6.0e-6 (median) against 1.05e-2 for the excited rows.
* The solver's metric is a max-norm with its own dimensionless scaling. Evaluated by me on **every** row with the
  **dense** residual it is 1.35e-13 — a pass. On the 64 sampled rows it is 4.5e-14. So row sampling understates
  by a factor 3 but is not the reason; the two metrics weight the weak rows about 1000× differently.
* The same holds for every failing run in §4: the solver's own error never exceeded 5e-13 in 100+ runs.

So on this fixture the answer to "does the improved QR fix the cause" is **no**; weighted or tight fitting does.
If on `coatLarge` the direct-RHS run passes the external audit while the automatic reconstruction fails it, that
is a different mechanism from the one I could reproduce, and I would need the fixture to examine it. §3.2 shows
one way such a difference can arise (small excitation amplitude or small matrix rows on the zero-excitation
equations), so the claim is plausible — just not confirmed here.

## 3. Angular QR

### 3.1 Equivalence (exact arithmetic)

Let B be the scaled, projected batch (n × c) with row set Z exactly zero and S its complement. Column norms of B and
of B_S are identical, so column pivoting selects the same columns; if B_S Π = Q_S R then B Π = Q R with Q zero on Z
and Q_S on S, Q has orthonormal columns, and R — hence the rank test on the tail norms of R and the recovery
coefficients — is unchanged. A retained basis that is exactly zero on Z keeps later remainders exactly zero on Z.

### 3.2 What the baseline does in floating point (new observation)

1. Householder QR places its reflector pivots on the first `rank` rows. When zero rows come first, `ungqr` returns
   non-zero values there. For strong directions they are rounding-level (measured 6–8e-16).
2. For the weakest retained directions (the rank cut is at 2e-15·‖B‖, i.e. at rounding level) the column is
   *normalised noise*, and its weight in the zero rows is **O(1)**: measured 1.5e-2 to 0.56 (`raw/syn.log`,
   "zero_leak" — only meaningful in cases where the support does not change).
3. Zero rows carry row scale 1, excited rows carry max|b_i|. The contaminated basis column is multiplied by that
   scale before the solve, so the absolute contamination does not shrink with the excitation.
4. In the solver run it is visible directly: with a retained basis of 105 columns, the second batch's remainder has
   4,027 non-zero rows instead of 3,922 (`qr_calls` in `raw/q1/egg_coat_std_auto_b256.json`); with zero-row removal
   3,922.

Consequences measured with a dense LU factor, n = 1000, 400 zero rows first (`raw/syn.json`):

| case | baseline | zero-row |
|---|---|---|
| unit excitation, unit matrix rows | accepted, equil. 4.9e-16 | accepted, 4.8e-16 |
| zero-excitation matrix rows × 1e-4 | accepted, equil. 2.2e-15, forward 9.9e-12 | accepted, 4.7e-16, forward 1.8e-13 |
| zero-excitation matrix rows × 1e-8 | **all 3 batches rejected and re-solved directly** (reconstructed error 2e-11) | accepted, 4.5e-16 |
| whole excitation × 1e-4 | accepted, physical 3.3e-13 (limit 1e-12), forward 9.9e-12 | accepted, 6.5e-16, forward 1.6e-13 |
| whole excitation × 1e-8 | **all batches rejected** (2.9e-9) | accepted, 7.3e-16 |
| support grows / moves between batches | accepted; 50 / 59 solves | accepted; 46 / 56 solves |

So the baseline defect is real: it costs accuracy margin (up to 500× of the 1e-12 budget consumed) and, when the
excitation or the zero-excitation rows are small in absolute units, it silently turns reconstruction into "QR plus
full direct solve". With a dense factor the final check catches it, so delivered results stay correct. With an
H-matrix factor the same contamination would be judged by the weaker acceptance of §2 — this is the one place where
I can see the baseline delivering a worse column than the candidate. I did not find such a case in solver runs.

### 3.3 Adversarial cases (prototype vs baseline, dense LU factor)

45 cases, each run for both: full / sparse / single-row / empty support; support growing, shrinking, moving;
tiny non-zero entries (1e-6 … 1e-17) in rows that were zero in the first batch; zero, duplicate and nearly
dependent columns; angular permutation; widths 32, 33, 64, 105, 256, 300; a 320-column batch whose extra rows are
non-zero only in columns the 64-column proposal does not sample; conditions 1e6, 1e10, 1e13; excitation rows
spanning 12 decades; repeated identical batches; capacity exhaustion; `auto` and `on`.

* Zero-row removal was never less accurate, never accepted a batch the dense audit rejects, and solved the same or
  fewer columns. Maximum all-row errors of delivered solutions: 9.7e-13 (prototype), 4.4e-13 (baseline), both in
  the "tiny entries + 1e-8 matrix rows" family where part of the batch falls back.
* **Pre-existing limitation, both variants:** rows that were zero in the first batch keep scale 1 for the lifetime
  of the basis. Later tiny entries there are below the rank cut and are dropped; with matrix rows scaled 1e-8 the
  delivered forward error is 5.5e-10 (prototype) / 1.2e-9 (baseline) at equilibrated 9.7e-13 / 2.2e-13 — accepted,
  inside the stated limits, but two to four decades worse than a direct solve (1.8e-13). Not caused by the
  candidate. A fix would be to refresh the row scale (and basis) when a batch's support exceeds the scale's support.

Solver runs with an H-matrix factor (12 pairs: egg_coat and egg_mid × three fittings × two widths; plus 13k
unknowns and a high-contrast dielectric): prototype and baseline agree to three digits in every audited quantity.

### 3.4 What to check in the real patch (not done — patch absent)

1. Zero test is exact (`!= 0`), on the projected remainder, per call — not cached across batches.
2. The row copy `B[S]` is a full extra n × c complex array when a single row is zero; it must be inside the memory
   forecast/refusal path, or skipped unless a meaningful fraction of rows is zero.
3. The sampled 64-column proposal must take its row set from, or be verified against, the full batch (the existing
   full-batch check does this if untouched).
4. Interrupt checkpoints and the `LinAlgError`/`ValueError` fallback still wrap the new code.
5. NaN/Inf rows: `!= 0` is true for NaN, so they stay in the factorisation and reach the existing finite checks.
6. Evidence keys unchanged, or versioned.

## 4. Weighted fitting

### 4.1 Survey (all rows audited, 361 azimuths × 2 polarizations, batch 256, P1 unless stated)

44 standard/weighted pairs, 1,211–10,674 unknowns (`raw/q2`, `raw/q3`, `raw/q4`, `raw/q6`).

| | standard | weighted |
|---|---|---|
| runs with all-row equilibrated error > 1e-12 | **16 of 44** | **1 of 44** |
| columns over 1e-12 | 7,104 | 44 |
| runs with field difference to dense > 1e-10 | 17 | 3 |
| runs the solver itself flagged | 0 | 0 |
| retained operator bytes, weighted / standard | — | median 1.02, max 1.28 |
| maximum rank, weighted / standard | — | median 1.07, max 1.64 |

Standard-fitting failures: bodies100mm 1.6e-12 (713 of 722 columns); egg_coat at 0.7 / 1.0 / 1.3 GHz 1.2e-12;
egg_coat P3 5.3e-12; d_unequal 2.3e-12; nested n5 family εr 9 / 25 / 25 lossy / 40 / 60 / 100:
1.1e-12 / 3.9e-12 / 5.6e-12 / 9.8e-12 / 2.7e-11 / 8.1e-11; rt_100 8.6e-12; rt_hi 3.0e-12; rt_lossy 5.8e-12;
rt_mag 1.9e-12; rt_g5e-6 1.1e-12. Weighted fitting brings every one of these except εr = 100 below 3.1e-13.

Passing with both: bodies600, bridge60, bridge600, tilted60, rotated80, d_nested, d_three, c_hi, c_mag, c_lossy,
c_gap, c_two, c_rev, c_rot, c_nofloat, rt_t0.03, rt_three, rt_core, n3_ccw_m25, egg_weak, egg_lossless,
circ_mag, s48_100, s48_4m20j, sheet100, sheet4m20j, c_base P2. Weighted was better on the audit metric in every
pair (never worse).

Not run: bodiesLarge, slabs4 (no local fixture); 30k unknowns; Windows.

### 4.2 Counterexample for weighted fitting (first regression)

Nested dielectric `n5_cw`, inner region εr swept (`raw/q4`, `raw/q5`):

| εr | standard | weighted | columns > 1e-12 (weighted) | solver's own error (weighted) |
|---|---|---|---|---|
| 9 | 1.1e-12 | 5.3e-14 | 0 | 4.4e-14 |
| 25 | 3.9e-12 | 8.1e-14 | 0 | 3.6e-14 |
| 40 | 9.8e-12 | 9.3e-14 | 0 | 4.4e-15 |
| 60 | 2.7e-11 | 1.4e-13 | 0 | 6.5e-15 |
| 100 | 8.1e-11 | **1.14e-12** | **44** | 2.3e-15 |
| 200 | 1.2e-10 | **2.0e-12** | **303** | 1.3e-15 |
| 400 | — | **2.6e-11** | **348** | 2.6e-15 |

* First failure between εr = 60 and 100. Condition estimate 2.8e5 (εr 100), 1.1e6 (εr 400) — unremarkable; the
  dense LU on the same matrix reaches 2–3e-16. **Conditioning does not predict the failure.**
* Raising the weight cap from 8 to 32 or 128 (in memory) does not help (1.14e-12 unchanged; half of the rows sit at
  the cap of 8). `both` gives 1.8e-12, `contact` 5.7e-12.
* **The weighted operator is not what fails here.** Splitting the equilibrated error into its two terms (§4.5):
  at εr = 100 the operator term (H − A)x is 2.7e-14 and the retained-system term b − Hx is 1.14e-12; at εr = 400
  4.0e-13 and 2.6e-11. With standard fitting the operator term is 7.6e-11 and hides the same 1.14e-12 solve term.
  The H-matrix solve stops on its own max-norm criterion (reported 2e-15) long before the equilibrated one is met;
  row scales span 3e-7 … 0.35. This is the case where a retained-system correction is necessary: refine against
  the retained operator to an equilibrated stopping rule. It needs no dense matrix and no new fitting.
* RHS mode again irrelevant: off 2.1e-12, auto 1.14e-12, zero-row 1.14e-12.

### 4.3 Field criterion (1e-10, peak-normalised, against same-mesh dense)

Weighted misses it on egg_coat 1.0 GHz (1.3e-10 / 1.4e-10), egg_coat 1.3 GHz (2.6e-10), egg_coat P3 0.5 GHz
(4.8e-10), c_base P2 (2.7e-10; standard and "tight" 5.9e-10 — "tight" does not apply to that layout and is
bit-identical to standard). Tight meets it on egg_coat (6.3e-11 at 1.0 GHz, 5.5e-11 at 1.3 GHz). Weighted + tight
on egg_coat: equilibrated 8.1e-15, field 2.1e-11 / 9.6e-12 — best of all, at the tight cost.

The dense reference's own rounding error was not re-measured in this review; on the egg family an earlier review
found it near 3e-12, so differences of 1e-10 are attributable to the compressed solve.

### 4.4 Cost

Same process layout, one run at a time, alternating order, egg_coat 5,801 unknowns, no dense audit: see §8 table
(filled from `raw/tm`). At 13,186 unknowns (single runs, two in parallel, indicative only): standard 108 s /
1.50 GiB peak / 527 MiB operator; weighted 120 s / 1.53 GiB / 542 MiB; tight 301 s / 2.34 GiB / 1,387 MiB,
rank 342 instead of 42. Coefficient requests: 39.1 M / 44.4 M / 103.1 M.

### 4.5 Which term carries the equilibrated error

See §8 (filled from `raw/q7`).

## 5. Memory forecasting

Actual / forecast, from the solver's own shadow record (`raw/q2`, `scripts/fc.py`), about 4.4k unknowns:

| case | operator | retained inverse | accounted build | inverse max rank |
|---|---|---|---|---|
| bridge60 (60 µm gap on the tree's first cut) | 0.94 | **1.60** | **2.53** | 460 |
| bridge600 | 0.94 | **1.52** | **2.36** | 438 |
| bodies600 | 0.88 | 1.10 | 1.72 | 292 |
| tilted60 (bridge60 rotated 0.6°) | 1.01 | 0.87 | 1.15 | 158 |
| bodies100mm (separated control) | 0.84 | 0.47 | 0.49 | 69 |
| 26 other runs | 0.84–1.06 | 0.37–0.76 | 0.24–1.02 | — |
| egg_coat, tight fitting, 5.8k / 13k | **1.18 / 1.66** | 0.49 / 0.37 | 0.70 | — |

* The 1.60× / 1.52× inverse ratios in the handoff are reproduced exactly on Linux.
* The inverse is identical for standard and weighted fitting (same bytes), so fitting choice does not move it.
* Cause: the forecast rank is 32 + slope·k·D per node (geometry-only, smooth-separation model). When a tree cut
  separates two faces that are 60 µm apart, the off-diagonal block of the inverse must carry roughly one rank per
  facing unknown (2 × 216 face unknowns → rank 460). A 0.6° rotation moves the median cut off the gap and the rank
  falls to 158. This is a property of where the cut falls, not of the physics.
* Cheap pre-assembly indicator (proposed, not tested): the forecast already builds the tree and the near lists;
  for each node count the unknowns of one child that have a near-list partner in the other child and use
  max(model rank, that count) as the forecast rank. Alternatively choose the split coordinate that minimises that
  count.
* The tight-fitting operator exceeds its forecast because the forecast does not know the tolerance was lowered
  to 1e-13.
* Working set and commit are Windows notions and were not measured. Peak RSS is in every raw file.

## 6. Physical accuracy

Covered here only as "compressed solve against same-mesh dense solve" for the 44-geometry survey, P1, P2 (c_base)
and P3 (egg_coat), three frequencies on egg_coat, lossy, magnetic, high-permittivity, near-contact (5 µm–100 mm),
nested and multi-interface bodies. Discretisation accuracy against analytic coated cylinders, eccentric cylinders,
reciprocity and energy checks were done for these formulations in my reviews of PRs #69–#76 and were **not**
repeated; bistatic patterns were not run in this review.

## 7. Recommended selection strategy

1. Zero-row QR: adopt unconditionally once the patch passes §3.4. No selection logic needed — it is never worse.
2. Fitting: do **not** select from the condition estimate (it does not separate passing from failing cases:
   2.8e5 fails, 1e5 passes, and the dense solve is fine in both).
3. Add to the H-matrix acceptance an equilibrated 1-norm error over all rows of the **retained** operator (cost: one
   operator product that reconstruction already forms, plus row/column scale vectors). It will not see (H − A)x,
   but it catches the under-converged solves of §4.2 (measured: it would read 1.14e-12 and 2.6e-11 there) and
   gives a stopping rule for refinement. With weighted fitting plus this check, every one of the 44 + 3 audited
   geometries would either pass or be flagged.
4. For the operator term, the weak-row indicator is available before far-field assembly: the row-peak spread the
   weighted fit already computes from the near blocks. Measured peak ratios: 5.6e4 (εr 100, fails), 1.1e5 (εr 400,
   fails). I did not log it for passing cases, so a threshold is **not established** — this is the next
   experiment, and it needs the equilibration row scale rather than the raw near-block peak to be meaningful.
5. Escalation order on a failed check: standard → weighted (≈ free) → tight tolerance (expensive), never loosening
   any limit. Whole-batch direct retry remains necessary whenever the operator is rebuilt.

## 8. Late results

**Timing (for §4.4).** egg_coat, 5,801 unknowns, 722 columns, reconstruction auto, no dense audit, one process at a
time, order std-wtd-tight-wtd-std-tight repeated three times (6 runs each, `raw/tm`):

| fitting | wall time s: median (min–max) | peak RSS | H-matrix assembly s | operator (both pol.) | coefficient requests |
|---|---|---|---|---|---|
| standard | 37.3 (36.8–39.8) | 665 MiB | 23.9 | 198 MiB | 11.44 M |
| weighted | 37.7 (37.2–38.0) | 671 MiB | 23.9 | 204 MiB | 11.46 M |
| tight | 57.1 (55.2–57.8) | 715 MiB | 41.8 | 261 MiB | 19.76 M |

Weighted: +1 % time (inside the spread), +3 % operator storage. Tight: +53 % time, +32 % storage, +73 % requests.

**Equilibrated error split (for §4.5, `raw/q7`).** Worst batch of the failing polarization:

| case | total | from b − Hx (retained system) | from (H − A)x (operator) | solver's own |
|---|---|---|---|---|
| egg_coat, standard | 1.18e-12 | 4.1e-16 | 1.18e-12 | 5.5e-14 |
| egg_coat, weighted | 8.2e-14 | 2.6e-16 | 8.2e-14 | 2.4e-14 |
| bodies100mm, standard | 1.65e-12 | 1.3e-16 | 1.65e-12 | 7.4e-14 |
| n5 εr 100, standard | 8.1e-11 | 8.1e-13 … 1.14e-12 | 8.1e-11 | 2.7e-14 |
| n5 εr 100, weighted | 1.14e-12 | **1.14e-12** | 2.7e-14 | 2.3e-15 |
| n5 εr 400, weighted | 2.6e-11 | **2.6e-11** | 4.0e-13 | 2.6e-15 |

Two distinct mechanisms, then: (i) operator error in weak rows — cured by weighted (or tight) fitting, invisible
to any check that uses only the retained operator; (ii) solve stopped too early in the equilibrated sense — not
cured by fitting, but fully visible from the retained operator. Forcing reconstruction on (`rhs=on`) changes
neither.

Weighted-fit row-peak spread, logged in these runs: egg_coat 42–242 (no row at the weight cap, passes);
n5 εr 100: 5.6e4 (half the rows at the cap); εr 400: 1.1e5. Since the weighted operator is accurate in all three,
this spread is not a failure predictor for weighted fitting; whether it predicts *standard*-fitting failures was
not tested.

## 9. Findings by severity

| # | Severity | Class | Finding |
|---|---|---|---|
| 1 | High | Pre-existing limitation | H-matrix solves (direct and reconstructed) are accepted while failing the stated 1e-12 all-row equilibrated requirement: 16 of 44 geometries with standard fitting, 7,104 columns. The solver's metric would pass even on all rows. |
| 2 | High | Pre-existing limitation, exposed under weighted | Nested dielectric εr ≥ 100 fails the all-row audit with weighted fitting (1.1e-12 … 2.6e-11) because the H-matrix solve is under-converged in the equilibrated sense; the weighted operator itself is accurate (≤ 4e-13). |
| 3 | Medium | Pre-existing defect (baseline QR) | Basis vectors carry O(1) weight in exactly-zero rows; causes loss of margin and full fallback when the excitation or the zero-excitation matrix rows are small. Removed by zero-row QR. |
| 4 | Medium | Pre-existing limitation | Inverse storage and build forecast under-predict by up to 1.6× / 2.5× when a tree cut falls on a near-contact gap. |
| 5 | Medium | Limitation (weighted) | Weighted misses the 1e-10 field criterion on 3 coated runs; tight is still needed there. |
| 6 | Low | Pre-existing limitation | Row scale frozen at the first batch drops later tiny entries in previously-zero rows (accepted, within limits, forward error up to 1e-9 in a constructed case). |
| 7 | Low | Pre-existing | Operator forecast ignores the tight tolerance (1.18×–1.66×). |
| — | — | Experimental-design limitation | Candidate patch, coatLarge and supplied scripts absent; prototype stands in. Different coated geometry. |
| — | — | Measurement uncertainty | Survey timings taken with 2–3 runs in parallel (indicative only); §8 timings are sequential, 6 repetitions. Dense reference rounding not re-measured. One seed per synthetic case. |

## 10. Not checked

The real patch; coatLarge; Windows (timings, working set, commit, the 37,544-column claim); bodiesLarge and slabs4;
30k unknowns; all-row audits above 10.7k unknowns (13k runs are solver-metric only); bistatic; analytic and
reciprocity checks (not repeated); interrupt and memory-refusal paths of reconstruction (read, not exercised);
interaction with `compact sampling` / `projection check` experiments; PR #77.

## 11. Reproduce

```
git worktree add --detach W 9031e3af37857db4cd78c330b57722d0f03885a4
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python scripts/syn.py W/tools/GHOST syn.json
python scripts/rq.py W/tools/GHOST GEO FREQ_GHZ meters OUT.json rhs=off|auto|on qr=base|support batch=256 \
       [degree=N dense=0 cap=N env=GHOST_HMATRIX_EXPERIMENT:weighted;GHOST_HMATRIX_COATING_ACCURACY:tight]
bash scripts/trun.sh scripts/lq1.txt 3 OUTDIR rq.py      # lists lq1 … lq7; edit REPO/SCRATCH paths first
python scripts/sm.py 'OUTDIR/*.json'; python scripts/fc.py 'OUTDIR/*.json'
```
Geometry files are in `geo/` (those not already published in earlier audit folders).

---

# ADDENDUM (follow-up with the actual patch and coatLarge)

Evidence fetched from `benchmarks/ghost-2d-windows-fit-9031e3af` at `9253e580a9db8fccbd4b1fd1bb369d9631de5c24`.
SHA-256: `support-9031e3af.patch` `cad0915f…ccf27e` (identical to the copy inside the ZIP); ZIP `1411d9dc…ee12d0`.
The patch was applied to a disposable checkout of `9031e3af`; its five tests pass here. The supplied scripts were
read as claims and not executed; all numbers below come from my own harness (`scripts/rq.py`, unchanged).
coatLarge = `type4_pec_backed_coating.geo` with both segment counts 480 → 5,832 unknowns (`geo/coatLarge.geo`).

## A1. Correction to §2 and §0

§2 remains true for my `egg_coat` body, but it does **not** carry over to coatLarge. On coatLarge the baseline
angular reconstruction itself causes audit failures, and the patch removes them. Verdict B is no longer
"not assessed".

## A2. coatLarge, 722 columns, batch 256 (`raw/a1`)

| fitting | RHS mode | all-row equilibrated | columns > 1e-12 | worst field | from b − Hx | from (H − A)x |
|---|---|---|---|---|---|---|
| standard | off | 4.25e-12 | 722 | 1.9e-11 | — | — |
| standard | baseline auto | 5.53e-12 | 722 | 1.9e-11 | — | — |
| standard | patch | 4.25e-12 | 722 | 1.9e-11 | — | — |
| tight | off | 2.70e-13 | 0 | 1.7e-12 | 8.0e-17 | 2.70e-13 |
| tight | baseline auto | **1.70e-12** | **28** | 8.6e-12 | **1.44e-12** | 2.66e-13 |
| tight | patch | 2.70e-13 | 0 | 1.7e-12 | 1.4e-16 | 2.70e-13 |
| weighted | off | 4.97e-13 | 0 | 4.0e-12 | — | — |
| weighted | baseline auto | **1.89e-12** | **47** | 9.5e-12 | **1.44e-12** | 4.8e-13 |
| weighted | patch | 4.97e-13 | 0 | 4.0e-12 | 1.4e-16 | 4.97e-13 |
| weighted + tight | patch | 2.1e-14 | 0 | 4.5e-13 | 1.4e-16 | 2.1e-14 |

These agree with every Linux figure in the supplied review that I could compare (722 / 28 / 0 / 47 / 0 misses;
1.70e-12, 2.70e-13, 1.89e-12, 4.97e-13; retained 1.44e-12 and operator 2.66e-13 at the tight-auto peak).

Further checks:

* Batch 105: tight baseline 9 misses (1.29e-12), tight patch 0 (2.70e-13); weighted baseline 14 (1.50e-12),
  weighted patch 0 (4.97e-13).
* 2 GHz: tight baseline 3 misses (1.25e-12) → patch 0 (1.66e-13, equal to direct); weighted baseline 4 (1.40e-12)
  → patch 0 (3.56e-13). 0.5 GHz weighted: baseline 342 misses (2.96e-12) → patch 0 (8.8e-13 — narrow margin).
* `rhs=on` instead of `auto`: same as auto in both trees.
* Patched tree with the flag unset: identical to the baseline in every printed digit (1.70e-12, 28).
* My prototype on the unpatched tree gives the same numbers as the patch (2.70e-13, 4.97e-13).
* Patch on `egg_coat`: unchanged, as predicted (standard 1.18e-12 / 46; weighted 8.2e-14).

## A3. Mechanism on coatLarge — it is the contamination of §3.2

* 1,960 rows have exactly zero excitation. In the failing (HH) system their equilibration row scale is 1.6e-6
  against 8.6e-3 for the excited rows.
* Baseline: after the first batch the retained basis is non-zero in 29 of those rows (second-batch remainder has
  3,901 non-zero rows instead of 3,872). The retained-system term of the equilibrated error is 6.2e-13 in the
  first batch and 1.44e-12 in the second; 89–94 % of the total numerator lies in the zero-excitation rows.
* Patch: the remainder has 3,872 non-zero rows in every call; the retained-system term is 1e-16, the same as a
  direct solve. What is left is the operator term, which depends only on the fit.
* The solver's own metric on the baseline is 1.34e-13 — it sees the contamination but weights it 10× too lightly to
  act; even on all rows with the dense residual it reads 1.34e-13.

So three separable error sources are now each demonstrated on a real fixture:

| source | example | cured by | visible from retained operator only? |
|---|---|---|---|
| reconstruction contamination of zero-excitation rows | coatLarge, tight/weighted + auto | the patch | yes (equilibrated norm) |
| operator approximation in weak rows | egg_coat, bodies100mm, coatLarge standard | weighted or tight fit | no |
| H-matrix solve stopped early (equilibrated sense) | nested dielectric εr ≥ 100 | none of the above | yes (equilibrated norm) |

## A4. Nested high-contrast with the actual patch

εr = 100, weighted + patch: 1.14e-12, 44 columns — unchanged (retained-system 1.14e-12, operator 2.9e-14).
εr = 400: 2.61e-11, 348 columns — unchanged (2.60e-11 / 4.0e-13). Direct solves fail too (§4.2: 2.1e-12 at
εr = 100), so this is the H-matrix solve's stopping rule, not reconstruction and not fitting. It remains open.

## A5. Changing support and other adversarial cases, with the patch code path

`scripts/syn2.py` runs my 42 synthetic cases through the patched `sweep.solve` (dense LU factor with
`support_qr = True`), `raw/syn2.json`. Results are numerically the same as my prototype:

* Support growing, shrinking and moving between batches; tiny entries 1e-6 … 1e-17 in previously-zero rows; zero,
  duplicate and nearly dependent columns; permutations; widths 32–300; rows excited only in columns the 64-column
  proposal skips; conditions to 1e13; repeated batches; capacity exhaustion: no case where the patch delivers a
  column outside the limits, none where it solves more columns than the baseline.
* Where the baseline rejects every batch (zero-excitation matrix rows × 1e-8, excitation × 1e-8) the patch accepts
  with errors at 5e-16.
* **Still open with the patch (pre-existing):** the row scale is fixed by the first batch. In the constructed case
  "tiny 1e-6 entries in previously-zero rows, those matrix rows × 1e-8" the patched path accepts at equilibrated
  9.7e-13 with forward error 5.5e-10 (direct solve: 1.8e-13). Inside the limits, but it is the one place where
  changing support still costs accuracy.

## A6. Review of the patch itself

Correct as written: exact test (`np.any` on the complex remainder, so denormals and NaN are kept); the mask is
recomputed for each remainder after both projections; the sampled proposal runs inside the support and its
full-batch verification is unaffected (omitted rows contribute zero); checkpoints before and after; both call
sites (first attempt and basis restart) use it; full support and "fewer active rows than columns" go to the
original routine; errors still fall into the existing `LinAlgError/ValueError` handler; default off and the
disabled path is bit-for-bit the baseline in my runs.

Points to settle before it becomes default:

1. **Scope.** The flag is read only by `HMatrixFactor`. Dense-LU, mirror and tile-compressed factors keep the
   contaminated QR. For dense factors the existing equilibrated acceptance catches the damage (cost only: full
   fallback); for the tile-compressed `CompressedFactor`, whose acceptance is not equilibrated either, the same
   failure as coatLarge is possible and was not tested.
2. **Memory.** `value[active]` is an extra (active rows × columns) complex copy, plus the zero-filled `q`, outside
   any forecast or refusal check; with one zero row it duplicates the whole batch. 5,832 × 256: 16 MiB; at 200k
   unknowns × 256 about 0.5–0.8 GiB transient. Not exercised under memory pressure here.
3. **`rows < columns` falls back to the contaminated path.** Harmless for plane-wave sweeps, but it is a silent
   exception to "structural zeros are preserved".
4. Tests cover the helper only; there is no test through `sweep.solve` with a retained basis and a second batch,
   which is where the defect lives. A dense-factor test with zero rows first and matrix rows × 1e-8 (baseline:
   all batches fall back; patch: accepted) is deterministic and platform-independent — unlike a miss count.
5. Evidence gains two keys (`support_qr_attempts`, `support_rows_skipped`); consumers of the evidence schema
   should be checked.

## A7. Updated verdicts

| | Verdict after follow-up |
|---|---|
| A | Valid — confirmed with the actual code. |
| B | **Correct and effective; ready for opt-in / internal default on H-matrix factors** once A6.2 (memory) is accounted and A6.4 (a through-`solve` regression test) is added. Extend to the other factor classes (A6.1). Not tested on Windows by me. |
| C | Unchanged: recommended. On coatLarge weighted needs the patch to pass with reconstruction (47 misses without). |
| D | Unchanged: safe, not sufficient alone (nested εr ≥ 100; three coated field misses on egg_coat). |
| E | Unchanged: tight still the only setting meeting 1e-10 field on egg_coat; on coatLarge weighted + patch passes at 41 % less time by the supplied timing (not re-timed by me). |
| F | Unchanged and sharpened: the acceptance misses all three sources in A3; two of them are detectable with an equilibrated check on the retained operator. |
| G, H | Unchanged. For H: patch + weighted is the right first-pass combination; add the retained-operator equilibrated check with whole-batch direct retry; nested high-contrast needs a solve-side fix. |

Not done in the follow-up: the other five supplied coating fixtures (coat, coatSkew, coatMag, coatHigh, coatIBC);
P2/P3 on coatLarge; timing of the patch; Windows; memory-refusal and interrupt paths under load; the supplied
Windows archive hashes (ZIP of 25.73 GiB not available).
