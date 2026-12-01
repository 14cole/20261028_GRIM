# A magnetic-dielectric tooth behind an intervening PEC screen

On a new geometry, the placement rule inserts breakpoints on the opposite side of a solid conductor. Removing these hidden projections reduced the fixed-P3 GHOST mesh from 329 to 296 actual panels and the probe-free collocation mesh from 321 to 280. The resulting field changes at 6 GHz remained below 5.4e−8 of peak amplitude in both methods, substantially below the discrepancy between independent reference solvers. This is a concrete cost in mesh size. The geometry test alone cannot establish field accuracy.

On the same fixture, shipping Automatic with the six 1e−3 research limits passed a 9.74e−4 TE pair change while the published TE field was 1.18e−3 wrong. Two independent reference formulations establish the overshoot. This case belongs in tests of any prospective absolute field target.

## Physical control

All coordinates are in metres. The three disjoint clockwise polygons are an asymmetric PEC rim, a slanted PEC screen 21 mm long, and a lossy magnetic-dielectric tooth. The screen occupies only part of the rim’s width. The perpendicular from the point (2.4, 2.85) mm to the rim at (2.4, 0) mm crosses two screen edges, at y = 1.85857 and 0.75400 mm. Those intersections lie in the interiors of the crossed edges and in the interior of the projection segment. The screen is physically opaque to the direct ray. Waves can still diffract around its ends. Nothing in this test deletes or attenuates any physical matrix interaction.

At Claude's (order 6, depth 6) setting, the original rule generates 16 vertex projections including six that cross a PEC edge. Removing just the blocked tooth-to-rim projection and its graded satellites changes the planned count from 321 to 314. Removing all six changes it to 280 after facing bisection. With the screen removed, all three projections are visible. Exact and visibility-filtered placements then both produce 140 panels. The `single` control still removes the tooth-to-rim projection on the open geometry, where that projection genuinely is visible. Sampling tolerances, grading, wavelength spacing, endpoint merging and facing-panel bisections are otherwise identical. The exact instrumented placement arrays were checked for equality with the unmodified `multi.place` at each setting.

**Geometric scope.** `visible` tests transverse crossings against a third segment. Every intervening edge in this blocked example belongs to PEC. A crossing through a transmissive dielectric or a junction needs a separate study. Collinear tangencies and touches at a third vertex are outside this prototype's intersection test. This is a placement diagnostic, not an electromagnetic visibility law.

## Solvers and comparison

The metric is the maximum absolute difference across 180 stored complex monostatic fields over 0–358°, divided by the comparison field's peak, separately in TE and TM. No amplitude, phase or angle fitting. Native fixed P3 uses main at `394f782` through Claude's own `methods.ghost`. The collocation runs use the original probe-free `multi.Problem` formulation and `layers` evaluator, with a placement override only in the labeled trials. `none` switches off all automatic projections and facing bisections, retaining vertex grading. Shipping Standard operates on the original primitives.

A third method solves the material Helmholtz problem on conforming quartic volume triangles, matching the electromagnetic exterior with cylindrical outgoing modes. It uses independent volume equations, source assembly, mesh generation, interface handling and far-field projection. The two finest FEM runs used 28 and 36 points per local wavelength and 13 grading layers. The two finer levels used an adjusted exterior radius and modal padding relative to the two coarser levels. Finest volume results use the exact original fixture in metres. Refinement spread is empirical. Neither the reference comparison nor the solver’s own pair establishes a universal error bound.

## Field and resource evidence

| Blocked fixture | Planned → actual panels | Unknowns per polarization | TE discrepancy | TM discrepancy |
|---|---:|---:|---:|---:|
| P3 with all rule breakpoints, 3 PPW, 5 layers | 284 → 329 | 1,158 | 6.84e−6 | 2.83e−6 |
| P3, remove the tooth’s hidden projection only | 279 → 324 | 1,143 | 6.84e−6 | 2.83e−6 |
| P3, retain visible projections | 251 → 296 | 1,059 | 6.87e−6 | 2.83e−6 |
| P3, omit both projections and face bisection | 145 → 188 | 735 | 3.35e−3 | 2.87e−5 |
| Probe-free (6,6), complete rule | 321 | 2,226 | 7.54e−5 | 6.75e−6 |
| Probe-free (6,6), retain visible projections | 280 | 1,980 | 7.54e−5 | 6.75e−6 |
| Probe-free (6,6), omit projections and face bisection | 162 | 1,272 | 2.96e−4 | 6.50e−6 |
| Probe-free (8,10), complete rule | 425 | 4,056 | 2.53e−6 | 4.22e−7 |

On the blocked body, TE/TM discrepancies between the 8-PPW/11-layer native P3 solution and the finest volume FEM were 9.73e−7 / 3.27e−7. The last FEM refinement changed these fields by 1.90e−7 / 1.77e−7. For the open control the code-to-code discrepancies were 1.90e−7 / 2.15e−7, and the volume refinement changes were 1.96e−7 / 1.55e−7. Independent reference spread is far smaller than the false publication described below. Minor changes in the last digits of the most accurate studies are reference-limited.

Removing only the hidden foot changed GHOST's stored fields by 9.01e−13 TE / 1.26e−14 TM. Removing all six hidden projections changed the collocation fields by 7.53e−9 / 2.37e−10 and the native fields by 5.39e−8 / 7.25e−9. In the open control the exact and visibility-filtered fields were bit-identical for both solvers. The original visible projections do useful work in the blocked fixture. Removing *all* placement corrections increased the native TE discrepancy from 6.84e−6 to 3.35e−3. Computationally unnecessary hidden points and important visible points occur on the same file.

## Paired cost on the blocked fixture

Four fresh workers per method comparison ran on the same pinned CPU in original, visibility-filtered, visibility-filtered, original order after the primary compute batch. The worker clock covers numerical imports, fixture loading, the geometry trace, generation, solving and writing both angular fields. It excludes interpreter launch and the final JSON write. CPU tracks wall closely in these runs. MiB uses the fresh process high-water RSS. The earlier overlapping exploratory rows are retained separately.

| Solver | Original wall times, s | Filtered wall times, s | Original → filtered peak RSS, median MiB |
|---|---|---|---:|
| GHOST fixed P3 | 29.14, 28.53 | 11.08, 10.50 | 907 → 475 |
| Probe-free (6,6) | 10.89, 11.66 | 11.17, 11.23 | 496 → 423 |

On this particular geometry the visibility filter reduced measured fixed-P3 wall time by 62.6% and preserved the angular fields within 5.4e−8 TE and 7.3e−9 TM. The two collocation wall-time ranges overlap. These are comparisons to the original placement at the same settings. Ordinary Automatic uses a different mesh and acceptance path. Its timing cannot be substituted into these ratios. [Per-job cost samples](cost.json)

## A new false publication against a 0.1% field interpretation

Claude’s strict 1e−3 research policy, applied to shipping Automatic, accepted the original blocked file at 20 PPW. The P1 pair used 182 and 250 panels with TE change **9.74032644e−4**. The published TE error at 80° is **1.18250315e−3** relative to volume FEM and **1.18326438e−3** relative to native P3. TM is within target. The native quality gate passes. A second direct call to the public shipping API, using one thread and storing both pair inputs, reproduces Claude's route fields bit-for-bit. The open control publishes correctly at 20 PPW, with TE error 8.86e−4. The additional density scan was designed after the 20-PPW counterexample.

| Blocked input PPW | Measured TE pair change | Outcome at six 1e−3 research limits | Published TE error vs FEM |
|---:|---:|---|---:|
| 18 | 2.269e−3 | refused | — |
| 20 | 9.740e−4 | accepted | **1.183e−3** |
| 22 | 1.329e−3 | refused | — |
| 24 | 9.798e−4 | accepted | 7.043e−4 |

The 24-PPW accurate result has a *larger* pair change than the 20-PPW overshoot. This case is a stronger negative control for any claim of a strict absolute field target. The six research limits describe the change of a computed mesh pair. The outcome is compatible with that shipping contract. No conclusion about field-error bounds should be drawn from the passing quality gate. Standard is a separate, looser policy.

## Resonance guard

At 6 GHz Claude's unmodified minimum-singular-value guard reports 0.00231852 with the intervening conductor and 0.04409855 when it is removed. With screening enabled the solver refuses the blocked candidate *before solving*. The unguarded (6,6) and (8,10) fields were diagnostic comparisons: their TE change was 7.29e−5, passing at 1e−3, with a fine TE error of 2.53e−6. The change would exceed half the tighter 1e−4 target. This study does not claim that the guard-equipped algorithm published these two fields.

Each disjoint bounded body lies inside an axis-aligned rectangle of width and height (37,5.5), (21,1.3), or (16.1,9.85) mm. By Dirichlet domain monotonicity their first air-wavenumber interior eigenfrequencies are at least (c/2)√(1/W²+1/H²), or 27.55, 115.53 and 17.84 GHz respectively. The blocked body's guard refusal at 6 GHz is well below an exact single-contour interior Dirichlet eigenfrequency. A small singular value can reflect poor conditioning, thin shapes or interacting surfaces. The result establishes a conservative refusal here. Lowering the threshold on arbitrary geometry still lacks support.

## Reproduction

Set `CLAUDE_REVIEW` to Claude’s survey-rebuttal at `8a05f68` with its neighboring precision-review and discretization-study directories in the original layout, and `GRIM_ROOT` to shipping main `394f782`. The original research dependencies and compile/runtime sources are identified in the top-level reproduction guide. Use a release-Python environment for the boundary and native codes and a separate Python environment with `requirements-research.txt` for the volume solver. Specify `PYTHON`, `FEM_PYTHON` and an allowed `BENCH_CPU`. From a clean extract:

```sh
python fixtures.py
sh run.sh
sh reproduce_extra.sh
sh cost.sh
python score.py
python verify.py
```

The first pass writes per-case JSONs with all source vertices, projected feet, intersected edges, current mesh counts, actual GHOST counts, numerical gate results, phase-preserving fields, elapsed time and peak process RSS. Resumable run.sh skips present results; use a new working copy for fresh timing. All runs were pinned to one Linux CPU. The primary native and collocation jobs used one numerical thread. Claude’s original strict-route wrapper was allowed its default two threads on that one CPU. The independent direct strict check used one thread. Other jobs shared the four-CPU-equivalent host, including overlap on CPU 2. Windows and physical 32 GB hardware were untested.
