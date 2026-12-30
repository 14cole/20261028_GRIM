# R3 supplement · GHOST driven by a local source

**A 3 GHz dipole 4 mm above a conducting sphere needed signed orders through 32 for 1% error in equatorial current and only 4 in the scattered far field, while ordinary GHOST plane-wave backscatter stopped at 7.**

This is a direct test of [GHOST's internal modal matrices](../../tools/GHOST/ghost_backend/bor/solver.py) with a new right-hand side. The [discrete cyclic experiment](../R3/README.md) addressed the separate problem of removing supports. Here the body stays intact. Codex wrote the excitation, modal driver and independent spherical-wave reference outside GRIM. No solver code was changed.

## Test

A perfectly conducting sphere of radius 20 mm is centered at the origin. Its axis of revolution is +z. A Hertzian electric current element of moment 0.001 A·m points along +x at x = 24 or 30 mm. Both sources are outside the metal. The second gap checks the sensitivity to source distance with the same settings. Frequency is 3 GHz, ka = 1.258. We compare the complex azimuthal surface current Jφ at the equator and the azimuthal scattered far-field coefficient Fφ in the same directions. Azimuth runs from +x toward +y, 0.5° to 359.5° by 1° at elevation 0°. The half step avoids the two exact symmetry zeros.

A fixed electric dipole excites this problem. There is no incident plane-wave intensity defining monostatic dBsm or a VV/HH pair. Jφ levels use dB relative to 1 A/m. Fφ levels use dB relative to 1 V, where the scattered electric field approaches Fφ exp(−ikr)/r. Error is test minus exact. Depth is below the peak of the corresponding sampled reference cut.

On each mesh, the stock `solve_bor` plane-wave run covered polar aspects 0° to 180° in 5° steps with default mode tolerance 10⁻⁶ and equal-weight combined field integral equation (CFIE). Both runs stopped at order 7 with cap 14. We use those two cutoffs as controls on the dipole response. **GHOST did not choose these limits for the dipole.** Reusing a plane-wave limit for coupling would be a separate approximation.

[The driver](local.py) evaluates the electric and magnetic fields of the dipole at the meridian Gauss points and 512 circumferential samples. It Fourier transforms the tangential data, uses GHOST's test functions for (Eₜ + η n × H)/2 and applies the signed pole constraints. GHOST assembles the electric and magnetic operators. Each order from −40 to +40 is factored separately and solved for both sources. The equatorial nodal current and GHOST far-field projection acquire exp(imφ) on rotation to each observation. Both quantities are odd about the source plane. Their paired modal coefficients therefore have opposite signs. Simply doubling positive orders at zero azimuth would miss this cancellation.

## Comparison against an independent series

The error column is the complex 2-norm of the difference divided by the exact norm over 360 samples. M denotes the highest absolute order, so M = 40 uses 81 modes. The first M below 1% was found by testing every integer from 1 through 40.

| Gap | Quantity | Error at M = 7 | At M = 14 | At M = 40 | First M below 1% | Samples over 3 dB at 7 / 14 / 40 |
|---|---|---:|---:|---:|---:|---:|
| 4 mm | Current | 45.09% | 16.22% | 0.520% | 32 | 126 / 40 / 0 |
| 4 mm | Far field | 0.0218% | 0.0218% | 0.0218% | 4 | 0 / 0 / 0 |
| 10 mm | Current | 8.81% | 0.664% | 0.0318% | 13 | 22 / 0 / 0 |
| 10 mm | Far field | 0.0190% | 0.0190% | 0.0190% | 3 | 0 / 0 / 0 |

These are the fine results with 96 straight meridian elements. Applying the same Fourier truncations to the analytical solution independently gives the same four 1% cutoffs. At M = 7 the analytical truncation alone gives 45.09% current error for the closer source. Raising M helps until spatial resolution dominates. At M = 40 the analytical truncation error for that current is 0.224%, while the GHOST error fell from 4.25% with 48 elements to 0.520% with 96. The coarser mesh never reached 1% there.

At 7.5° azimuth on the 4 mm cut the reference current is at its peak of 11.830 dB. GHOST gives 4.979 dB at M = 7 (−6.851 dB), 10.920 at M = 14 (−0.909) and 11.872 at M = 40 (+0.042). At the same angle the M = 7 scattered far field is −25.710 dB against −25.708 (−0.002 dB), 34.257 dB below its peak. Recovering the current improved 126 samples to within 3 dB and lost none. Four of 360 still missed 0.5 dB at M = 40, with maximum error 0.724 dB.

| 4 mm current, depth below peak | 0–10 dB | 10–20 | 20–30 | 30–40 | 40 or more |
|---|---:|---:|---:|---:|---:|
| M = 7 misses over 3 dB | 40/64 | 26/158 | 36/106 | 14/22 | 10/10 |
| M = 40 misses over 3 dB | 0/64 | 0/158 | 0/106 | 0/22 | 0/10 |

![Error by angular order for the two loads and two observables](modes.png)

[All levels and signed differences at 4 mm](equator_4.png) · [10 mm](equator_10.png) · [Complex samples](levels.csv) · [By depth](depth.csv) · [Every cutoff](convergence.csv)

## Analytical check

For time dependence exp(iωt), let a be the sphere radius, b the source distance from the center, p the current moment, x = ka, jℓ the spherical Bessel function and hℓ the outgoing spherical Hankel function of the second kind. Use a primed coordinate system with the polar axis pointing at the source. The incident magnetic field follows from the polar derivative in the source meridian, Hφ′ = −(p/b) ∂G/∂θ′, with G = exp(−ikR)/(4πR). Expansion of G for r < b gives a regular coefficient cℓ. Vanishing tangential E at the sphere requires the radial derivative of rHφ′ to vanish, giving the outgoing coefficient dℓ.

```
cℓ = −ik p (2ℓ+1) hℓ(kb) / (4π b)
dℓ = −cℓ [x jℓ(x)]′ / [x hℓ(x)]′
Lℓ(φ) = sin(φ) Pℓ′(cos φ)
Jφ(φ) = −Σ [cℓ jℓ(x) + dℓ hℓ(x)] Lℓ(φ)
Fφ(φ) = (η/k) Σ i^(ℓ+1) dℓ Lℓ(φ)
```

Here φ is the original equatorial azimuth. The signed sine includes the projection back to its local unit vector. The series uses degrees 1 through 136 and SciPy special functions. Changing degree 112 to 136 moved the current by at most 0.000016 dB and left the computed far field unchanged. This is a numerical check on an ideal point source and smooth sphere. No measured reference was used. The ideal angular truncation curve comes from a separate 1,024-point Fourier projection of this series. [Series checks](series_check.csv) include reconstruction error and the signed-pair test.

## Cost and scope

The 96-element calculation used one worker. Plane-wave backscatter took 15.05 s. The local two-source calculation took 38.04 s, including 37.32 s preparing operators, both loads and a 256 vs 512 angular sampling check. Both sources shared each factor. The solve and projection time after preparation increased by 0.60 s from M = 7 to 40. Preparation already covered all 81 modes at that point, so that difference excludes the cost of preparing extra orders. Peak process RSS was 298.5 MiB. The largest estimated modal condition number was 6,852.5. The maximum relative linear residual was below 1.6 × 10⁻¹⁵. Doubling the excitation sampling changed the stacked right-hand sides by less than 1.5 × 10⁻¹⁵ in relative norm.

The test demonstrates application of actual GHOST operators to a localized source and separate checks for current and radiation. It leaves open a contacting junction, a map to triangular test functions, the limit as the source reaches the surface, and coupled-vehicle accuracy. These cutoffs apply to the stated sphere and two gaps only. The discrepancy gives no evidence of a defect in GHOST's plane-wave stopping rule.

## Repeat

Use a Linux environment with the GRIM dependencies, SciPy and Matplotlib at c7edff98. From the repository root run

```bash
(cd PO_REVIEW_3/R3_ghost && python -B local.py && python -B score.py)
```

[System diagnostics](systems.csv) include timing and memory. The [48-element](signed_48.npy) and [96-element](signed_96.npy) arrays index signed m by Python indexing (0, 1, …, 40, −40, …, −1), gap (4, 10 mm), then quantity (current, far field). [Scoring and plots](score.py) can be rerun from these files alone.
