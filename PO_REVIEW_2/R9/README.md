# PO SOLVER CROSS REVIEW 2 (Codex): R9

**The full-wave solution for a scalar surface impedance missed 5 of 30 coated sphere cases by over 3 dB, and giving PO the exact local oblique slab reflection changed none of its 1,440 pass or fail decisions.**

Tested GRIM `c7edff98ee165cc1e925faa015015b7656e497e1`. Codex developed the independent concentric-shell and wedge calculations outside GRIM. No measurements enter this test. The two FREDDY examples are synthetic passive Debye materials. They cannot establish errors for commercial absorbers, thin fins or an entire vehicle. A general full-wave coated-body solver remains open.

Run `bash PO_REVIEW_2/R9/repeat.sh` on this branch with Linux and project dependencies. It writes data beside the scripts. The actual run used Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0, Matplotlib 3.10.8 and mpmath 1.3.0. One worker, one BLAS thread. The controls have no fitted parameters.

## A material limit, separated from an implementation error

A 2.54 mm shell covers a concentric perfectly conducting core. Outer radii are 8, 25 and 50 mm. Frequencies are 1, 3, 5, 7 and 10 GHz. Azimuth runs from 0° through 345° by 15°, elevation 0°, VV and HH. The exact level of each sphere is independent of angle and polarization. Each of 30 physical controls therefore gets repeated 48 times. All counts include weak samples. Depth is measured below the five-frequency reference peak for that radius and material.

The sphere meshes have 960 and 3,968 triangles. The following counts use the finer one. Signed differences use test minus reference. The absolute value must exceed 3 dB to count as a miss.

| Prediction | Reference | VV misses / 720 | HH misses / 720 |
|---|---|---|---|
| GRIM PO | Exact shell | 384 | 384 |
| Angle-dependent PO trial | Exact shell | 384 | 384 |
| GRIM GHOST option | Exact shell | 96 | 96 |
| Impedance sphere series | Exact shell | 120 | 120 |
| GRIM GHOST option | Impedance sphere series | 0 | 0 |

[Physical controls](reference.csv) · [Every angle and both meshes](levels.csv) · [All depth counts](depth.csv) · [Azimuth plots](spheres.png)

At **25 mm, magnetic, 3 GHz, azimuth 0°, elevation 0°, VV**, the exact shell is −33.74490 dBsm, 3.21162 dB below peak. Its numerical check differs by less than 10⁻¹² dB. Results on the 3,968 triangles are

| Model | Level dBsm | Difference from shell dB |
|---|---:|---:|
| PO | −28.59372 | +5.15118 |
| Angle trial | −28.46242 | +5.28248 |
| GHOST option | −41.31890 | −7.57400 |
| Scalar impedance sphere, exact series | −41.60903 | −7.86413 |

GHOST is only +0.29013 dB from the boundary problem it was given in this example. The 7.86 dB discrepancy remains even with an exact solution of that boundary problem. The scalar impedance replaces a volume layer with one local boundary condition. Each spherical mode actually sees its own electric and magnetic response. Improving the numerical solver alone cannot restore that information.

On the fine meshes, the GHOST option brought 672 samples within 3 dB of the shell and pushed 96 outside. The largest GHOST discrepancy against the scalar boundary was 0.407 dB. All six fine-mesh solves took 1.21 s for PO and 199.82 s for the option on a shared host, including the solver file write. The full sequence on both mesh sizes reached 643.0 MiB process peak RSS. This cumulative high water mark cannot isolate the option's memory cost.

**Trial and cost.** In a separate process `angle.py` replaces the facet reflection only, in memory. At direction cosine c it uses q = √(εμ − 1 + c²) and the grounded slab impedances iμ tan(kdq)/q and iq tan(kdq)/ε for TE and TM. It leaves geometry, integration and all other terms alone. All six convex fine meshes have zero sharp edges. A second unmodified PO run reproduced all 1,440 saved levels within 10⁻⁹ dB. The angle trial reduced absolute error on 672 samples and increased it on 768. The largest level change was 1.095 dB. Every radius, including 50 mm, had zero gain in 3 dB passes. This trial supplies no evidence to implement that change for spheres. It cannot assess coated-edge or cavity behavior.

Two runs each, ordered stock, trial, trial, stock, used fresh processes. Summed CPU seconds for the six solves, including writing and reading results but excluding mesh generation and startup, were 0.810 and 0.919 stock, 1.107 and 1.125 trial. The mean increase was 0.251 CPU seconds. Wall times were 2.081 and 2.184 seconds stock, 2.666 and 1.922 seconds trial on a shared machine. Peak process RSS was 140.8–141.6 MiB stock and 140.6–141.2 MiB trial. These data do not resolve a memory increase.

## How the reference was checked

- `exact.py` reads the two `GRIM_Backend/po/example/*_100mil.csv` files for the scalar boundary. Separately, it linearly interpolates the complex permittivity and permeability in `tools/FREDDY/materials/demo_lossy_dielectric.csv` and `demo_magnetic_loss.csv`. Reconstructing the grounded planar response at normal incidence matched the exports to within 2.64 × 10⁻⁷ Ω at all ten material-frequency pairs. No layers were inferred from an impedance.
- For time dependence exp(+iωt), use outgoing spherical Hankel functions of the second kind. Let p and h be the regular and outgoing Riccati functions at the exterior argument kR. With impedance in free-space units the two coefficients are (p′ − i Ztm p)/(h′ − i Ztm h) and (p + i Zte p′)/(h + i Zte h′). The alternating sum of the first minus the second, weighted by 2n+1 and multiplied by i/(2k), gives the backscatter field. Levels are 10 log₁₀(4π |field|²) dBsm.
- In the shell, radial functions solve u″ = [n(n+1)/x² − εµ]u with x = kr. TE starts at zero value on the core and TM starts at zero derivative. At the outside, Zte = iµu/u′ and Ztm = −iu′/(εu). The first evaluation forms each radial solution as a linear combination of regular and irregular Riccati functions. The second propagates the radial equation directly with DOP853. For the scalar sphere, both impedances are set to the same exported value.
- The largest check on the shell over both radial paths and 28 versus 36 terms was 1.33 × 10⁻⁷ dB or less. Replacing the shell with free space recovered the bare core level within 8 × 10⁻¹⁵ dB. A separate scalar-impedance check used half-integer cylindrical Bessel functions and a derivative recurrence at 40 decimal digits through order 44. It agreed to within 1.57 × 10⁻¹³ dB. These checks cover numerical sensitivity. The paths share the outer scattering sum and the same ideal geometry. They do not quantify material uncertainty.

## Coated edges

**The integral passed all 8,120 coefficient checks. The interpolated table missed 7 of 4,060 VV and 4 of 4,060 HH samples, all at least 101.85 dB below their sampled peak.**

The exterior wedge angles are 225°, 270° and 315°. Both faces carry the same exported impedance. The edge is along +z. The first face starts at +x. The radar moves through the exterior angle from 0.5° in steps of 2°, elevation 0°, excluding the poles. VV has its electric field parallel to the edge. HH has its magnetic field parallel to the edge. Polarization, material and frequency are fixed for each azimuth cut. The sampled peaks lie near geometrical-optics poles. Depths depend strongly on this particular grid. An infinite wedge has no finite-object dBsm. The metric here is 20 log₁₀ of the magnitude of the diffraction coefficient in GRIM's normalization.

For example, at 270° exterior angle, 5 GHz, magnetic demo, azimuth 0.5°, elevation 0°, VV, the reference was −86.46469 dB, 116.58205 dB down. The direct integral differed by −0.00000006 dB. The reconstructed table gave −93.92823 dB (−7.46354 dB). The reference moved 0.00000082 dB on refinement at this point. These are coefficient checks only. No finite-object accuracy gain can be assigned to eliminating this interpolation error.

**Independent calculation.** The test evaluates Maliuzhinets' product by summing log gamma functions, avoiding GRIM's quadrature and argument continuation. In the defining integral expand 1/cosh(πt/2) and 1/sinh(βt) in exponentials, with β the exterior angle. Integrating the cosh(zt) − 1 numerator gives factors [1 − z²/((2m+1)π/2 + (2l+1)β)²] raised to (−1)ᵐ. Pair even and odd m. For each l ≥ 0 the z-dependent part is Γ(b+u)Γ(b−u)/[Γ(a+u)Γ(a−u)] with u = z/(2π), a = 1/4 + (l+1/2)β/π and b = a + 1/2. Constant factors cancel in the ratio. The two evaluators share the wedge formula and pole convention.

The reference extrapolates the last four of 16, 32, 64, 128 and 256 terms in inverse truncation length and compares with the preceding four. The maximum change was 0.000031 dB. The maximum difference between the direct GRIM integral and the final reference was under 0.000002 dB. For the separate table test, `wedges.py` adds the direct and reflected terms back to the production correction. This includes angle rounding and table interpolation. The quantitative tests are restricted to equal coatings and incidence perpendicular to the edge.

[Wedge data](wedges.csv) · [Coefficient plots](wedge.png)

![Sphere cuts](spheres.png)
![Wedge cuts](wedge.png)
