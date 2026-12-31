# B2 follow-up · the 226 misses

**A mesh-dependent false interior resonance dominated the error at 1.5 GHz.** The original angular cut reproduces to better than 0.000001 dB. With the coating, geometry, basis and quadrature unchanged, adding interior electric-field equations took the worst error against Mie from 8.752 to 0.042 dB. The sharp disk and a real scattering peak remain counterexamples to a blanket accuracy claim.

![Frequency response and pole migration](data/deep/diagnosis.png)

## How to repeat

From the repository root, run `sh review-full-wave/run.sh B2deep`. It recomputes the principal sphere, spheroid, disk and zero-loss cuts, extracts the near-null mode, then redraws and verifies the results using the saved controls and GHOST references. Run `sh review-full-wave/run.sh B2all` for the full set including pole extraction, independent QR, frequency, quadrature, fixed-surface refinement and auxiliary impedance controls. The largest system has 8,640 complex unknowns. See [environment and conventions](README.md). No GRIM files are modified.

I wrote the three-dimensional RWG experiment, field probes, Mie series and comparison drivers outside GRIM. The independent body-of-revolution solver is GHOST **in GRIM** at ababc8cf5. To regenerate the new GHOST results, move the ball, prolate and disk TXT files in data/deep aside before running. The earlier material cases use refs.py and data/ref_*.csv. The disk adapter uses GHOST's positive-time convention, conjugating impedance and mapping its meridional VV to horizontal polarization in this coordinate frame. The same mapping applies to the round cases in ghost_check.py.

The original sphere has radius 87.939121 mm (0.44 wavelength at 1.5 GHz), 720 triangles, 1,080 edges and 2,160 unknowns. The physical impedance is 0.01 + 188.365156834i ohms with exp(−iωt), held fixed across frequency. The sweep changes electrical size, keeping the physical radius constant. All cuts use azimuths 0–180° by 1°, elevation 0°, HH and VV. A miss exceeds 3 dB in absolute value. Weak means over 20 dB below the maximum reference on the cut across both polarizations. No looks were dropped.

## Why the mesh matters

The continuous equations impose the physical impedance outside and its oppositely signed counterpart inside. At positive resistance the homogeneous interior problem has no real-frequency lossless eigenmode. A discrete pole close to the operating point can still amplify error. The following observations distinguish it from a real exterior peak.

1. **Mode.** At 13° VV, inverse iteration on the discrete matrix found a near-null vector with 0.9733 squared normalized overlap with the excited current coefficients. The starting vector was that current. This is a basis-dependent diagnostic, not a fraction of radiated power. Direct off-surface integration and spherical harmonic projection placed 99.999% of the resolved radial-field squared norm at 0.82 radius in the magnetic component of degree 5, indicating transverse electric (TE) order 5. The combined E and impedance-scaled H RMS of the same source was 7.48 times greater at 0.82 radius than at 1.18. See mode.txt and modes.csv in [data/deep](data/deep).
2. **Pole location.** At fixed frequency let z = Zs/η. Multiplying the magnetic block rows by z gives a linear matrix pencil P(z). Subspace iteration on the inverse shifted pencil finds its nearby poles. These are complex diagnostic impedances, never settings used for the physical cuts. Retain only relative pencil residuals below 10⁻⁸. The interior TE condition is j₅ + i z d₅ = 0, where d₅ = j₅′ + j₅/x and x = ka. Its exact pole is +193.326768i ohms. The corresponding outgoing condition h₅ − i z (h₅′ + h₅/x) = 0 gives −2.10435 + 260.77280i ohms, far away. In the original mesh the closest group lies at −0.04256 + 188.45565i ohms, only 0.105 ohm from the actual input.
3. **Convergence.** The 11 resolved modes match the 2ℓ+1 degeneracy. Their mean imaginary parts on 500, 720, 980 and 1,280 triangles were 185.251, 188.201, 189.814 and 190.775 ohms. The mean real parts approach zero. At 720 triangles the group splits into 5, 3 and 3. Refining integration moved the closest group to −0.04278 + 188.45223i. It did not eliminate the effect.
4. **Fixed geometry.** Subdividing the 720 flat triangles into 2,880 coplanar children without projecting any vertex back onto the sphere gave 0/362 misses and 0.051 dB worst error with the original equations. Increasing only the far quadrature from three to seven points left 226 misses. Also subdividing both near integrations into four subtriangles left 224. The spatial approximation of current and operator sets the pole location. Faceting or far quadrature alone cannot account for this result.
5. **Frequency.** The ideal lossless interior TE5 frequency at the stated reactance is 1,468.662 MHz. This is distinct from the discrete excursion near 1,500 MHz. Mie changes smoothly there. At 1,438.670 MHz the exterior TE6 reactance condition instead gives a real, narrow scattering feature. The test uses a zero of the outgoing denominator's imaginary part in the lossless limit, not a fitted peak center. At this control point Mie gives −3.387 dBsm and all 362 looks still miss after the correction.

## Remedy tested without changing either impedance

Let A X = B be the **original** two-current system with all plane waves as columns. Let P X be minus the scattered electric field at interior points and Q the incident electric field there. The exact total interior field vanishes. For this completely coated test, minimize

```
||A X − B||²_F + w² ||P X − Q||²_F,    w = α ||A||_F / ||P||_F
```

The reported trial uses α = 0.01 in the existing wavelength and impedance normalization. It is a tested weight, not a universal setting. P has 120 rows for 40 approximately uniform directions at radius 0.70a, using all three Cartesian components. The spheroid uses the same points stretched with the body. The disk uses an interior grid in its midplane. The held-out measurements in probes.csv use four other positions and both fields at 13° VV. On the sphere their relative combined residual fell from 8.261 to 0.0529. The different four positions used in mode.py give the separate trace-variant diagnostics in mode.txt.

For invertible A the change of variables Y = A X yields

```
V = P A⁻¹
D = (V Vᴴ + I/w²)⁻¹ (V B − Q)
X = A⁻¹ (B − Vᴴ D)
```

Use solves, never form the inverse. Each frequency needs 120 extra transposed right-hand sides with the existing LU and one 120-dimensional positive definite solve shared across looks. V requires 120 times the unknown count in complex entries. A QR solve of the augmented system at 13° VV agreed to 5.4 × 10⁻¹³ in relative current norm. This shortcut assumes a usable factorization of A. For an actual rank deficiency use a rank-revealing augmented solve. See probes.py for the field rows and probe_test.py for the shortcut and QR cross-check.

![Level and signed difference by azimuth](data/deep/comparison.png)

|Case|Original misses|With interior points|Worst corrected error|Reference sensitivity|
|---|---:|---:|---:|---:|
|Sphere, Mie|226/362|0/362|0.042 dB|<0.000001 dB|
|Sphere, GHOST|226/362|0/362|0.041 dB|0.0022 dB|
|Zero resistance, same reactance, Mie|245/362|0/362|0.042 dB|<0.000001 dB|
|Prolate, axial radius 1.15 times equatorial, GHOST|0/362|0/362|0.372 dB|0.0030 dB|
|Sharp disk, GHOST|207/362|216/362|12.547 dB|0.580 dB|

Mie sensitivity compares truncation orders 36 and 52. GHOST sensitivity is the maximum change from 48 to 72 meridian segments on the sphere and spheroid, or from 2× to 3× mesh reference frequency on the disk. These are numerical changes, not guaranteed bounds. The disk radius is 0.58 wavelength, thickness 0.18 and maximum side 0.165. It has 73 weak looks. Misses among those went from 73 to 67, while misses across the 358 looks where GHOST changed at most 0.5 dB went from 203 to 212. Neither smooth case had weak looks. This correction is specific to interior contamination and does not resolve the disk.

A single center point missed the degree-5 mode and left 226 misses. Twelve off-center points left zero with 0.071 dB maximum error. The 40-point test with single-precision LU and double-precision correction products also passed. These counts are for the tested scale and locations. They give no general number of points for a different body.

## Other controls and files

The [data directory](data/deep) includes every look in probe_cuts.csv, coverage.csv, fixed.csv and control.csv. probe_sweep.csv covers 15 samples between 1,490 and 1,510 MHz plus two controls. The 15 cuts had zero misses in 5,430 looks, with worst absolute error 0.148 dB. They are discrete samples. probe_test.txt records the QR agreement. The original per-look baseline is in ../B2sphere.csv relative to that directory.

As a separate control, traces.py varies only the *auxiliary* impedance. With J = n×Δh, M = −n×ΔE, h = ηH, z the normalized exterior impedance and q the normalized interior impedance, the average traces are

```
Eav = z q J/(z+q) + (z−q) n×M/[2(z+q)]
hav = M/(z+q) + (z−q) n×J/[2(z+q)]
```

These follow from E⁺ = z n×h⁺ and E⁻ = −q n×h⁻. Equal q and z recover the starting equations. The controls in cuts.csv, neutral.csv, loss.csv and summary.csv use q = z (equal), z + 0.1 (aux), z − 0.1i (phase), 0 (PEC interior), 1 (unit) or z + 0.01 (small). The PEC interior cleared this sphere but has its own cavity frequencies. The phase change introduced 16 misses on the prolate. The damped auxiliary trace cleared the sphere, yet the reconstructed auxiliary power was as much as 1.13% of extinction on the sphere and 26.6% on the sharp disk. power.csv reports these diagnostics from the trace equations, not measured absorption. This is why the principal comparison keeps the original traces and tests interior equations separately.
