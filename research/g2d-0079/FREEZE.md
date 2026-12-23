# G2D-0079 · Opus · Frozen plan for the withheld FMM test

Frozen before any case below was run through the FMM, and before I read the study's README, handoff text, recorded results or anything from G2D-0081.
**Read so far:** the source of `studies/fmm_backend`, its example scripts (whose comments mention a 2e-10 error of unscaled LU on a coated body), the board and `FMM.md`.

**Authorship.** The study was written by another Claude session. This session wrote none of it, but the two are related, so agreement between
them should not be counted as fully independent. The series, cases and error split here are new work. Nothing from the study is used as a reference.

Pins: main `9031e3af`, study `ba915130`, fixtures `8f647837`. No product file is changed and nothing is installed.

## What the source suggests could fail

| | Hypothesis | Cases |
|---|---|---|
| H1 | Fields inherit operator error times the sensitivity of the problem. A sharp resonance turns 1e-13 into a visible field error while every residual passes | `res_*`, `cavity*` |
| H2 | At low frequency GHOST accepts raw condition numbers up to 1e12 by design. The FMM's fixed 1e-12 tolerance may then be too loose. Separately, unscaled Hankel values in `_shift` overflow for small arguments | `low_*` |
| H3 | FFT translations spread rounding over evanescent orders. `translate` guards against it, `merge` does not | `trio_10ghz`, `operator_*` |
| H4 | Bessel values overflow in strongly absorbing media, and a zero incoming expansion then becomes NaN | `loss*` |
| H5 | All GHOST solvers share a discretization, so agreement with dense LU can hide a common bias | every case with a series |
| H6 | Close dissimilar bodies, thin eccentric coatings and corners stress the near and far split | `gap*`, `coat*`, `nest*`, `shard` |

## References

- **Series.** `scripts/series.py`: exact fields for arbitrarily nested, eccentric, magnetic, lossy, conducting or impedance cylinders. Checked without GHOST:
  reciprocity, lossless energy, translation and rotation to 1e-14, order convergence, and the textbook conducting cylinder (`series_check.py`).
- **Dense.** Production Dense with direct right-hand sides on the identical mesh, and separately an equilibrated, twice-refined LU of every exact coefficient (`dissect.py`).
- **Tuning.** Resonances were located on the exact mesh with the dense solver only (`tune.py`, `tune_condition.py`).

## Runs

1. Every solvable case in `cases/`: Dense, FMM (`compact`, unchanged defaults) and forced Compressed, one fresh process each, one thread, 361 angles, VV and HH, strict gate. If the gate refuses, repeat with it off, for diagnosis only.
2. Error split on every series, low-frequency, resonance and corner case up to 5,000 unknowns, at leaf 150 (default) and 40, all rows, all columns: operator alone, then operator and solve.
3. Tolerance sweep 1e-6, 1e-8, 1e-10, 1e-12, 1e-14 on `trio_60`, `res_b`, `low_trio_0.01` and `low_solo_0.001`.
4. Exact-row checks at 20 and 40 GHz, where no dense solve is possible. These are sampled, not full-row, evidence.
5. Nulls: `trio_60` at 81 angles within 0.02 degrees of the three deepest series nulls in each channel. They lie 25 to 35 dB below the peak, so they test moderate rather than extreme cancellation.
6. Shared fixtures `notch`, `widemagnet_7_6`, `wideprism_12_12`, `gap`, `skew400`, `pebbles`, `p3_insert`, a free sheet (expected unsupported), and `test_duet_10`, and `test_duet_20` only if memory admits a dense reference.
7. Repeatability: `trio_60` twice and with 4 threads.

`cavity` sits on a trapped mode, where the condition limit is expected to refuse every arm. `cavity_near` is detuned by 6.3 kHz so the condition number stays just inside the limit.

A case counts as evidence for the far operator only if far interactions cover at least 10% of its entries at the setting used. Coarse meshes below that serve the convergence check only.

## Decision rule

- **Critical:** an accepted FMM request whose error exceeds 1e-6 of a channel's peak against dense on the same mesh, where the two dense references agree ten times better than that. Also any accepted non-finite or wrong-shape output.
- **Logged:** every error above 1e-10, with the same figure for forced Compressed and for the two dense references against each other.
- **Residuals:** every full-row physical or equilibrated backward error above 1e-12.
- **Refusal:** a refused FMM request is not an accuracy failure. It is a coverage gap if Dense accepts the same request.
- **Common bias:** reported against GHOST's discretization, not the FMM, if both differ from the series by the same amount. Convergence must continue under refinement. If it does not, the reference is unresolved.
- **Recommendation:** drop if a critical error has no predictable cause. Restrict if failures belong to a class that can be recognized before solving. Advance to further study otherwise. No release action in any case.

Timings are recorded with other work running and are not performance evidence.

## Seen before freezing

Dense solves used for the harness, mesh convergence and tuning. One FMM run and one error split of `trio` at 821 unknowns: error 1.4e-13, but the operator had no far interactions at all, which is why the
coverage rule exists. Far coverage was then measured from geometry alone, and meshes that never used the far operator were refined.
