# An independent finite-panel reference

The unknowns are the modes across the dielectric opening. The surface remains a **plain rectangle** in every exterior solve. This lets us compute the complex change directly, without subtracting two nearly equal full fields. No GHOST modules, matrix entries, mesh files or geometry processing enter this calculation. The absorbing-box spectral elements in the sibling fem directory are a separate implementation of the same scalar transmission problem.

The files `{case}_{GHz}_{order}.npy` store three 2-by-37 complex arrays in order. They are filled minus plain, air slot minus plain, and the intact plate. Row order is HH then VV. Values are B in the normalization width = |B|²/(4k). The source and observation both point toward the radar (the look), from +x to −x in 5° steps through +y. The time convention is exp(+i omega t). The dense_A files instead include 361 angles by half degrees. The air_B and air_D files are independent direct open-notch controls with two rows of **entire body** fields, plain then open. Subtract before taking magnitude. The tabulated orders 80, 160 and 320 count nonconstant aperture modes per polarization. They do not count GHOST panels or corner subdivisions.

## Construction

Let the slot mouth have width w, center at the top of the body and coordinate s from 0 to 1. Write x = w (s − 1/2) locally. The exterior unit incident scalar is P = exp(i k d·r) with d the look direction. Use u = Ez in HH and Hz in VV. Derivatives are positive outward from the metal into the air. Use the fundamental solution G = −i H0^(2)(k r)/4 and its source normal derivative to define single and double potentials S and D. Denote principal-value double and adjoint double layers by K and K′. We have exterior jumps D+ = I/2 + K and dn S+ = −I/2 + K′. When both trace and source are on the flat top, K = K′ = 0.

In HH take the actual opening trace U. The particular outgoing field 2 D U on just that opening gives U there and zero elsewhere on the top. It leaks onto the three other sides. Solve a regular correction problem on the four intact faces using incident P and these particular sources as forcing. The result has the form

```
u = v + 2 D U
v = P + D sigma
(I/2 + K) sigma = −P − 2 K U.
```

In VV the aperture variable W is width times the normal derivative in air. Use

```
u = v − 2 S W/w
v = P + S sigma
(−I/2 + K′) sigma = −dn P + 2 K′ W/w.
```

Thus v satisfies a homogeneous Dirichlet condition in HH or a homogeneous Neumann condition in VV across the entire flat top. Density systems use Gauss–Legendre quadrature graded into the four corners with adjacent interval ratio 1/4. The static part of K acts exactly on the constant mode by subtracting the observed row sum error relative to −1/2. K′ uses the weighted transpose. As with any pure double or single layer formulation, reject the reference if an interior resonance prevents convergence. The boundary solves do not resolve the small aperture directly. Their right-hand sides use moment projection of the smooth operator between the aperture and the remaining sides.

To sample derivatives without taking a hypersingular limit, use odd or even reflection through the top. Expand v about the center of the opening inside a circle excluding both corners as sums of J_m(k r) times sin(m phi) or cos(m phi), respectively. The expansion coefficients follow by a sine or cosine transform on a semicircle. In HH the desired regular normal derivative times w at mouth position x is the sum of the sine coefficients times m w J_m(k x)/x. Evaluate the limit at x = 0 by the Bessel recurrence. In VV the trace is the sum of the cosine coefficients times J_m(k x). Gauss cardinal polynomials interpolate these smooth functions onto the aperture modes. The Legendre moments of exp(i m pi s) use spherical Bessel functions, so this step does not require high-order quadrature of every oscillating mode. The separate layer panels near the ends of the semicircle keep the potential evaluation well resolved.

Define D0 and R0 as the free upper half-plane maps from U to width times derivative and from W to trace, respectively. Compute R0 on cosines by integrating the logarithmic kernel −2 G after scaling to the unit interval. For D0 on sines, integrate tangential derivatives by parts to reduce the integral to regular source overlaps and the same logarithmic kernel. See `oblique/reference.py` for the exact overlaps, conjugated here for positive time convention. Add smooth aperture reaction matrices A and C from the finite sides as described above. For alpha_n² = (kw)² epsilon − (n pi)², slot depth h and permeability 1, separation in the PEC waveguide gives

```
L_n = alpha_n cot(alpha_n h/w)                 for HH, n ≥ 1
M_n = −alpha_n tan(alpha_n h/w) / epsilon     for VV, n ≥ 0.
```

Use normalized sines in HH and cosines including the constant in VV. Let b be width times the intact total derivative projected onto the sines and a the intact total trace projected onto the cosines. The coupled equations reduce to

```
(L − D0 − A) U = b
[I − (R0 + C) M] V = a,   W = M V.
```

Green reciprocity gives the monostatic changes −bᵀ U in HH and aᵀ W in VV. The transpose in this convention is bilinear. Conjugating it would erase the translation phase. The release normalization uses +i H0^(2)/4 as the outgoing Green factor, so the independent intact radiation integral with G carries the opposite overall sign.

The controls below test this sign as well as magnitudes. In the plane-only control the legacy oblique implementation uses the electric TE basis, so its incident axial magnetic field carries a minus sign. The check uses −2i conjugate(A_TM) and +2i conjugate(A_TE). Its first preflight used the first sign for both and disagreed by twice the VV peak. That was a control conversion error, fixed without changing the panel calculation. The two plane computations use the same half-space integral code, so this is a normalization check. Redrawing the full open groove and solving a second exterior equation on the entire stepped polygon is the independent test of the aperture treatment.

## Regeneration

With the bench environment, run from this directory. The first command reads only stored numbers. The remaining commands rebuild the reference families.

```sh
python summarize.py
python batch.py
python refine.py
python control.py
```

Units are mm and GHz, k = 2 pi f / 299.792458 per mm. The unit control divides all dimensions by 25.4 while multiplying the numerical wavenumber by 25.4. The file PLAN.md sets the original gates. A uniformly scaled field must trip the 0.5% of peak check when changed by 1%. The controls only test the geometry family in cases.json.

The scripts `batch.py` and `refine.py` skip existing fields to support interrupted runs. To regenerate everything, copy the directory to a sibling with only the Python sources, keeping the parent cases.json and the same relative paths to oblique and plane. The independent air controls can be read from disk with `python control.py --stored`. A separate case can pass dimensions and material directly to `calc(name,f,N,geom)`. The angular sampling arc is limited to 0.23 wavelength, 0.36 of the body height and 0.30 of the distance from mouth center to the nearer edge. For a holdout close to an edge, the optional argument `edge_fraction` adjusts only the last fraction, keeping the arc inside the nearest corner. The radius must exceed twice the opening width. The 0.30 default applies to all A–E fields here.

## Results for A–E

All 21 geometry and frequency pairs converged at all 37 looks in each channel by both prespecified criteria. The table reports independent maxima over those pairs and looks for **filled minus plain**. Each peak used to normalize a complex discrepancy is that geometry, frequency and channel's peak differential field at the finer resolution. A relative complex error instead uses the local field at that look. These are measured changes under refinement, with no rigorous upper bound on error.

| Modes | Channel | Absolute dB | Complex % of peak | Relative complex error |
| --- | --- | ---: | ---: | ---: |
| 80 to 160 | HH | 0.002815 | 0.03241 | 0.000325 |
| 80 to 160 | VV | 0.000041 | 0.000939 | 0.00000942 |
| 160 to 320 | HH | 0.001102 | 0.01269 | 0.000127 |
| 160 to 320 | VV | 0.000015 | 0.000325 | 0.00000325 |

At 3 GHz in A, 361 half-degree looks give maximum changes of 0.001100 dB HH and 0.000002 dB VV from 160 to 320 modes. The weakest HH look is end-on at 180°, 42.516 dB below the differential peak, and the weakest VV look is at 0°, 14.839 dB below. Both remain finite. A finite plate scatters even at grazing through its edges. The half-degree results match all coincident 5° samples to rounding error.

At 320 modes the B and D open-notch controls differed from direct stepped polygons by at most 0.000716 dB HH and 0.000207 dB VV, at most 0.00824% and 0.00229% of their differential peaks respectively. The stepped-polygon calculation itself changed by up to 0.000084 dB and 0.000839 dB on refinement. The earlier independently stored D open-notch HH field differed by at most 0.001814 dB at 160 modes. D mirror symmetry and B length-unit rescaling both agreed within 5e−14 local complex error. The 1% scale fault failed the 0.5% peak check in both channels. No shifted-rectangle test was run here.

As a separate analytic check take the air groove depth h to zero under normal incidence on the plane. The unperturbed HH normal derivative is 2 i k. Taylor expansion of the recessed Dirichlet boundary gives aperture trace 2 i k h to first order. In VV the intact trace is 2 and the perturbed normal derivative is −2 k² h. Reciprocity gives +4 k² w h and −4 k² w h respectively. From h/w = 0.001 to 0.00001, with the mode counts increased as recorded in PLAN.md, HH relative error falls from 0.943% to 0.132% and VV from 0.00412% to 0.0000412%. Both clear the 0.5% final gate. See `summary.log` and `control.log` for full numbers. Convergence of the filled and air returns separately does not certify their much smaller difference.
