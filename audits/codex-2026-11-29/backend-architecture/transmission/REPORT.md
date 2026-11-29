# Independent dielectric transmission solver

A method of fundamental solutions reproduced the complex monostatic fields of a translated lossy dielectric cylinder for both polarizations to within 1.3e−13 at 4 and 12 GHz. Applying the same representation to the submitted straight edges of a dielectric polygon exposed a failure. Increasing the source count or changing the source contour can produce nearly unchanged far fields while the interface flux differs by several percent. The offset-source solver warrants use as an independent analytic-geometry check. These tests do not establish a replacement for GHOST’s general dielectric formulation.

## The new discretization

Each exterior scattered field is a weighted sum of outgoing cylindrical waves whose fictitious sources are inside the obstacle. Each interior field is a sum of cylindrical waves with sources outside the obstacle. In each physical region, the basis functions satisfy the corresponding Helmholtz equation exactly. The unknown coefficients enforce continuity of the total field and of its weighted outward normal derivative. The interior derivative has weight 1/εr for TE and 1/μr for TM. The implementation evaluates Hankel functions at distinct points, avoiding singular panel integration. It uses a column-normalized, oversampled complex least-squares solve with SVD cutoff 1e−13. It still creates rectangular dense matrices and pays for the full SVD.

The wavelength convention is exp(+iωt) with outgoing H₀⁽²⁾. For a direction d pointing toward the source/observer, the plane wave is exp(+ik d·x). The public bare field from exterior source weights a and positions s is B = −4i Σ a exp(+ik d·s). A translation c of the entire body multiplies the monostatic field by exp(+2ik d·c). The independent exact reference solves the two radial boundary equations for each Fourier harmonic using Bessel functions and Hankel functions and sums them for backscatter. Its complex phase changes with all 180 directions on the off-center cylinder. No phase, normalization or angular shift was fitted. Two independent series truncations and the existing GHOST analytical dielectric-cylinder scattering width also agreed.

All cases used εr = 3.10 − 0.35i, μr = 1.25 − 0.05i, meters, free space, both polarizations and 180 monostatic directions at 2° increments. The cylinder radius was 43 mm and its center was (+13, −9) mm. The 12-sided asymmetric specimen used the same material and center. The separate asymmetric 256-sided specimen used a different radial profile and center. Radial source placements on both polygons passed point-in-polygon tests for every tested radius and source count. Solves used one CPU thread.

## Evidence

Field error is max over angles of |Bcomputed − Bref| / max over angles of |Bref| per polarization. Flux error is the maximum absolute mismatch in the two weighted outward derivatives after division by the free-space wavenumber. It is in units of incident plane wave amplitude, which is one. Field and flux continuity were checked on separate, denser sets of boundary points. A small far-field discrepancy alone supplies limited information about the interface traces.

| Case | Sources per region | Radial offset | TE field error | TM field error | Worst held-out flux jump, TE / TM |
|---|---:|---:|---:|---:|---:|
| Exact cylinder, 4 GHz | 48 | 30% | 1.6e−10 | 1.1e−9 | 1.0e−5 / 1.7e−5 |
| Exact cylinder, 4 GHz | 96 | 30% | 1.8e−14 | 2.4e−14 | 3.2e−11 / 5.3e−11 |
| Exact cylinder, 12 GHz | 24 | 30% | 0.92 | 0.70 | 0.96 / 1.05 |
| Exact cylinder, 12 GHz | 96 | 30% | 1.3e−13 | 1.0e−13 | 5.5e−10 / 7.7e−10 |
| Literal 12-gon, 4 GHz | 96 | 12% | 1.38e−2 | 1.37e−3 | 0.244 / 0.040 |
| Literal 12-gon, 4 GHz | 144 | 12% | 7.12e−3 | 6.93e−4 | 0.181 / 0.038 |
| Literal 256-gon, 2.65 GHz | 96 | 12% | 7.25e−4 | 8.05e−5 | 0.050 / 0.011 |
| Literal 256-gon, 2.65 GHz | 144 | 24% | 7.25e−4 | 7.94e−5 | 0.050 / 0.011 |

On the cylinder, the two offsets yielded different conditioning even when the fields were accurate. At 4 GHz and 96 sources per region, 12% offsets gave normalized-matrix condition numbers of 4.2e3 and 6.7e3 for TE and TM respectively. Moving the sources to 30% raised these figures to 2.0e8 and 3.8e8 and improved the far fields. Conversely, the 12 GHz 24-source matrices had moderate condition numbers at both offsets and produced inaccurate fields. These numbers describe the source representation. GHOST's Galerkin conditioning gate concerns a different matrix and has not been qualified for this representation.

The 12-gon references used actual GHOST P1 meshes of 54, 102, 198 and 390 panels. The finest two differed by 9.03e−5 TE and 6.47e−5 TM. On the 256-gon, the P1 references used 256, 512 and 1,024 panels with identical literal interfaces and materials. The finest two differed by 1.91e−6 TE and 6.63e−7 TM. All seven GHOST solves passed their existing strict quality gates. The comparison is against refined numerical reference solutions on the polygons, without a rigorous reference error bound. Every edge of the 256-gon was sampled at two solve points and six separate validation points, down to 0.7% of an edge from each vertex. All four combinations of 96/144 sources and 12%/24% offsets gave closely similar fields on that geometry while deviating from the refined reference.

We also tested a simple corner treatment on the 12-gon. It added a pair of fictitious-source clusters on the inward/outward vertex bisectors and used cosine-graded collocation points. Each cluster had 3, 6 or 9 geometrically spaced distances. The first three distances improved results over that experiment's 48-source-per-region control. Increasing to nine distances produced a worst flux mismatch of 34.8 TE and 4.77 TM in incident-wave units on a disjoint corner-graded set. Every source was verified to lie outside the physical region it represented. This rejects this specific placement rule. A specially designed corner basis or a weak interface treatment would be a different investigation.

## Cost and applicability

The circle cases demonstrate a route to high accuracy for a smooth, homogeneous transmission boundary with both channels. On literal polygons the best tested basic method was still less accurate than successive GHOST refinements. The archive records timings for every solve, but there was no matched-accuracy end-to-end speed or peak-RAM comparison. The MFS prototypes include independent dense boundary checking and SVD. Their per-case timings and errors depend on the source geometry, collocation and tolerance. No benefit has been shown for an arbitrary user's geometry, a coated body, interacting inclusions, narrow gaps, open segments, PEC/dielectric junctions or three-dimensional data. The cylinder admits a known series solution, and the exercise supplies an independent reference without requiring a general-purpose release backend.

## Reproduction

Use the unmodified GHOST checkout at 0ebf02758a37f65237cc5fbadea7dda5f31b1892 with NumPy and SciPy. Commands run from this report directory. Each runner creates a new output folder.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python experiment.py /path/to/20261028_GRIM rerun/results
python corner_case.py rerun/results/fields.npz rerun/corner-results
python fine_polygon.py /path/to/20261028_GRIM rerun/fine-results
python verify.py rerun
```

The three results directories contain the raw complex angle arrays and per-case errors. The polygon reference folders also contain the literal inputs and public .grim exports. The saved evidence passes verify.py for all 60 MFS field comparisons. The results/ circle and polygon runs, corner-results/ corner-cluster runs, and fine-results/ fixed-edge runs each have their own raw JSON. Source placement, projection, SVD cutoff, units, material and checks are in the accompanying scripts. Timing and coverage are limited to this one host and these three shapes.
