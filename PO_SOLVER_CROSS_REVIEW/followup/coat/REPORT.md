# Coatings on metal · model, data and code checks

GRIM `91c53fe8c1774ec8b623cfed70f16566618f332d`. In a separate writable copy of this folder run `sh run.sh "$GRIM_ROOT"` with an absolute checkout root and the project's Python dependencies plus mpmath. Tested with Python 3.12.14, mpmath 1.3.0 and NumPy 2.3.5, one worker. All fixtures are generated except the included GRIM example. Scripts write only scratch files and their CSVs and logs. The experiments used temporary in-memory changes to isolated functions. No application code was modified on disk.

These tests separate the electromagnetic model, the quality of the input table and implementation defects. The slab benchmark is exact for **plane-wave reflection by a planar stack**. It applies the corresponding reflection factors to the same analytic aperture integral as PO. It does not validate the complete field scattered by a finite coated object. The material constants are synthetic and isotropic. No material measurements, real multilayer designs or measured rocket signatures were used.

## C1 · A single normal-incidence impedance cannot encode a general stack

**High impact, method limitation, confirmed for the tested apertures.** See `GRIM_Backend/po/calculation/coated_skin.py` 27–39, 65–87 and `mesh_estimate.py` 1203–1228. The unmodified entry point and saved GRIM results agree with the local scalar model within 5.4 × 10⁻¹⁶ m on the aligned plates. A separate oblique-incidence model can give very different levels.

The metal-backed plates in `plates.py` are 0.317 × 0.193 m centered at the origin in xy with a +z normal, two triangles, a single bounce and no detected sharp edge. Each uses azimuths 0°, 27°, 90°, elevations 1°, 5°, 15°, 30°, 45°, 60°, 75°, 90° and integer frequencies 1–10 GHz. A normal-incidence CSV row is generated exactly at every frequency. The surface impedance is specified at the outer plane. VH vanishes by symmetry, with numerical residuals below 1.15 × 10⁻¹⁶ m. The 480 VV/HH results per material include three azimuths that share the same reflection factors but differ in the aperture transform.

| Layers from air to metal, relative ε, relative μ, thickness | VV misses / 240 | HH misses / 240 | Worst error magnitude |
|---|---:|---:|---:|
| Thin · 4−0.3i, 1, 2.54 mm | 0 | 0 | 0.21 dB |
| Double · 2.1−0.03i, 1, 4 mm then 4−0.8i, 1.4−0.25i, 5 mm | 12 | 24 | 21.76 dB |
| Twin A · ε = μ = 1.25−0.25i, 8 mm | 33 | 27 | 10.79 dB |
| Twin B · ε = μ = 2.5−0.5i, 4 mm | 0 | 12 | 5.32 dB |

At 10 GHz, 0/15 VV the two-layer reference is −57.93 dBsm, 68.87 dB below the reference peak. GRIM gives −36.17 dBsm. Every aligned-stack miss over 3 dB occurred at least 34.36 dB below the corresponding peak.

The twins have identical normal wave impedance and electrical thickness. Both yield the same normal-incidence CSV and bitwise-identical GRIM fields across the grid. At 8 GHz, 0/15 HH the planar references are −37.683 and −50.339 dBsm, 47.59 and 60.25 dB below peak. The 12.656 dB separation disappears in GRIM, which gives −45.936 dBsm for both. Changing interpolation or increasing triangle count cannot recover information missing from the input.

In `tilt.py`, the same two-layer plate has a normal 30° from +z toward azimuth 17°. The grid is azimuths 0° through 315° every 45°, elevations 35°, 50°, 65°, 80° and the same ten frequencies. Inclining the incidence plane to the radar basis mixes TE and TM. The local scalar prediction exceeds the 3 dB criterion in 9 VV, 17 HH and 139 VH of 320 per channel. The strongest of these VH misses is 36.80 dB down at 5 GHz, 315/35, −39.347 dBsm reference versus −35.433 dBsm GRIM. The unmodified result agrees with my local-impedance control within 1.16 × 10⁻¹⁶ m.

### Independent reference and prototype

I wrote `stack_reference.py` without GRIM dependencies. For time dependence exp(+iωt), cosine c of incidence from the normal and w = √(εμ − 1 + c²), a layer's normalized tangential characteristic impedances are μ/w for TE and w/ε for TM. The air values are 1/c and c. I solved simultaneously for both traveling-wave amplitudes in each layer and the reflected tangential electric amplitude, imposing continuity of tangential E and H at all interfaces and zero tangential E on the metal. With R defined relative to PEC, z at normal incidence is (1−R)/(1+R). Increasing mpmath precision from 35 to 70 decimal digits changed reflection amplitude by at most 6 × 10⁻³⁶ on these fixed binary inputs. This measures algebraic precision alone. The remaining transforms and solver use double precision.

The aperture amplitude is −ikXYc/(2π) times sinc(kX d·u) sinc(kY d·v), where sinc(x) = sin(x)/x, d points to the radar and u,v are the in-plane unit vectors. I rotate both polarization axes into the plane-wave basis and back. The prototype replaces the facet term at `mesh_estimate.py` 1228 in memory with a separate calculation using the known layers. Starting at zero impedance on the backing, transform load L to Z(L+iZ tan δ)/(Z+iL tan δ) for each successive layer, with δ = kw times thickness. This gives different oblique TE and TM surface inputs. The largest complex field discrepancy from the traveling-wave reference was 7.31 × 10⁻¹⁶ m across both fixtures, with no errors over 3 dB.

In `cost.py` the tilted fixture took median 0.107 versus 0.148 CPU seconds for field calculation and basis rotation, a 39% cost increase over local impedance. This is a tiny, noisy, shared-host test with six timings per method, warmed, in ABBA order repeated three times, setup excluded. Production evaluation would require actual layer or angular response data and consistent reflected currents, edges and round-body treatment. The patch covers single-reflection flat facets only. Synthetic layer parameters are passed independently of the CSV. Inferring either twin from its CSV would be unjustified.

## C2 · Input sampling can also distort strong returns

**High impact, input resolution limitation, confirmed.** `tools/GHOST/ghost_backend/twod/geometry.py` 158–170 linearly interpolates resistance and reactance. The `interp_*` cases in `plates.py` use the same two-layer normal data, with equally spaced CSV knots spanning 1–10 GHz. The control uses exact normal rows at every solved frequency. This isolates interpolation within GRIM's scalar model.

At 6 GHz, 0/90 HH, the four-knot table gives −1.756 versus +6.626 dBsm, an error of −8.382 dB only 4.32 dB below the control peak. Four and nine knots produce 96 and 30 errors over 3 dB of 480 samples, respectively. Worst errors for 4, 9, 17, 33, 65, 129 and 257 knots were 8.41, 10.03, 1.94, 0.443, 0.120, 0.0288 and 0.00735 dB. These counts are specific to the fixture. Prefer direct evaluation at the requested frequencies when generating a table. Test independent intermediate frequencies and report interpolation sensitivity when the underlying stack is available.

## C3 · Mixed frequency rows that specify perfect metal

**High impact, wrong numbers, confirmed.** See `mesh_estimate.py` 910–934, 1120–1129, 1197–1237, 1584–1587 and `coated_skin.py` 14–17, 57–68, 186–216. In `zero.py`, set the uniform coating's normalized impedance to 0, 0.4+0.15i, 0, 0.75−0.30i, 0 at 1, 3, 5, 7, 10 GHz respectively. Compare zero rows with the same full-band bare solve and preserve the nonzero rows from the original coated solve. This is a boundary-condition identity, with zero expected difference. It provides no independent absolute rocket RCS.

GRIM floors zero to 0.0001 normalized. With the example rocket in inches, default reflections, eight azimuths and three elevations, the three zero frequencies had six co-polar misses among 144 samples. At 10 GHz 90/0 both VV and HH were −37.227 versus −23.845 dBsm bare, a −13.382 dB error 41.51 dB below the control peak. Three VH differences over 3 dB occurred below −340 dBsm at numerical nulls. On the two-sided plate control with reversed winding duplicates and one reflection, 18 of 108 zero-row co-polar samples missed. At 1 GHz 0/0.01 VV, GRIM gave −32.311 versus −19.995 dBsm bare, 37.18 dB below peak.

The scratch patch detects exact zeros before clamping, retains the original full-band scheduling, uses metal facets and edge terms for those columns, and passes literal zero to the coated reflection and current calculations. Nonzero columns remained bitwise identical. Worst zero-column complex error was zero on the plate and 1.58 × 10⁻¹⁶ m on the rocket. No misses remained. The rocket's largest co-polar residual was 8.53 × 10⁻¹⁴ dB, largest VH residual 0.148 dB at −357 dBsm. Scope the fix to the tested uniform case until partial coatings, mixed wedge types, near-zero nonzero rows and the GHOST path have their own tests.

## Files

`plates.csv` and `tilt.csv` contain every tested level, signed error, depth below the corresponding case's sampled peak over all directions, frequencies and recorded polarizations, absolute complex error in meters and wrapped phase differences. For `interp_*` rows the reference is the exact-row local result and the last columns hold the 257-knot local result. In `plate_summary.csv` the final two error measures cover both polarizations combined. `zero.csv` gives every mixed-row comparison, including weak VH. Its control peak is shared by the bare zero columns and the unchanged nonzero columns. All angles are mesh azimuth/elevation in degrees. All thresholds use strict greater-than and the log-power floor is 10⁻¹⁰⁰.
