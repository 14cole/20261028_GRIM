# What explains the high-contrast discrepancy?

The test is a smooth, asymmetric, two-interface penetrable scatterer. Its analytic parameterizations are in [geo38.py](scripts/geo38.py). The original GHOST input consists of chords through samples of those curves. **Those are two different boundary-value problems.** If a user actually specified the straight lines as the physical object, the appropriate reference would be the fixed polygon. Moving its vertices would be an input error.

The primary example, skew2, has a shell with relative permittivity 3.07 − 0.063i and an off-centre core with relative permittivity 400. Both permeabilities are unity. The frequency is 1.480 GHz. The base polygon has 328 panels per boundary. All numerical results use both incident polarizations at one-degree intervals including both 0 and 360 degrees. Percentages are maximum absolute complex differences over azimuth, divided by the peak amplitude of the reference channel. They are not dB errors.

## Independent reference

[smooth38.py](scripts/smooth38.py) solves for Cauchy data on the analytic curves. It uses an independent periodic Nyström discretization, spectral derivatives of the trigonometric geometry and logarithmic product integration. The GHOST implementation uses Galerkin densities and combined potentials. The reference imports no GHOST kernels, matrices, quadrature, solver, fit or far-field implementation. It shares the analytic geometry, material definitions and incidence convention. It is a second numerical method, not an exact solution of the asymmetric problem.

Write q = (1/β) ∂u/∂n with β equal to relative permittivity for the first channel and relative permeability for the second. Both normals point out of the volume enclosed by their contour. With exp(+iωt), the outgoing Green function is −i H₀⁽²⁾(kr)/4. Write S for its single-layer trace and K for the principal-value source-normal derivative trace. Using 0, 1, 2 for air, shell and core and a, b for the outer and inner boundaries, the four equations are

```text
(½I − K0aa) ua + S0aa qa                                        = uinc
(½I + K1aa) ua − β1 S1aa qa − K1ab ub + β1 S1ab qb              = 0
       K1ba ua − β1 S1ba qa + (½I − K1bb) ub + β1 S1bb qb        = 0
                              (½I + K2bb) ub − β2 S2bb qb        = 0
```

The minus sign of the inner normal of the shell is included explicitly. Logarithmic singular terms are split off using the periodic log of 4 sin²((t−s)/2), with convolution multipliers −2π/|m| for m ≠ 0 and zero mean. The code supplies analytic coincidence limits for the smooth parts. The field for receiver direction d is the integral of exp(ik₀ d·x) times (q − ik₀ d·n u) along the exterior boundary. No scale or phase factor was fitted to GHOST.

Checks are archived in [reference](raw/reference.gz), [circles](raw/circles.gz) and [physical checks](raw/physics.gz).

* Two concentric transmission cylinders, relative core permittivity 17 and 400, were compared against the independently assembled four-coefficient cylindrical series from [the earlier kit](https://github.com/14cole/20261028_GRIM/blob/28d992dca921b9c410da1d1e752b0ca97413f6f5/src/series.py). The largest relative discrepancy at 256 nodes was below 6e−15. Series orders 48 and 64 agreed within 1e−12. An earlier excessive 120-mode check overflowed the unscaled cylindrical functions on the low-frequency case. Its exception was discarded and both controls were rerun with verified finite truncations.
* For skew2 the smooth solution changed by 7.2e−14 VV and 5.6e−15 HH from 384 to 512 nodes per contour. The lobed case changed by less than 3e−15. The largest reference-grid change from 256 to 384 over the 22 survey settings was 1.47e−10, on the ε=800 case, for which the study also used 512 nodes. These differences are convergence checks and cannot serve as rigorous bounds.
* [physical38.py](scripts/physical38.py) checks receiver exchange on a full bistatic matrix, a 37-degree rotation plus a translation with the expected double propagation phase, and the integral of outgoing power. With this normalization the mean square far-field amplitude over receivers divided by four equals −Im ∫ conjugate(u scattered) ∂n(u scattered) ds. The repeated endpoint is excluded from this integral. The largest discrepancies on the four reference controls were below 6e−14 for reciprocity, 1e−14 for radiation balance and 4e−13 for the rigid motion. These checks belong to the independent reference. The candidate GHOST runs were monostatic.

## Fixed geometry against resampled geometry

The [mesh comparisons](mesh.csv) isolate geometric error with two equal-width P1 systems, 656 panels per interface. In each comparison the reference is the 512-node smooth calculation unless two polygons are explicitly compared.

| Boundary operation | VV error | HH error |
|---|---:|---:|
| Original 328 chords per interface | 17.19% | 0.482% |
| Bisect each straight chord without changing the outline | 17.22% | 0.552% |
| Resample outer boundary, bisect old inner chords | 17.22% | 0.537% |
| Resample inner boundary, bisect old outer chords | 4.21% | 0.148% |
| Resample both | 4.21% | 0.133% |
| Resample both at 1,312 panels | 1.05% | 0.0346% |

With respect to the straight-bisection result, resampling just the inner curve changed VV by 12.89% of peak. Resampling only the outer curve changed VV by 0.0436%. At higher order, P3 on the original 328 chords and P2 on their 656 collinear halves agreed to 1.93e−5 VV and 8.96e−7 HH, but both retained about 17.21% VV error against the smooth body. The high-order comparisons failed the condition gate and remain diagnostics.

## Evidence for a narrow physical response

[The frequency study](band.csv) uses 41 independent smooth-boundary solves at each of two resolutions, spaced 25 kHz across 1479.5–1480.5 MHz. A least-squares fit used alternate samples and reserved the 20 interleaved frequencies. At all VV azimuths the same local complex pole was fitted with separate polynomial backgrounds and residues. For a trial pole p and detuning x, multiplying by x − p lets us project out the polynomial and solve for p, then refit the background and residue. Neither the GHOST matrix nor its condition estimates enter the fit.

With a quadratic background the two grids gave centers 1479.850272 and 1479.850273 MHz and imaginary parts near 0.51605 MHz. The inferred Q is about 1,434. Held-out peak-normalized error was 7.82e−6 versus 0.0501 for an ordinary cubic fit. A linear background moved the center by about 46 Hz and gave held-out error 2.08e−4. The estimates support a narrow resonance. They do not constitute an eigenvalue proof, and the displayed digits describe the fit, not experimental precision. Original P1 at 1480 MHz more closely matched the smooth response 50 kHz lower on this discrete grid, reducing the VV gap from 17.19% to 2.23%. A simple frequency shift does not explain the entire difference.

In a separate loss scan, changing the core from 400 to 400 − 2i reduced the original VV discrepancy from 17.19% to about 0.155%. This changes the physical problem. Adding loss is not a proposed remedy.

## Two isolated interventions

**Curvature adjustment.** For a smooth parametric curve with uniformly spaced parameter samples zᵢ, linear interpolation between two neighbors has a mean leading error h² z″/12. At each vertex the experiment adds the normal component of (2zᵢ − zᵢ₋₁ − zᵢ₊₁)/12. The centered tangent defines the projection. This is a leading-order correction to the mean boundary position. The resulting polygon no longer interpolates the supplied points. For a circle its area error scales like h⁴, which is one geometry check, not a guarantee about fields. No curve detector is proposed. Never infer permission to move engineering vertices, corners, narrow clearances, seams or contacts from this study.

**Core representation.** In the regional combined representation Sφ + γDφ, only the core’s auxiliary double-layer coefficient changes sign. The shell and exterior, material constants and transmission conditions are untouched. Other exploratory sign and scale choices are in mesh.csv. The motivation is to change the auxiliary representation and its conditioning. The condition number depends on that representation and its scaling. It cannot diagnose physical convergence by itself. No general uniqueness claim is made for a reversed sign in arbitrary lossy or multiply connected media. The test requires a mathematical review before product work.

For the original geometry the sign change alone moved the condition estimate from 825,898 to 44,890 while leaving VV error around 17.18%. The HH error rose from 0.482% to 0.682%. It worsened HH versus the original sampled geometry at all 22 survey points. In contrast, the curvature adjustment alone and the combined intervention both improved each channel versus stock at all 22 points. These are correlated points from three geometry families. The combined choice is not always the best choice for a particular channel.
