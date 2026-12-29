# Can fixed geometry produce fixed answers?

**GRIM 91c53fe8c1774ec8b623cfed70f16566618f332d.** Scratch methods on closed, uncoated, conducting meshes. All options presented to the user remain fixed. These experiments change internal numerical coordinates, subdivision handling and the representation of the incident polarization. They do not add a rotation control. No GRIM sources were edited.

## Finding I1 · Rigid motions, reordered input and two subdivision patterns

**High, confirmed numerical sensitivity.** The example rocket gave 66 differences over 3 dB under a 33° turn with the radar and 21 under translation, among 378 channel samples. Both became zero with the prototype. The same happened with two distinct planar split patterns. The method also changed 11 untransformed outputs by over 3 dB against the original solver. It therefore needs reference testing as a change to numerical behavior.

The expected free-space monostatic complex field under a proper rigid transformation is the original field multiplied by exp(2ik d·c), with d the transformed look and c the translation. The incident and scattered phases contribute equally. The radar basis also follows the rotation. Magnitude is unchanged. Reordering and retessellating flat triangles without changing any boundary should have exactly zero effect. These identities are independent of the approximation used for the surface current. Equality against them proves repeatability, without identifying the true field.

Source locations under `GRIM_Backend` are `geometry/orientation.py` 13–32, `po/calculation/mesh_estimate.py` 429–446, 574–641, 644–659, 746–765, 1011–1034, 1080–1101, 1145–1184 and 1619–1622. The largest coordinate span controls tolerances and sampling. Longest-side subdivision has floating-point ties. Visibility groups use an axis-aligned cell and one input representative. The first mesh produced 24,472 pieces, 19,847 traced points and 14,432 starting tubes. Rotating it by 33° yielded 49,624, 19,618 and 22,944, respectively. Its translation changed those numbers to 24,576, 19,666 and 14,408. The intrinsic calculation consistently used 24,576, 19,948 and 14,408. This identifies changes to the discrete problem. It does not isolate a unique faulty ray.

### Reproduce

On Linux use the pinned dependencies with NumPy, SciPy and one BLAS thread. From a writable copy of this directory outside GRIM, run the following.

```bash
bash run.sh "$GRIM_ROOT"
```

Alternatively run `python summarize.py` using the supplied NPZ and reference NPY files to rebuild the principal CSVs without GRIM. The harness uses the real MeshShape, MeshBody, visibility, edges, maximum reflection limit and field routines, followed by the radar basis conversion. This excludes file publication, GUI, coatings and GHOST replacement. The original, turned, translated and subdivided horizontal-plane tests use the normal radar basis. The arbitrary-axis compound case rotates the two electric-field unit vectors explicitly, as preserving polarization requires.

- `rocket` reads the provided `GRIM_Backend/po/example/rocket.exo` in inches and converts to meters. Azimuths 0, 3, 12, 30, 45, 60, 81, 89, 90, 144, 222, 265, 270 and 310°, elevations 0, 20 and 60°, frequencies 1, 5 and 10 GHz.
- `four` is the independent 608-triangle four-fin calibration body in `fixture.py`. Its 18 azimuths and four elevations are A and E in that file. Frequencies 1 and 3 GHz. The full-wave references are from the original Codex investigation, computed before this prototype, with the top two refinement levels for each frequency. The 0.5 dB screen is a check of successive field-level changes and cannot bound all reference error.
- `experiments.py` generates the 33° turn about mesh z, the (1, 2, 3) m translation, random face permutation with seed 2, midpoint quartering and a three-triangle planar fan per face with seed 1729. Every seventh fan has barycentric weights 0.2, 0.79999 and 0.00001. The compound case quarters, shuffles with seed 4, rotates 47° about (2, 7, 11) and translates by (0.37, −1.35, 2.28) m. The additional diagonal flip uses `diagonal.py`.

### Method

`intrinsic.py` first checks closed edge incidence. It recognizes one level of complete, disjoint midpoint subdivision by matching the three opposing corners across each candidate central triangle. It also recognizes a full covering of degree-three interior planar vertices with area-preserving fans. Unresolved coverings are left in place. These recoveries are specific to the tested patterns.

The method uses exact polynomial surface quadrature for a centroid and covariance, the principal longitudinal direction, a sign from axial extents and roll candidates at the farthest radial vertices. It computes each possible triangle representation on a grid with step 2 raised to floor(log₂ of longitudinal RMS length in meters) minus 31, measured in meters. It rejects vertex collisions or zero-area faces. A deterministic comparison chooses the same sorted coordinates and connectivity. The original solver repairs closed winding. When multiple internal frames give identical discrete geometry, it chooses a representative per look using the transformed propagation and polarization vectors. It rounds direction components at 11 decimal places, orthonormalizes the basis, applies the two-sided Jones transformation, then restores the exact free-space translation phase. The user still specifies the original mesh-frame look.

This is a numerical prototype for closed PEC bodies with a distinct principal axis. Treat quantization, near-degenerate moments, frame ties, material seams, very thin details and nonconforming edges as explicit risks. The characteristic scale and quantization thresholds must be checked against the smallest preserved gap. Do not apply the face merging to a multi-material or open mesh. Do not assume independent repeated field solves have been demonstrated for every shape. `check.log` and `control.log` additionally check only the transformation inputs on the forward-pocket and wing fixtures. Across 32 random proper rotations, translations and shuffles of four bodies the transformed meshes matched. The change in total area from quantization on the rocket was −1.10 × 10⁻¹⁰ m² out of 0.900223 m². A deliberate 0.1 mm vertex displacement survived. A missing face and ambiguous cube axis were rejected.

### Measured results

Counts above 3 dB out of 378 samples on the example include all VH and null-level rows. CPU seconds include geometry prep, fields and basis conversion for one sweep with one worker. These are individual trials on a loaded four-CPU host. A slower or faster trial is not an isolated throughput benchmark.

| Example change | Original VV / HH / VH | Prototype VV / HH / VH | Original / prototype CPU s |
|---|---:|---:|---:|
| Unmodified | — | — | 6.93 / 8.98 |
| Turn 33° | 9 / 7 / 50 | 0 / 0 / 0 | 5.62 / 8.88 |
| Translate | 1 / 2 / 18 | 0 / 0 / 0 | 3.94 / 7.57 |
| Permute | 0 / 0 / 6 | 0 / 0 / 0 | 5.64 / 7.18 |
| Midpoint quarters | 17 / 9 / 63 | 0 / 0 / 0 | 10.41 / 6.71 |
| Irregular fans | 22 / 13 / 64 | 0 / 0 / 0 | 21.23 / 7.38 |
| Compound | 15 / 7 / 59 | 0 / 0 / 0 | 16.24 / 8.62 |

The largest corrected complex residual for these six transformations was 1.30 × 10⁻¹³ m, worst dB change below 1.5 × 10⁻¹⁴ dB. The unmodified input shifted more than 3 dB at one VV, one HH and nine VH values versus GRIM's unmodified answer. At 10 GHz, 89/60 HH this was −34.35 → −29.51 dBsm, a +4.84 dB change at a baseline depth of 52.02 dB. At 265/60 VV it was −35.74 → −39.19 dBsm, −3.45 dB at a depth of 53.40 dB. The baseline irregular fan at 5 GHz, 60/0 VV changed −57.26 → −37.13 dBsm, +20.14 dB from a level 74.93 dB below peak.

On the four-fin model, the original and prototype both missed **92/144 co-polar levels at 1 GHz and 60/136 at 3 GHz** against the screened EFIE data. The 3 GHz co-polar 90th percentile absolute error changed only from 10.85 to 10.83 dB. The largest co-polar change on this original shape was 0.33 dB. Reproducibility alone cannot restore omitted physics.

The four-fin deformation controls confirmed zero prototype changes above 3 dB in 432 samples for each of the six transformations. Original total counts above 3 dB in the same order as the table were 17, 12, 2, 46, 74 and 52. Most were VH nulls. Frequency and polarization detail is in `looks.csv`.

## Finding I2 · A different diagonal defeats simple subdivision recovery

**High, confirmed counterexample.** In `diagonal.py` I changed the internal diagonals of 1,082 disjoint coplanar convex triangle pairs on the supplied rocket and 264 on the four-fin model. I kept the same vertices, winding, closed edge incidence and area. The original rocket result moved by over 3 dB on 52 of 378 channels. At 10 GHz, 270/60 VV the reference run gave −36.84 dBsm, 54.51 dB below peak, and the flipped mesh gave −30.21 dBsm. The first prototype still changed 54 channels including nine co-polar. At 265/60 VV it shifted +8.12 dB from −39.19 dBsm, 56.87 dB below peak, to −31.07. The four-fin body had 13 original and 20 prototype changes, all VH.

I added an experimental second pass in `planar.py`. It groups planar connected patches, triangulates the projected vertices deterministically and filters exterior triangles by parity. It accepts a replacement only after checking identical boundary edges, vertex set and triangle count. It leaves uncertain patches alone. On the four-fin diagonal test, the second pass reduced all differences to 1.43 × 10⁻¹⁴ dB or less. On the unmodified body it changed 39 VH samples by over 3 dB. Against independent full-wave results the 1 GHz co-polar miss count changed to 90/144 and the 3 GHz count to 61/136. Replacing planar triangulation is therefore a repeatability intervention that can move the prediction in either direction.

The second pass was only a partial fix on the supplied rocket. It reduced diagonal failures to 38 total, eight co-polar, but increased the worst co-polar change to 13.12 dB at 10 GHz, 265/60 VV, −44.49 → −31.37 dBsm from 62.16 dB below peak. The two stencils still had 24,576 versus 24,744 pieces. The planar original and flipped runs took 12.30 and 11.26 CPU s. **Do not promote this method unchanged.** A constrained triangulation with complete boundary and hole preservation and per-material identity should be tested next. A reduction in the failure count cannot establish a safe geometry transformation.

## Finding I3 · Choosing one symmetry frame can cause jumps

**Confirmed prototype limitation.** `seam.py` sampled the two sides of a tie in the intrinsic frame choice at six aspect angles. The probe deliberately includes negative elevation and never alters the application's angle definitions. The original rocket solution changed by at most 0.000339 dB at ±0.00001° and 0.00000034 dB at ±0.00000001° around this boundary. Choosing one frame abruptly changed the worst difference to 0.511 dB at both separations, at about 89.449/−29.995 HH, 10 GHz. The two tiny-offset levels were −41.97 and −41.46 dBsm, about 59.44 and 58.93 dB below peak. The four-fin case jumped 0.315 dB. Neither test exceeded 3 dB.

`blend.py` instead solves redundant frames at the **same physical look** within 0.001 of the minimum dimensionless first direction component, transforms the fields back to the common radar basis, then combines the complex fields with normalized raised-cosine weights. This is a numerical continuity experiment without calibration of the 0.001 width. It doubled the field evaluations from 24 to 48 on each of these deliberately difficult sets. The largest rocket variation shrank to 0.0009035 dB and 0.00000089 dB at the two respective separations. Cost was 10.39 CPU s for setup and 48 evaluations. The test did not verify arbitrary symmetry classes, materials or the two-way coupling of multiple solids.

The corresponding worst four-fin differences after blending were 0.000141 and 0.000000139 dB, with 5.56 CPU s for setup and 48 evaluations. See `seam.csv`, `blend.csv`, `seam_summary.csv` and `blend.log` for channels, actual angle pairs and measured cost.

## Reading the files

- `looks.csv` lists all 15,066 rows, including symmetry nulls. `raw` is the pinned field path. `new` is the intrinsic representation. `planar` adds the experimental flat-patch pass. A is the unaltered input with the same method, B is the named transformation. For `baseline_shift`, A is GRIM and B is the unaltered input under the prototype. For EFIE rows A is the independent reference and B the current method. Angles denote the reference pose. Add 33° for `turned`. In `compound`, transform the look and electric-field pair through the matrix in `variant`. Both depth columns use their own peak over the comparison grid. An EFIE comparison spans one frequency. Other tests span the full frequency group. The dB floor follows 10 log₁₀(4π|F|² + 10⁻¹⁰⁰). Extremely large dB discrepancies at numerical zeros should be judged by the absolute complex difference in meters.
- `summary.csv` includes both individual frequencies and their aggregate. The EFIE comparisons are already single-frequency, so their aggregate rows duplicate those entries. Only those comparisons use a reference convergence screen. `timing.csv` lists process CPU times, high-water process memory including previous solves and geometry counts.
- All run timings use one worker. Multiple independent study processes shared the host, so do not rely on small timing differences. The geometric experiment saves no new model files to the repository.
