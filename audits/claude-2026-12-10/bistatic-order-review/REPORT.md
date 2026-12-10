# Independent review — fixed-order Dense bistatic solver (PR #42)

Product: main 2bba25b (product commit 195695e). Baseline: 47e4a8e. Review only.
Host: Linux x86-64, 4 cores, ~15 GiB, Python 3.13.18, NumPy 2.4.6, SciPy 1.17.1, PySide6 6.12.
Windows/macOS: not run by me (Codex's CI run 48435867705 passed on windows-2025 and ubuntu-24.04
and did check out 195695e as the candidate).
Plan: PLAN.md, committed (d22f469) before any run and before I opened PR #42's text or figures.

## Verdict: REVISE (narrow, not urgent). The numerics are accepted.

The fields are correct, the requested order survives every route I tried, and exports are
labelled correctly. One pre-declared criterion (B5) failed: a collapsed thin dielectric layer at
P2/P3 is refused with "Thin-layer asymptotic equations require the qualified linear basis."
That does not tell a user to select P1. PR #42 says these cases "return a diagnostic pointing to
P1". It is a one-line wording change. Nothing found affects a computed field.

## Q1 — off-backscatter fields: PASS
Grid: 7 incident x 17 receivers (out of order, unequal), signed complex amplitude, both pols.
E = max|F - F_ref| / max|F_ref| over the whole grid.

| Fixture | Reference (uncertainty) | P1 | P2 | P3 | Bar |
|---|---|---|---|---|---|
| F1 off-centre coated PEC cylinder, 3 and 5 GHz | exact series (polygon bound 8e-5) | 9.6e-6 | 9.7e-7 | 4.4e-7 | 2e-3 |
| F1b off-centre dielectric cylinder, 3 and 5 GHz | exact series (1e-4) | 9.3e-7 | 9.8e-8 | 7.3e-8 | 2e-3 |
| F2 asymmetric coated fin, 6/8/10 GHz, 20 ppw | baseline-tree P1 at 160 ppw (8.9e-5 vs 80 ppw) | 8.0e-4 | 2.1e-4 | 8.3e-5 | 3e-3 |
| F2 diagonal vs certified monostatic (Automatic) | certified result | — | 4.3e-4 | 7.0e-4 | 3e-3 |

(worst case over frequencies and polarizations)
- Reciprocity on the 21 shared-angle pairs: <= 1e-13 (cylinders), <= 2.3e-4 (fin P2), 9.8e-5 (fin P3).
- Released P1 equals baseline P1 exactly (difference 0.0) on the fin and on a PEC cylinder.
- Negative controls: sorted receivers give E >= 1.06, conjugation E >= 1.78, so the metric would
  have caught a receiver-order or sign-convention error.
- Extra, added after the plan: PEC cylinder scanned through its interior TE and TM resonances
  (+-1e-5 .. 1e-3 relative): P1/P2/P3 all <= 9e-7 of peak, condition <= 535. Sheet-only strip at
  P2/P3 converges to the refined P1 answer (P3 at 80 ppw: 6.7e-6).

## Q2 — requested order in real use: PASS except one message
Route: the real `SolverTab` driven headless (Qt offscreen): 2D -> Bistatic -> workflow -> order
-> density -> Run, auto-export, then every `export_inc_*.grim` reopened from disk with
`load_grim_npz`. Also the public `run_fresh` API.

| GUI run (fin, 6/8/10 GHz) | Degree in reopened export | Matrix sizes | Certified | Reopened fields vs API |
|---|---|---|---|---|
| P1, 20 ppw | 1 | 689 / 904 / 1119 | no | 6e-13 |
| P2, 20 ppw (3 parallel workers) | 2 | 1378 / 1808 / 2238 | no | 1.8e-12 |
| P3, 20 ppw (3 parallel workers) | 3 | 2067 / 2712 / 3357 | no | 7e-13 |
| P3, geometry N | 3 | same | no | 7e-13 |
| P2, 40 per primitive | 2 | 1008 | no | (1.0e-3 vs reference) |
| P3, 6 per primitive, floor off | 3 | 288 | no | (9.8e-3 vs reference; |k|L 7.07 warning shown and exported) |
| Check specified mesh, P2 pre-selected | 1 | 904 / 1338 | yes | order row hidden; ran P1 |

- Matrix sizes are exactly 2x and 3x the P1 sizes; in-process API runs (LU call instrumented)
  give the same numbers. Single-frequency == sweep (0.0); 3 workers == 1 worker (<= 2e-12).
- Each export holds one incident angle; receivers are stored sorted ascending with matching
  labels (not in the requested order — harmless, labels are right). History text reads
  "Uncertified P2 result (20 panels per wavelength, global sizing, density floor on). Mesh
  convergence was not checked."; metadata has polynomial_degree, mesh_convergence_certified=false.
- "Find converged mesh automatically" is disabled for bistatic.
- Refusals (API): certified+P2 -> "Checked bistatic solves require P1. Select Solve specified mesh
  to use P2 or P3."; Compressed / Automatic / local sizing / mixed precision + P2 or P3 ->
  "Bistatic P2 and P3 require a specified global mesh and double-precision Dense execution."
- 6 per primitive with the floor on is refused with the required N stated.

Unsupported scenes at 3 GHz (GUI):

| Scene | P1 | P2 / P3 |
|---|---|---|
| TYPE 1 sheet + TYPE 2 PEC | solves | "…require P1 for the conductor's resonance-protected formulation. Select P1." (good) |
| Thin dielectric layer alone | solves | "Thin-layer asymptotic equations require the qualified linear basis." (**does not name P1**) |
| Thin dielectric layer + PEC | refused: "…coupling to other boundary models is not implemented." | same refusal (not an order issue) |
| Sheet alone, PEC alone | solve | solve, verified correct above |

No silent downgrade and no mislabelled export in any case.

## Q3 — where higher order earns its cost
Fin at 20 GHz, one frequency, 7x17 grid, fresh process each, complete wall time and peak RSS.
Reference: P3 at 40 ppw with the gate relaxed; it agrees with P1 at 160 ppw to 8.8e-6.

| Case | Panels | Unknowns | Wall s | Peak RAM MB | Error |
|---|---|---|---|---|---|
| P1 / 10 ppw | 727 | 1119 | 1.8 | 235 | 8.5e-4 |
| P1 / 20 | 1424 | 2199 | 3.2 | 352 | 3.0e-4 |
| P2 / 10 | 727 | 2238 | 3.4 | 390 | 2.4e-4 |
| P2 / 20 | 1424 | 4398 | 8.6 | 1069 | 7.8e-5 |
| P1 / 40 | 2817 | 4357 | 9.0 | 1017 | 1.0e-4 |
| P3 / 10 | 727 | 3357 | 5.0 | 687 | 9.4e-5 |
| P3 / 20 | 1424 | 6597 | 17.1 | 2224 | 2.5e-5 |
| P2 / 30 | 2121 | 6560 | 17.4 | 2210 | 3.7e-5 |
| P1 / 80 | 5606 | 8678 | 35.1 | 3658 | 2.8e-5 |

- Same panels (20 ppw): P2 is 3.8x more accurate than P1 for 2.7x the time and 3x the RAM.
- Matched accuracy: P2/10 ties P1/20 (3.4 s vs 3.2 s); P2/20 ties P1/40 (8.6 s vs 9.0 s).
  P3 wins about 2x only at tight accuracy: P3/10 vs P1/40 (5.0 vs 9.0 s), P3/20 vs P1/80
  (17.1 vs 35.1 s, 0.6x RAM).
- **Strongest counterexample:** on this cornered, coated body the error depends on the number of
  unknowns, not the order, down to about 1e-4. P2 buys nothing over a denser P1 there.
- Corner grading off costs every order 3-4x in accuracy; P3/20 ungraded (15.8 s, 1.0e-4) loses to
  graded P1/40 (9.0 s, 1.0e-4).
- Smooth, finely drawn body (F1, 360 chords, 10 GHz): P1 at one panel per chord is already 1.1e-5
  in 1.8 s; P2 on the same panels is 2.2e-7 in 3.1 s; P1 with two panels per chord is 1.3e-6 in
  3.0 s. Higher order is real but unneeded accuracy.
- Coarse runs: P2/3 ppw 1.5e-3 in 1.7 s, P1/5 ppw 2.4e-3 in 1.3 s — consistent with Codex's
  airfoil conclusion that coarsening is the main speed gain.
- **Refinement ceiling:** at 20 GHz the survey's condition gate (1e6) refused P2/40, P3/28, P3/32,
  P3/40 and P1/160 ("Quality gate failed: condition_est_max=… exceeds limit 1e+06"). The refused
  fields were in fact accurate (<= 9e-6). Higher order reaches the ceiling at half or a third of
  the panel density. A user stepping density up to check convergence will hit a refusal, not a
  result. I did not run this at the baseline; the P1 case suggests it predates PR #42.

## Cross-check of PR #42's statements (read after my results)
- Fields vs series, P1 unchanged, monostatic diagonal, matrix dimensions, parallel == sequential:
  consistent with mine. Their 0.119% series error at 96 facets is facet-limited; with 360
  equal-area chords I see 1e-5 or better.
- "Coarsening is the primary speed gain; P2 improves agreement on the same panels": agreed, and
  my fin adds that at matched accuracy P2 does not beat P1.
- "Collapsed layers return a diagnostic pointing to P1": not as worded today (see verdict).
- CI run 48435867705: success on both OSes; workflow checks out candidate 195695e.

## Deviations from the plan
- The "roles swapped" negative control is vacuous: reciprocity makes a swap undetectable for any
  passive scatterer. Receiver-order and conjugation controls stand.
- GUI sweeps ran in worker processes, so the matrix size there comes from metadata; the direct LU
  instrumentation covers the in-process API runs, which match.
- Q3 reference changed from the planned gated runs to gate-relaxed runs because the gate refused
  the fine meshes.
- PEC resonance scan and sheet-only convergence were added after the plan.

## Not checked
Worker-failure retry in the parent; Recover Completed Run; saved-profile restore of bistatic
controls; magnetic materials, IBC conductors, two-dielectric scenes at P2/P3; Windows/macOS by me;
large problems near the RAM grant; timings are single runs.

## Reproduce
    python fixtures.py geo
    python run.py <tree> geo/f1_coated.geo 3,5 survey results/f1_p2 basis_order=2 panels_per_primitive=1
    python q1_analytic.py ; ./q1_fin.sh ; python q1_fin.py
    ./q2_gui.sh ; python q2_check.py <tree> results/gui/p2_ppw20 results/fin_p2_020.npz 6,8,10
    ./q3.sh ; python q3_table.py
Aggregates: results/q1_analytic.json, q1_fin.json, pec_resonance.json, sheet_only.json,
q3_cost.json, results/gui/*_check.json, results/gui/q2_gui.log, results/cost/q3.log.
