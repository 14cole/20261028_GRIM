# R1 · Validate the electric field inside all four sectors

**The four-sector observation operator reproduced direct evaluation at 340 physical points within 3.66 × 10⁻¹⁵ relative error for total fields and 2.62 × 10⁻¹⁴ for source fields alone, and its split-sphere error fell by about four with each mesh doubling.**

[Observation maps](probe18.py) · [Physical integrals](probe18.cpp) · [Numerical replay](check.py) · [Timing](timing.csv)

Run `bash PO_REVIEW_18/R1/run.sh` on the review checkout. Audit the stored arrays with `python -B PO_REVIEW_18/R1/check.py`. Codex built these analytical, quadrature and algebraic controls outside GRIM. These tests evaluate complex interior electric fields for prescribed currents. No far-field dBsm level or 3 dB pass count belongs to a source integral or an artificial system. The later vehicle tests evaluate the exterior return.

![Interior tests by refinement, harmonic and quarter-turn sector](checks.png)

## What the fit sees

The [earlier diagnostic](../../PO_REVIEW_17/R4) used just the invariant sector. The new observation operator retains all four. Within each sector the physical residual for band current I is

    E = b + H I
    b = incident − Σ F Q A⁻¹ v
    H = −B − Σ (F P − F Q A⁻¹ C).

B is the band source integral after transformation to the sector. For each signed harmonic m in that sector, F maps the two full end currents to observation points. Q lifts free end coordinates, A is the reduced end matrix, v is its incident drive including angular phase, and C includes the coupling from the band and the seam traces. P inserts the prescribed seam fluxes into the end coordinates. The end current is Q A⁻¹(v − C I) + P I. Both contributions enter with the minus sign for the total electric field in the normalized current convention.

Each probe measures all three Cartesian components. The operator accepts 85 representative points. The first 48 body sites provide 192 physical fitting locations after rotation. Another 31 body and six fin sites give 124 body and 24 fin checks. The sector amplitudes at the representatives are in fixed Cartesian axes. At a site rotated by q quarter turns, multiply sector j by exp(i j q π/2) and rotate the vector as well. This recovers all 340 sites. The sum of squared norms in the four sectors equals the mean squared norm over the four physical copies.

The angular convention is exp(i m φ). Sector j contains orders with m modulo four equal to j, from −40 through +40. The negative-order reduced matrix is the ordinary transpose of the positive one. The lift must also change at m = ±1, where the axis tie has an imaginary coefficient. Each call checks the required lift against a separate request for the signed transform. The end solve uses ordinary transposition to act on all observation rows at once. A direct forward substitution with seeded complex currents checks the resulting action for every signed order.

## A split sphere with exact fields

[Sphere test](sphere.py) · [All 36 comparisons](sphere.csv) · [Signed Cartesian components](sphere_fields.csv.gz) · [Source arrays](sphere.npz)

At 10 GHz split a sphere of radius a = 101.6 mm at polar angles 60° and 120°. Use a triangular belt and two round caps. For n intervals from pole to pole use 2n equally spaced azimuths. The belt has 4n²/3 triangles. Each cap has n/3 meridian intervals. Compare at nine interior points including one on the axis.

Use a surface current equal to the angular gradient of a scalar harmonic crossed with the outward normal. For m = −4 through 4 use sin(θ)^|m| exp(i m φ), with cos(θ) for m = 0. These currents have zero surface divergence. The triangle fluxes follow from signed differences of the stream function at the two edge vertices. Project the shared seam fluxes onto each cap using the same uniform-edge interpolation as the trial. Each Cartesian component of the exact current is a spherical harmonic of degree ℓ = max(1, |m|). For G = exp(−ikr)/(4πr), its exact interior source field equals that angular component multiplied by −i k a² hℓ⁽²⁾(ka) jℓ(kr), where r is the observation radius.

|Meridian intervals|Belt triangles|Maximum relative error across nine modes|
|---:|---:|---:|
|24|768|6.3113%|
|48|3,072|1.5957%|
|96|12,288|0.4001%|
|192|49,152|0.1001%|

Each relative error divides the complex norm over sites and components by the corresponding exact norm. On the finest grid omitting the belt left at least 63.29% error. Omitting one cap left at least 35.11%. The discretization error here includes piecewise approximation of the surface, currents and traces. This test does not bound errors on the finned vehicles.

## Independent Cartesian integration on actual basis functions

[Direct integration](validate_rows.py) · [Triangle supports](triangles.csv) · [End supports](supports.csv) · [Signed harmonics](harmonics.csv) · [Complex comparisons](row_tests.npz)

The production test path evaluates the integral of G J + (∇G) divₛ(J)/k² with the gradient at the observation point. On triangles use product Gauss orders eight and 26, with the latter inside four enclosing radii from the triangle centroid. The end integrals use seven Gauss points per meridian segment and 256 ring samples with cosine moments. For the control, integrate the Cartesian dyadic Green tensor directly against J. Use order 36 with a different triangle parametrization, or ten points per segment on full, offset 512-point rings. Restrict the comparison to basis supports with no free boundary flux. The split-sphere test covers the seam terms separately.

Use ten sites on the original [drawing A](../../PO_REVIEW_16/R1/method.md) at 10 GHz, including body and fin locations. Its band has 13,104 triangles and the two round ends have 733 intervals. These are sampled supports. The reference is a second quadrature method.

|Basis supports|Count|Maximum relative discrepancy per support|
|---|---:|---:|
|Wall edge|5|3.35 × 10⁻¹⁵|
|Wall–fin junction|6|5.32 × 10⁻¹⁵|
|Fin edge|6|9.98 × 10⁻¹⁵|
|Round end, both vector components|12|2.04 × 10⁻¹³|

When grouping the end tests by signed order instead, the maximum relative discrepancy was 3.91 × 10⁻¹¹ at m = +40. The absolute norm of that difference was 5.84 × 10⁻¹⁸ against a direct norm of 1.49 × 10⁻⁷.

## Direct quarter turns and elimination

[Artificial system](validate_sectors.py) · [Plane waves](incident.csv) · [Physical copies](sectors.csv) · [Each signed order](adjoint.csv) · [Deliberate perturbations](controls.csv) · [Complex data](sectors.npz)

At 9.9999, 10 and 10.0001 GHz compare the projected plane wave to a second calculation with fixed illumination and actual rotated sites. Use 0° through 85° in 5° azimuth steps and the other three quadrants by rotation, from +x toward +y. Elevations are −60°, 0° and +60° from the waterline, VV and HH. The maximum relative discrepancy across the three frequencies was 3.74 × 10⁻¹⁵.

At 10 GHz a separate test uses four copies of one triangle and two artificial ends with four and five nodes. Seeded complex coupling matrices and nine incident columns exercise all signed modes, the axis ties and both seam signs. Compare the observation operator with direct end solves, explicit 20-point integration of each seam arc and source evaluation on every rotated point. Use the Fourier transform of the four physical copies after rotating the Cartesian components back to common axes. The largest per-order substitution discrepancy was 6.93 × 10⁻¹⁶. The largest total and source-only discrepancies across sectors were 3.66 × 10⁻¹⁵ and 2.62 × 10⁻¹⁴. Dropping the seam terms changed the total by 0.752%. Using the positive pole tie at order −1 changed it by 0.116%. These magnitudes apply only to the artificial drives.

## Cost and scope

The three individual tests took 3.82, 1.88 and 0.49 CPU seconds on one thread, with 8.77, 8.08 and 7.50 seconds elapsed. The largest test process reached 125.3 MiB. CPU times exclude child compiler processes. Timers include physical integration and end before file writing and plotting. These costs cover the validation cases only. On a vehicle the operator stores four 255 × 4,938 complex band maps and temporarily uses 81 × 255 × 1,470 complex end coefficients. The two arrays total about 566 MB. The vehicle runs record their own time and memory.

The tests support using all sectors to evaluate physical fields at interior points. They leave open how a fit changes exterior levels, how stable those results are across frequency and whether the selected locations generalize.
