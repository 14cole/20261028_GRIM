# Default TE extinction points on higher modes and concave PEC bodies

The default CHIEF placement has two distinct failures. A convex square can place every observation on a real interior mode's nodal lines. On a non-star-shaped PEC polygon, points can land outside the conductor. Both problems occur with Claude's actual scale factors and edge fractions.

## Exact higher-mode square

The square spans 0 to 0.6 m in both directions. On a horizontal or vertical edge the coordinate normal to that edge, in side-length units, is fixed at 0.15, 0.325, 0.675 or 0.85 for every default observation. Multiplying any of those numbers by 40 gives an integer. The interior Dirichlet eigenfunction sin(40πx/L) sin(40πy/L) therefore vanishes on all 32 observations, regardless of their edge fractions. This is a 28.28-wavelength body at the exact (40,40) frequency of 14.132352 GHz. The other degenerate modes on a square do not repair the missing observation along this mode. The largest sampled magnitude of the analytically unit-peak mode was 1.56e−14.

All error numbers below are relative complex-field differences, max over the 180 monostatic directions divided by the peak of the same-polarization reference. Independent references used GHOST dense third-order Galerkin, separate grading and quadrature, 552 and 904 panels / 1,656 and 2,712 degrees of freedom. Their spread was 2.36e−6 TE and 9.55e−8 TM. A control mesh attempted at 3 panels per wavelength was refused by shipping's gross 4-panel floor and is retained as a refusal, excluded from field comparisons.

| Exact case | TE error | TM error | Maximum fitted extinction | Augmented matrix diagnostic |
|---|---:|---:|---:|---|
| Default order 6, depth 3, 1,512 unknowns | 5.065% | 5.29e−6 | 5.56e−8 | Condition 7.95e8, full numerical rank |
| Same system and 13 additional nonnodal points | 6.10e−6 | 5.29e−6 | 7.51e−8 | Condition 33.4 |
| Default order 8, depth 6, 2,208 unknowns | 7.297% | 1.60e−7 | 8.19e−12 | Condition 8.40e12, numerical rank 2,207 |
| Same system and 13 additional nonnodal points | 2.10e−7 | 1.60e−7 | 1.04e−11 | Condition 44.4, full numerical rank |
| Default order 9, depth 7, 2,556 unknowns | 6.805% | 4.74e−8 | 7.94e−14 | Condition 2.81e14, numerical rank 2,555 |

The default (8,6)→(9,7) pair changes by 0.49843% TE and 0.00001130% TM despite 6.805% TE error in the finer solution. The finer maximum fitted residual is 7.94e−14 and the boundary residual is 3.73e−14. Both a 1% change-only screen and an absolute fitted extinction screen would pass. An augmented-rank refusal could flag the case. At a relative frequency offset of +1e−5, (6,3) TE error drops to 6.21e−6 against a separate 2,016-unknown shipping reference (one mesh at offset); augmented condition drops to 2,802.

An original unmodified call to the CHIEF method at (6,3) returned a 5.06467% field error. This confirms the behavior of the instrumented system which exposes the augmented singular values. The 13 extra points are one seeded unsymmetric control chosen independently of the fields. They remove the blind spot here. Additional probes do not give a general uniqueness or error guarantee.

Bodies.solve evaluates the ordinary condition number of its **boundary** matrix after its TE least-squares solve. The rank and condition of the augmented system can differ. Its TM combined-field operator is (I/2 + D − i k S), independent of this probe placement. For TE it solves (I/2 − D)u = inc in least squares together with −D_in u = inc_in. A rank truncation in that augmented solve can pick a finite minimum-norm field along a discretely unresolved mode. A small residual on the fitted points can coexist with a large field error.

## Non-star-shaped input

The literal, clockwise GHOST .geo case is a U with a 100 mm width and 80 mm height, 20 mm bottom and side walls, at 4.85 GHz. The mean of its eight vertices lies in air. Of its 64 default probes, **50 are exterior** (0.18–19.5 mm from the nearest side). TE enforces extinction there despite the physical exterior total field. A point-in-polygon filter removing those rows is a controlled diagnostic. TM uses the same operators both times and does not use the CHIEF rows.

| Order/depth | Default TE error | TE error retaining only true interior points | TM error |
|---|---:|---:|---:|
| 6/6 | 40.55% | 9.30e−6 | 1.15e−5 |
| 8/8 | 39.74% | 7.16e−7 | 8.70e−7 |
| 9/9 | 39.15% | — | 2.53e−7 |
| 10/10 | 38.53% | — | 7.43e−8 |
| 11/11 | 37.89% | — | 2.07e−8 |

The original solver at (6,6) reproduces 40.55%. The two shipping P3 references agreed within 1.91e−7 TE and 9.85e−9 TM. Changing both order and depth from (8,8) to (9,9) changed the results by **0.87385% TE and 0.00006168% TM**, while the finer TE error was 39.15%, 44.8 times the measured change. A 1% complex change screen alone would accept. The original study used tighter targets as well. This result falsifies the extrapolation of its 0.44 ratio. The absolute fitted extinction exceeds unity on the U, so a separate fitted-residual screen could flag this case. The resonant square has the opposite behavior.

## Implication for the proposed experiment

Pursue the resonance-safe coated formulation as a research step. Use a formulation with genuine exterior uniqueness in both polarizations, an independently evaluated hypersingular normal trace for the Neumann/flux blocks, orientation and jump tests, and a reference at an exact interior eigenfrequency. The earlier combined-layer/regularized hypersingular prototype already passed coated-circle analytic controls and square-core / outer rectangle resonance tests. Its 0.4 mm coated-gap control still failed accuracy after cross-quadrature stabilization. Test that gap with local density resolution on both faces before expanding to a three-way junction. At the junction, model the actual region adjacencies and transmission/PEC traces. Applying closed-contour two-region formulas independently on three edges is not a validated junction coupling. Keep both-channel, correctly phased field references, face and corner resolution changes, refusals, cost and physically admissible probe locations in the report. The unmodified TE extinction rows are inadequate as either a resonance cure or a certificate.

## Reproduction

Set GRIM_ROOT to an export of 0ebf027 and SURVEY to Claude's exact survey directory within 0914b0a's original audits tree (its relative imports use previous studies). Run bash reproduce.sh from this directory with the shipping scientific Python environment and Linux shared library. original.py calls both public research solve methods verbatim. resonant.py uses their unchanged matrix assembly and instruments the same least-squares and direct equations, with an explicit matching singular-value cutoff. The raw complex fields, fitted rows/coordinates for instrumented runs, exact grid files for shipping, diagnostics, shared-host wall and process peak MiB are under results/. Recompute the summary with python score.py. The precision of high-condition results can depend on LAPACK/BLAS. Timings from this diagnostic are not controlled speed comparisons.
