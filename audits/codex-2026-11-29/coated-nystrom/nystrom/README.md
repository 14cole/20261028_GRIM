# Direct boundary traces for a PEC core with one homogeneous coating

This research backend solved both physical polarizations on three literal polygon models. Each case used a single frequency and all 180 requested monostatic directions. The input supports an exterior dielectric interface and a closed PEC core separated by a positive distance. Coordinates are metres. The numerical kernel assumes valid nested CCW loops, positive real permittivity and permeability and passive or lossless media. Open boundaries, additional materials, junctions and general input preflight are outside this implementation.

## Equations and fields

Use the exp(+iωt) sign and outgoing G = −i H₀⁽²⁾(kr)/4. Let S and D denote the single- and double-layer operators and take both boundary normals to point out of their enclosed loops. Let u and q be the outer total field and exterior derivative along the outer normal. The interior shell derivative on that interface is βq, with β = μᵣ for TM and εᵣ for TE. At the core, uᵢ and qᵢ denote the field and its shell-side normal derivative along the core's outward normal. PEC gives uᵢ = 0 for TM and qᵢ = 0 for TE. The unknowns are u, q/k₀ and the one free core trace, scaled by 1/k₀ if it is a derivative.

The three direct boundary integral equations, with principal-value D on the diagonal, are

```
air on outer      (½I − D⁰oo)u + S⁰oo q = incident
shell on outer    (½I + D¹oo)u − S¹oo βq + S¹oi qᵢ − D¹oi uᵢ = 0
shell on core     D¹io u − S¹io βq + S¹ii qᵢ + (½I − D¹ii)uᵢ = 0
```

Each lower-case suffix lists target, then source. Superscripts 0 and 1 mean air and shell. These follow from the air scattered representation Du − Sq and the shell interior representation Sₒβq − Dₒu − Sᵢqᵢ + Dᵢuᵢ. The outgoing far field in GHOST's native bare convention is the outer-boundary integral of exp(+ik₀x·d)[q − ik₀(n·d)u]. Width is |B|²/(4k₀).

The code uses Gauss–Legendre collocation nodes and polynomial interpolation within each straight panel. An edge may be split geometrically toward its ends. Far panel integrals use the panel Gauss rule. For near and self evaluations, it integrates the basis on either side of the nearest point with an order-24 Gauss quadrature and a fourth-power coordinate map. The straight same-panel D principal value is zero. Five source/target/wavenumber combinations supply both polarizations. Separate dense complex128 LUs solve the two systems, each shared by its incident directions. Each solution records the original matrix residual and a LAPACK reciprocal-condition estimate. This direct trace formulation can exhibit fictitious interior resonances; the separate resonance study examines that risk.

## Controlled comparisons

Errors are maximum absolute complex-field differences over 180 directions divided by the peak reference amplitude in that polarization. They include phase. They do not bound fractional error at every null. All objects use one physical origin and each test preserves literal vertices unless the number of facets is the experimental variable.

Concentric circles at 2.5 GHz had radii 35/50 mm and centre (11,−7) mm. Ground truth is the independently implemented coated-cylinder modal series in the sibling analytic directory. Order four was fixed on each inscribed straight edge. Reducing the edge length changes both the approximation of the circle and the density. The same-polygon crosscheck below isolates the much larger geometrical contribution.

| Material | Facets per loop | TE error | TM error |
|---|---:|---:|---:|
| εᵣ=2.6−0.12i, μᵣ=1.15−0.04i | 16 | 5.77% | 1.39% |
| Same | 32 | 1.49% | 0.405% |
| Same | 64 | 0.377% | 0.109% |
| Same | 128 | 0.0946% | 0.0283% |
| εᵣ=2.2, μᵣ=1 | 16 | 1.32% | 2.81% |
| Same | 32 | 0.366% | 0.743% |
| Same | 64 | 0.0943% | 0.192% |
| Same | 128 | 0.0238% | 0.0486% |

On the unchanged 32-sided lossy/magnetic polygon, the same order-four calculation agreed with GHOST's refined literal polygon within **0.00111% TE and 0.00576% TM**. A smooth-cylinder reference and an identical-polygon reference answer different questions.

| Literal lossy/magnetic polygon and resolution | System size | TE error vs GHOST | TM error vs GHOST | Largest held-out boundary error, either polarization |
|---|---:|---:|---:|---:|
| Asymmetric, order 2 ungraded | 56 | 4.21% | 3.34% | 0.144 |
| Asymmetric, order 6 grading 1 | 336 | 0.0219% | 0.0369% | 0.00355 |
| Asymmetric, order 6 grading 3 | 1,008 | 0.00352% | 0.00473% | 0.00123 |
| 0.8 mm near gap, order 2 ungraded | 56 | 7.30% | 3.06% | 0.126 |
| Same, order 6 grading 1 | 336 | 0.0151% | 0.0178% | 0.00317 |
| Same, order 6 grading 3 | 1,008 | 0.00269% | 0.00265% | 0.00113 |

The common reference files for these two true polygons use GHOST P1, subdivision 64. The GHOST change from 32 to 64 was 0.00470% TE / 0.00483% TM on the asymmetric polygon, and 0.00464% TE / 0.00306% TM on the near gap. The finest cross-method differences are comparable to that reference's refinement change.

The optional diagnostic retests all three boundary equations between the collocation nodes, using shifted test points and the independently recomputed integral weights there. Its absolute scale is one unit-amplitude plane wave. The 56-unknown near-gap case had machine-scale original matrix residuals and a held-out boundary error of 0.126. The latter detects underresolution, but shares the kernel formulas and lies on a finite grid. It gives no calibrated far-field error bound. Translating both loops by (13.1, −8.3) mm introduced the expected exp(+2ik₀d·Δ) far-field phase. Both polarizations on both irregular fixtures agreed with the transformed complex fields to within 5.2e−15 of peak.

With εᵣ=μᵣ=1, the outer interface is physically invisible. The order-six, level-three candidate agreed with an entirely separate GHOST solve of just the literal bare PEC core to 0.00105% TE and 0.00186% TM. Enlarging the fictitious outer contour by 36% changed the candidate fields by at most 6.69e−11 of peak. The bare-core GEO files, both GHOST refinements and candidate fields are stored alongside the transparent-medium script.

## API and reproduction

`coated.solve(outer, core, freq_ghz, eps_r, mu_r, angles_deg, order=4, depth=0, near_order=24, batch_size=128, heldout=False, return_traces=False)` returns bare fields, condition and residual diagnostics, stage times and per-loop mesh metadata. Set return_traces to obtain the full physical u_outer, dn_outer, u_core and dn_core per quadrature node and incidence. These arrays are sufficient for external Green identity / physical probe checks. With heldout enabled a second dense test operator is built, affecting time and peak RAM. Source code has no persistent cache. The study does not model production mesh selection, broader material support or resource admission.

From this directory run the following after generating sibling fixtures, analytic code and GHOST references. Choose an available CPU for taskset.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
taskset -c 2 python verify.py ..
taskset -c 2 python transparent.py .. /path/to/GRIM
```

The verification JSON preserves settings, separate held-out residuals on each side, condition estimates, stage times and reference identifiers. The associated NPZ has all complex fields including exact cylinder amplitudes. Raw differences and additional independent physical and resonance controls are available elsewhere in this study.
