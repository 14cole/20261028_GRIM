# Interior-frequency stress test of the direct-trace solver

The unmodified research solver can return incorrect complex fields despite accurately solving its discrete equations. The failure occurs at calculable interior frequencies in these examples. Current production GHOST is an independent reference here. Its returned fields stayed smooth across the two core frequencies tested.

## Fixed geometries and controls

All sizes are in metres. The outer contour is an exact 0.103 × 0.088 rectangle centered at (0.003, −0.001). The PEC core is an exact square of side 0.050 centered at (−0.004, 0.002), except for one control using an inscribed regular polygon approaching a circle of radius 0.025 at the same center. We used unit permeability, external vacuum, 180 monostatic angles from 0° through 358° in increments of 2°, and the full complex TE and TM fields. All error figures are the maximum absolute complex difference across these angles divided by that polarization's peak reference magnitude.

The square core's interior (1,1) Dirichlet frequency is c√2 /(2a√εr), where a is the side. The exact values for real permittivities 1 and 2.25 are 4.23970560001 and 2.82647040001 GHz. The outer rectangle's (1,1) Dirichlet frequency *in air* is (c/2)√(1/w² + 1/h²) = 2.24039369975 GHz. These formulas use the actual straight-sided contours of the experiment. The interior of a PEC is excluded from the physical wave domain. When the coating is vacuum, its outer interface is removable.

The square candidate uses 5-point Gauss collocation (degree-four trace interpolation per straight subpanel), dyadic corner grading at depths 1–4, quadrature order 32 for near interactions and offset noncollocation nodes for testing the equations. The finest square matrix has 480 unknowns per polarization. The program records its reciprocal singular-value range, estimated 1-norm condition number, numerical rank, equation residuals and core traces. Our square GHOST controls independently call the production Dense solver with fixed P2 Galerkin meshes. For the vacuum coating we omit the outer boundary from the GHOST geometry. The solver's discrete quality gate passed. We checked reference agreement across refinements and frequency continuity separately. The second control compares against a circular-cylinder harmonic series with no fictitious outer boundary.

## Exact square core frequencies

| Coating | Candidate TE error | Candidate TM error | Frequency-neighbor TE error at −0.01% / +0.01% | Est. cond₁ at center, TE / TM |
|---|---:|---:|---:|---:|
| Vacuum | 1.97049 | 0.000233 | 0.000372 / 0.000251 | 1.53×10¹⁰ / 5.89×10¹¹ |
| Lossless εr=2.25 | 1.67436 | 0.000289 | 0.000340 / 0.000235 | 2.80×10¹⁰ / 6.30×10¹¹ |
| εr=2.25−0.0225i | 0.000354 | 0.000383 | — | 3.04×10⁴ / 7.49×10³ |

For the weakly lossy case the center denotes the exact frequency calculated using Re εr. The vacuum GHOST reference changed by 1.00×10⁻⁵ TE and 3.32×10⁻⁶ TM between its finest two center meshes (280/416 panels). The lossless GHOST reference changed by 2.25×10⁻⁴ TE and 2.01×10⁻⁴ TM between its two center meshes (224/416 panels). Linear interpolation at the center from ±0.01% changed the vacuum/lossless GHOST TE by 1.21×10⁻⁷ / 3.62×10⁻⁷. The same comparison within the candidate alone changed TE by 1.97051 / 1.67427. The candidate TE error for vacuum at depths 1, 2, 3 and 4 was 1.366, 0.543, 0.847 and 1.970.

TM gives a different warning. At the vacuum center its full complex far field is close to GHOST, yet the largest angular RMS of the core normal derivative divided by the external wavenumber is 261, versus 1.22 and 1.21 at ±2%. The candidate equations' maximum relative solve residual is only 1.63×10⁻¹³. Filling the candidate vector with zero outer data and the analytical normal derivative of the square's Dirichlet eigenfunction on the core gives ||Av||₂/(||A||₂||v||₂) = 1.58×10⁻⁹, versus about 0.019 at ±2%. This directly demonstrates the near-null core TM degree of freedom. The analogous cosine trial for TE did not isolate its near-null vector. TE's small singular value and erroneous fields are numerical observations. Both vacuum center matrices still have numerical rank 480/480 at 480 times machine epsilon relative to their largest singular value.

## Exact outer frequency with a circular control

For a vacuum shell replace the core with an inscribed regular polygon. Its limiting physical solution is an isolated circular PEC cylinder. The table gives candidate error against that exact cylinder. Off-center columns report the larger error at 0.98 and 1.02 times the outer frequency.

| PEC sides | TE off center | TE center | TM off center | TM center |
|---:|---:|---:|---:|---:|
| 24 | 0.01336 | 6.7918 | 0.01385 | 10.5322 |
| 48 | 0.00335 | 6.6920 | 0.00352 | 10.5004 |
| 96 | 0.000840 | 6.6743 | 0.000886 | 10.4754 |

The 96-gon candidate's center solve residual was 1.03×10⁻¹⁴ TE and 1.48×10⁻¹⁴ TM. Maximum absolute offset-node equation residuals were 0.000170 and 0.000194 even while the output was wrong by many times its peak. The 1-norm condition estimates were 3.36×10¹¹ and 3.88×10¹¹. Also at the outer exact frequency, the original square-core candidate differs from the independently solved bare square by 2.310 TE and 2.724 TM. This gives a cross-check with identical straight-sided physical domains.

At the same outer frequency the error persists with an actual contrasting coating. With a lossless εr=2.25 coating on the square core we measured 0.980 TE and 2.77 TM. With εr=2.25−0.0225i we measured 0.998 TE and 2.78 TM. The two GHOST center-mesh levels agreed within 0.000155 in all four comparisons. At ±2%, all errors against GHOST on both coatings and polarizations were below 0.00034. Material loss helped the core-mode example in the first table but did not remove the outer-mode failure here.

## Scope and release implications

Ordinary frequencies only 0.01% either side of the core frequency worked much better in this sample. The tests deliberately hit the calculated center. They do not estimate how often a user will get near such a frequency, its width for a general mesh, or the accuracy of another integral formulation. A small discrete residual, full numerical rank or first-iteration success cannot certify the output. The measured conditioning clearly distinguishes the exact failing cases here, but the data establish no universal cutoff. Treat this formulation as research until independent exact-frequency controls, coatings, both polarizations and nonresonant controls pass a validated rejection/fallback or uniqueness-stable formulation.

## Reproduction and evidence

Run `bash run.sh /absolute/path/to/ghost-checkout` from a system with the study's Python dependencies and Linux native solver libraries. The source tree used here matches the study reference checkout. The tested research module's SHA-256 is `e6df0d2c2093e5d468bc04fe1f583f2f3b849831f068256b0586a6ca628a56f1`. The harness uses one BLAS and one assembly thread. In these runs the processes were pinned to logical CPU 1. No timings from these shared-host runs are used.

`results/summary.json` is computed from the individual field arrays rather than log excerpts. Each candidate square NPZ contains all 180 complex fields per polarization, all angular core-trace RMS values, and core trace profiles at 0°, 90°, 180° and 270°. The reference NPZs contain all 180 fields. The circular-control NPZs contain the 180 computed fields and analytic fields for each polarization. The archive contains 31 square candidate solves, nine circle candidate solves and 29 GHOST reference solves, each with both polarizations. The JSON beside each solve records the available matrix diagnostics. The `.geo` files are the exact GHOST reference inputs.
