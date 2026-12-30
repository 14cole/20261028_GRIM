# Does the selected stack meet the request?

Engineering review of GRIM `86a884201a89e25cbbef3b55376a9099884b41f6`. This is an open follow-up to [stage 1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203553212) and [stage 2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8204069159). All changes are confined to the review branch. FREDDY still has the behavior described below.

**Use the same physical stack at every requested point.** Score every grid combination, enforce hard requirements, then rank on the requested objective at full precision. Treat Keep as a display count. An empty feasible set, an unresolved ordering and a unique passing winner need distinct results. Follow the chosen parameters all the way to Apply and export.

## A decision that changes with the request

One resistive sheet over an air spacer on metal, 9 sheet values × 11 thicknesses. Each design sees 7.46, 9.18, 9.73, 10.81 and 12.39 GHz at 0°, 26° and 52° for both TE and TM. Equal weights in dB, nominal dimensions. Limits apply at the 30 specified points. More negative reflection is better.

| Request | Sheet Ω/sq | Spacer in | Mean dB | Worst dB | Conclusion |
|---|---:|---:|---:|---:|---|
| Minimize mean, target −10 dB on mean | 390 | 0.327 | −15.984 | −4.975 | Meets the average only |
| Minimize peak, target −10 dB throughout | 296 | 0.356 | −13.239 | −7.108 | Best available still fails |
| Minimize mean, require peak ≤ −6 dB and mean ≤ −10 dB | 343 | 0.356 | −15.045 | −6.352 | Best of five eligible designs |
| Minimize mean, require peak ≤ −10 dB | — | — | — | — | No eligible design |

A separate ±7.5% thickness study on the same grid found a best TE peak of −7.088 dB at 390 Ω/sq and 0.327 in. TM gave −6.116 dB at 249 Ω/sq and 0.327 in. A single design for both gave −5.972 dB at 249 Ω/sq and 0.327 in. Both single-polarization studies passed −6 dB, yet no combined design did.

[Per-study choices and costs of incorrect picks](../cases/optcomparison.csv) cover the first 11 requests with Keep 1 and 3. The separate [402-point mirror study](optinv.md) brings the total to 12 distinct requests. The cap fixture is counted once. [Constrained requests](../cases/optlimits.json) reuse the nominal grid for six extra combinations of limits. These last six are independent prototype tests. They do not assume an extra FREDDY control exists.

## Findings

**F40. Inverse Design can discard every passing design before the final ranking.** In `ibc/design_search.py:309–337,396–399` all grid combinations receive an initial score. At most max(200, Keep) compete on searched peaks. There is a warning in Run details. With a −4.5 dB target, Keep 1 returned a 211 Ω/sq, 3.237770053 in design at 0 dB. All 200 searched designs failed. Of 402 combinations, 180 passed. The best was 213 Ω/sq, 0.190457062 in at −5.566121 dB. Keep 202 recovered it in the window. A second 402-combination study with ±5% thickness lost 18.72 dB. See [exact inputs, controls and reruns](optinv.md). High confidence in both examples.

There is a second way to lose. On the earlier five- and seven-pair challenges, the selected designs were scored near −19.46 dB yet reach 0 dB inside the tolerances. A different last-layer thickness keeps the peak below −19.45 dB. Increasing Keep by itself cannot make the underlying peak search reliable.

**F41. Material Mix can discard a passing recipe already evaluated.** In `ibc/design_search.py:678–704,710–712,766–791` fixed samples determine who reaches the peak search. This complies with the restriction to listed recipes. With three proposals, Keep 1 returned 50/50 at −8.44 dB and Keep 2 recovered 100% B at −13.92 dB against −11 dB. All five deliberately difficult three-proposal studies lost the passing winner with Keep 1. High confidence from the window, exports and independently bounded peaks.

**F42. A listed recipe can win with a false pass.** On the 400-proposal study, Keep 25 chose 14.4% A at −14.094 dB against −13 dB. FREDDY evaluated at a single allowed thickness factor of 0.6635009765625 gives −12.397 dB. Among those same proposals the independent guard found 10% A best at −13.409 dB. High confidence. [Recipe settings, code locations, limitations and reruns](../cases/optmix.md).

**F43. Verify can preselect a different objective.** At `ibc/robust_ui.py:233–234` the window favored the largest worst margin even when the request was lowest failure fraction. It selected 76.04167% modeled yield over 78.38542%. Neither met the peak requirement. The verified estimates agreed with the independent calculations. The error was the choice of row.

**F44. Apply can install a different thickness than the user verified.** After Keep 3 → Keep 1 and a new search, Verify retained the old three rows. Selecting old #2 and applying installed 0.36 in in place of 0.38 in, both 300 Ω/sq. See `ibc/inverse_results.py:19–24,153–159` and `ibc/robust_ui.py:249–261`. Both window problems repeated in fresh processes. The [isolated dialog prototype](optverify.py) selected the highest yield and cleared stale results in two clean replays each. It checks the objective, ordered candidate parameters and actual chosen design before transfer. [Exact clicks, trials and independent integration](optyield.md).

## Checks and limits

- [Independent selector](optselect.py) and [checks](optcheck.py) enclosed all 1,524 independent scores across the 12 requests. Eleven had proven top threes. In the remaining 402-point mirror study the best estimates at 366.7 and 366.8 Ω/sq differ by about 0.00000006 dB. Both remain possible winners within the impedance constant interval. All 594 evaluations in the six additional constrained requests matched the independent mean and peak values, eligibility, order and pass decisions. Tests cover ties, overlapping bounds, exhausted budgets, off-step upper limits and invalid inputs.
- For the unmodified Inverse Design, all 552 retained positions in 72 ordinary controls matched. The largest retained score difference was 0.00002472 dB. Material Mix passed all 60 nominal rank controls and three property controls. All four independent-tolerance robust grids matched all 60 scores. Reversing the ranking in isolated copies was detected in Inverse, Mix, yield and Thickness. The application comparison threshold was 0.1 dB. The tests also checked design identity.
- Thickness gave the correct extrema, stack identities and passing counts across 11 panels on three joint grids of 120, 120 and 80 designs. All 306 exported point rows agreed within 0.000000161 dB. On one 120-design grid the pointwise envelope suggests −11.764 dB. It uses different stacks. The best single stack had thicknesses 0.117, 0.026 and 0.084 in, a fixed 466 Ω/sq interlayer and a peak of −3.945 dB. None passed −5 dB. [Independent inputs and expected outputs](../cases/optdepth.json).
- All 2,070 yield scores across 138 full rankings matched the same trials. At 64 trials only 43 of 64 seed/grid pairs placed the integrated winner first, with 28 unique wins. Repeating with 1,024 trials gave 64 of 64 in the independent projection, five of which were run end to end at that size. These designed challenges give no general failure rate or universal sample count. Use independent repeats across the full grid and keep plausible competitors when the order changes.

## Using the standalone selector

Start with [the input examples](../cases/optrequests.json) or [an example with a mandatory peak limit](../cases/optlimits.json). Use a JSON array of uniquely named requests. Run from the directory containing ref, cases and proto. The selector needs Python 3.11 with numpy, scipy and mpmath. The application is unnecessary for the independent selection.

```sh
mkdir -p out
refenv/bin/python proto/optselect.py cases/optrequests.json --out out/optfinal.json
refenv/bin/python proto/optselect.py cases/optinv_requests.json --out out/optinv_final.json
refenv/bin/python proto/optselect.py cases/optlimits.json --out out/optlimits.json
```

Use a fresh output path. Each request needs the following fields.

| Field | Meaning |
|---|---|
| name, keep | Unique name and positive number of desired rows |
| objective, target_db | Minimize `peak` or nominal `mean_db`. Target applies to that objective |
| peak_limit_db | Optional hard ceiling at every point for a mean objective |
| ohm_sq, layers | Front sheet followed by layers in order toward PEC. Each layer has inches, eps, mu and loss_tangent |
| GHz, degrees, polarizations | Explicit lists. All products are tested. Use `te`, `tm` or both, angle from normal |
| shared_percent | Three symmetric percentages in order of thickness, permittivity, permeability |

Specify sheet resistance and each thickness as a number or [minimum, maximum, step]. The selector enumerates every combination of minimum plus whole steps through the maximum, up to 250,000 combinations. Each output parameter vector begins with Ω/sq and then gives thicknesses in inches. Indices refer to the original zero-based Cartesian product, last axis fastest. The sorted list still includes excluded designs for audit. Use **qualified_choice_index** for an actionable unique choice. A null value means there is no proven unique passing choice. Check feasibility and possible_winners to distinguish failure from ambiguity. A mathematical winner may miss the objective target. Without an explicit peak limit, peak_decision is a separate diagnostic for mean objectives. A null lower score means no finite lower bound was established. The shortlist retains overlapping competitors even when this exceeds Keep.

For a lossless stack with propagating layers, fixed angle and common thickness scaling, the shorted lines have positive real characteristic impedances. Between input shorts the lossless susceptance is monotone by Foster's theorem. Adding the sheet fixes the conductance, and reflection power increases with squared susceptance. The maximum is therefore at an endpoint or a short. The selector propagates field intervals, proves a short from a sign change, or excludes zeros by subdividing. Exhaustion leaves the result unresolved. For a separate normal-incidence shared-scale peak class it uses [P2](p2_joint.py) with equal electric and magnetic loss tangents in each layer. The optional `--cap` controls the interval work for P2. It never removes combinations. These numerical enclosures assume the stated model and arithmetic. They cannot establish continuous frequency or angle coverage, performance on a finished body, or optimality over designs outside the grid. Internal sheets, arbitrary dispersive materials and independent random tolerances are outside this selector. The [recipe guard](optmix_guard.py) and [yield stability check](optyield_pool.py) address separate restricted studies.

## Reproduce against the application

Use the two review environments, an unmodified archive of the specified commit extracted to src and an isolated output directory as in [setup](reproduce.md). Linux, offscreen Qt, Python 3.11.18, NumPy 2.4.6, SciPy 1.17.1 and reference mpmath 1.4.1. Run the three independent commands above, then the following.

```sh
unset PYTHONPATH FREDDY_ROOT_PATH
mkdir -p home out
export QT_QPA_PLATFORM=offscreen PYTHONDONTWRITEBYTECODE=1 XDG_CONFIG_HOME="$PWD/home" XDG_CACHE_HOME="$PWD/home" MPLCONFIGDIR="$PWD/home/mpl"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
venv/bin/python proto/optcompare.py
refenv/bin/python proto/optcheck.py
venv/bin/python proto/optdepth.py
venv/bin/python proto/optverify.py ui
venv/bin/python proto/optverify.py keep
```

For a standalone recheck of the archived observations, copy [optobserved.json](../cases/optobserved.json) to out/optcompare.json in place of running optcompare.py. Run optcheck.py in a scratch copy because it regenerates the CSV. Saved independent outputs are [main](../cases/optcertified.json), [large grids](../cases/optinv_certified.json) and [constraints](../cases/optlimits_results.json). Expectation commits for Thickness, the main ranking study and the separate constrained tests were 7a458304, ab8246a8 and e6e8051e. Additional expectation commits and original window replays are in the three linked study notes.

## Recommended order

1. Preserve the objective and exact candidate identity through Verify, Apply and export. Invalidate old results if the retained designs change.
2. Score the complete grid. Keep challengers until a valid bound excludes them, particularly across narrow interior peaks. If the search budget runs out, return unresolved where necessary.
3. Separate hard requirements from preferences and report when no design qualifies. For yield, measure ranking stability across independent trials before committing to one candidate.

Written by Codex.
