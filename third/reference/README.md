# Two infinite-plane references for UPD-264

These calculations import no GHOST code. A localized part has amplitude f in wavelengths, with range factor exp(−ikR)/R suppressed, k = 2π. Multiply by the free-space wavelength in meters for comparison to GHOST's complex amplitude. Its RCS is 4π |f|² in the corresponding square units. The aspect θ is measured from the surface normal and each output has rows VV then HH. Both files use exp(+iωt).

The mirror calculation is exact for centered hemispheres on PEC. The plug calculation gives only the first derivative with respect to material contrast, for a flush cylindrical inclusion in a uniform planar coating on PEC. Neither uses auxiliary metal plates. Neither can validate an arbitrary round fastener on an arbitrary layered skin.

## Hemispherical metal, material or coated metal projection

The equatorial plane is a PEC mirror extending to infinity. Continue the hemisphere and its concentric layers below the plane, and add a reflected incident wave with opposite tangential electric and equal normal electric field. The total field then obeys the PEC boundary condition by symmetry. The incident wave gives spherical backscatter at angle π and its mirror gives a second term at scattering angle 2θ. This construction also removes the specular wave from the otherwise unbroken plane. The phase origin is the center at the plane.

For angular order ℓ, write ψ(x) = x jℓ(x), ζ(x) = x hℓ²(x) where the superscript denotes the second kind. In the exterior each scalar radial field is ψ − A ζ. At shell index m = sqrt(εμ), write the internal radial field u as ψ(mx) − t ζ(mx). For a homogeneous body t = 0. For a conductor core of radius a use the following values. Primes mean argument derivatives.

| Family | t | Boundary coefficient q |
|---|---|---|
| Electric aℓ | ψ′(mka)/ζ′(mka) | ε |
| Magnetic bℓ | ψ(mka)/ζ(mka) | μ |

At the outer surface match u and its derivative weighted by 1/q. Put v = (m/q)u′. Eliminating the internal amplitude gives A = (ψ′u − ψv)/(ζ′u − ζv). A bare conductor uses ψ′/ζ′ or ψ/ζ directly.

For c = cosine of scattering angle, πℓ = P′ℓ(c), τℓ = ℓ(ℓ+1)Pℓ(c) − cπℓ. With wℓ = (2ℓ+1)/(ℓ(ℓ+1)), the usual two vector sums are

```
S1(c) = Σ wℓ (aℓ πℓ + bℓ τℓ)
S2(c) = Σ wℓ (aℓ τℓ + bℓ πℓ)
fVV =  i/k [S2(−1) + S2(cos 2θ)]
fHH = −i/k [S1(−1) − S1(cos 2θ)].
```

At normal incidence the two values coincide. HH vanishes at exact grazing on this ideal infinite plane. A metal dome may retain a nonzero VV field there. The Rayleigh PEC limits are k²a³ (2 − cos 2θ) in VV and k²a³ (1 + cos 2θ)/2 in HH.

The [series check](mirror_convergence.csv) covers 130 bodies and 23,530 nonzero samples. Increasing the truncation by 14 terms changed the ratios by less than 1e−14 dB and complex levels by less than 1e−14 locally. A direct outward integration of u″ + [εμ − ℓ(ℓ+1)/x²]u = 0 from the PEC wall on 32 cases reproduced all partial-wave coefficients to 1.54e−11 in absolute value. The integration uses x = kr, so it propagates [1,0] and [0,1] directly without internal Bessel functions. Air shells reduced to the smaller bare core and lossless waves obeyed Re(A) = |A|². Small-sphere controls were within 0.004% of channel peak, including signs. A 1% peak fault caused a 6.44 dB miss at 83° in HH. See [log](mirror_checks.log). The curve is an analytic hemisphere. A chordal meridian introduces additional geometric error.

## Weak flush plug

A uniform slab with relative properties ε and μ occupies −h < z < 0, over PEC at z = −h. The perturbation is a cylinder of radius a between the indicated bottom and top coordinates. In that volume the constitutive parameters become ε + t Δε and μ + t Δμ. The return from plug.py is the derivative of the scattered field at t = 0, including the requested Δ values.

Write s = sin θ, c = cos θ and q = sqrt(εμ − s²). Suppress the common lateral phase exp(iksx) of each field. For unit incident electric field the tangential electric field inside is iB sin(kq(z+h)), and the normalized tangential magnetic component is YB cos(kq(z+h)). In TE use (Ey, η₀Hx), Y = q/μ, Y₀ = c, incoming tangential E₀ = 1. In TM use (Ex, −η₀Hy), Y = ε/q, Y₀ = 1/c, E₀ = c. From the interface conditions,

```
B = 2 Y₀ E₀ / [iY₀ sin(kqh) + Y cos(kqh)] .
```

The longitudinal fields are η₀Hz = −s Ey/μ (TE), Ez = s η₀Hy/ε (TM). Reciprocity with the receive mode at the same monostatic look gives

```
f′ = k²/(4π) πa² [2J₁(2kas)/(2kas)] ∫ [Δε E·E − Δμ (η₀H)·(η₀H)] dz .
```

The products are bilinear, with no conjugation. The lateral area factor integrates exp(2iksx) over the circular section. The phase origin is the slab top z = 0. If the drawing puts its origin on the metal instead, the change of origin multiplies this answer by exp(+2ikh cos θ). At finite contrast the omitted higher terms must be assessed by contrast refinement. Zero contrast and extreme cancellation can instead be limited by the numerical difference of the two computed bodies.

For a guided TM field of phase index n, Hy varies as cos(kq(z+h)) in the layer with q = sqrt(εμ − n²). Over the layer it decays as exp(−kαz), α = sqrt(n² − 1) chosen with positive real part. Match Hy and (1/ε) ∂Hy/∂z to obtain q sin(kqh)/ε = α cos(kqh). In a lossless layer the fundamental branch gives h = atan(εα/q)/(kq). For loss solve the complex equality directly. This determines a phase index for a candidate return wave and gives no prediction of its excitation strength.

For ε = 8 − 0.05i, μ = 1 and h = 0.08687197 wavelengths, the solution n = 1.49996638 − 0.00737805i gives a two-way multiplier exp(−2ikn/3) of magnitude 0.969568 and argument 0.00807°. That is nearly the same phase on successive plates. The transfer check is separate from any claim that the guided wave has the size needed to disturb a physical fastener.

Controls in [verify_plug.py](verify_plug.py) and its [log](plug_checks.log) include a direct numerical ODE solution for Hy, a two-dimensional aperture quadrature, and differentiation of the specular reflection coefficient of a uniform layer. For the last control, use receive incidence with the opposite lateral component, so the longitudinal products have opposite signs and the lateral phases cancel. The derivative of the specular electric reflection equals −ik/(2 cos θ) times the remaining depth integral. An early implementation missed a factor cos θ in each TM amplitude and failed this control. The normalizations were corrected before recording the benchmark. No comparison threshold was changed.

The final specular check agrees to 9.85e−11 of peak. Stacking thin circular perturbations in air over PEC to form a hemisphere agrees with a numerical derivative of the exact Mie image calculation to 4.46e−12 relative to the combined peak, including the phase translation. The depth integration changed by less than 6.4e−14 dB when doubled from 32 to 64 nodes on the control grids. Direct polar area integration agreed with the Bessel factor within 1.47e−13 locally. These are numerical checks on the derivative only. At exactly 90° we set cos θ to zero. The tested grounded dielectric plug then has a zero return in both polarizations for the stated finite-thickness, nonresonant slab. A critical-angle or zero-thickness layer needs a separate limit.

## Reproduction

Use the parent environment in this folder. The routines import NumPy and SciPy only. On this machine verification ran on one CPU.

```sh
python verify_mirror.py
python verify_plug.py
python store_fields.py
```

The last command writes [fields.npz](fields.npz) and [fields.json](fields.json) for the cases of the parent plate plan. Angles are in degrees, from normal. The rows are VV then HH. Each amplitude is in free-space wavelengths. Names are metal, large, resin and magnet for the smooth mirror targets, and weak and half for the first-order plug references with Δε = 0.003 or 0.0015, respectively. A name suffixed by `_fine` is the higher-order calculation on exactly the same angular grid. In the JSON, order counts multipoles for the hemispheres and quadrature nodes for the plugs. Exclude exact zeros from level comparisons. The plug result at a given contrast is derivative times contrast, with no finite-contrast remainder included.
