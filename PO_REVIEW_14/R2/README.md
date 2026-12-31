# R2 · Does the surface or the current representation drive the diagonal sensitivity?

**At 10 GHz on drawing A, changing the fin current basis shifts 180 of 432 levels by over 3 dB on each fixed surface, while changing the surface alone shifts every level by less than 0.145 dB.**

[Fixed-surface and fixed-basis plots](effects.png) · [Old and new integration](integration.png) · [Enlarged current space](expanded.png) · [Original surface vs F871](whole_T.png) · [Reversed surface vs F871](whole_F.png)

Use `bash PO_REVIEW_14/R2/run.sh` from the review checkout for the two full assemblies. For the saved results run `python -B PO_REVIEW_14/R2/check.py`. [T fields and root fluxes](A_T.npz) · [F fields and root fluxes](A_F.npz) · [Every paired change](comparisons.csv.gz) · [Whole levels against F871](levels.csv.gz)

## What changes the return

**TT → TF** changes only the current space on surface T. At 65°/−60° HH, the level moves from −18.108 to −37.158 dBsm (−19.049 dB, 0.471 dB down). The two solutions use the same underlying matrix and incident field. The independent F871 result is −21.851 dBsm, 0.494 dB below the cut peak. Its range over eight meshes and integration controls is 0.227 dB. TT is +3.743 dB from F871 and TF is −15.307 dB from F871. The largest change is at a strong look in both the starting calculation and F871.

The first letter gives the fin surface, T for original or F for reversed diagonals. The second gives the current basis, T, F or the larger space X. Single letters are the earlier two-triangle calculations. Count absolute differences strictly above 3 dB before rounding. The level is 10 log₁₀(4π|field|²) dBsm for a field in meters. Each change subtracts the first level from the second. Each depth is relative to the first calculation's highest level at that elevation and polarization. The table uses all 432 samples for counts and maxima. Its last column uses the 288 oblique samples for the complex root mean square field difference.

|Change|Held fixed|Over 3 dB|Over 0.5 dB|Max absolute dB|Oblique RMS mm|
|---|---|---:|---:|---:|---:|
|T → F|Fin corners and hull|184|264|16.13864|18.72157|
|TT → TF|Surface and matrix|180|264|19.04946|18.63913|
|FT → FF|Surface and matrix|180|264|19.19520|18.63277|
|TT → FT|Flux representation|0|0|0.01393|0.00516|
|TF → FF|Flux representation|0|0|0.14458|0.02742|
|TX → FX|Flux representation|0|0|0.05335|0.02752|
|T → TT|Surface and basis|0|0|0.10982|0.07800|
|F → FF|Surface and basis|4|20|3.05905|0.70837|
|TT → TX|Surface and matrix|52|220|7.18990|5.32129|
|TF → TX|Surface and matrix|156|264|20.69454|18.31029|
|FT → FX|Surface and matrix|52|220|7.19829|5.31539|
|FF → FX|Surface and matrix|156|264|20.84318|18.30675|

[Summary](summary.csv) · [By region](regions.csv) · [By cut](cuts.csv) · [By depth](depth.csv) · [Complex field decomposition](splits.csv)

|Over 3 dB|−60° VV|−60° HH|+60° VV|+60° HH|0–10 dB down|10–20|20–30|≥30|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|T → F|44|48|36|56|148|32|4|0|
|TT → TF|44|44|36|56|144|32|4|0|
|FT → FF|44|44|36|56|144|32|4|0|
|TT → FT|0|0|0|0|0|0|0|0|
|TF → FF|0|0|0|0|0|0|0|0|
|TX → FX|0|0|0|0|0|0|0|0|
|T → TT|0|0|0|0|0|0|0|0|
|F → FF|0|4|0|0|0|0|4|0|

Each oblique cut has 72 samples. Broadside contributes no 3 dB changes in this table. The depth columns are a second breakdown of the same changes. Each bin includes its lower limit. For TT → TF the median relative change in the 168 shared root fluxes over the oblique samples is 136.513%. For TT → FT it is 0.093%. This is the Euclidean norm of the complex flux change divided by the starting norm for each look.

### How much does subdivision itself change?

Compare TT to T and FF to F. These pairs keep the original physical surfaces and allowed currents. Moving the integration from two to four pieces changes the levels most at 15°/+60° HH, −36.911 to −36.801 dBsm (+0.110 dB, 13.821 dB down) and 65°/−60° HH, −34.243 to −37.302 dBsm (−3.059 dB, 21.334 dB down), respectively. The single −60° HH direction at 65° and its three quarter turns account for all four reintegration shifts over 3 dB. The original T → F change there was −16.139 dB. The fixed-surface current change reaches −19.049 dB on T and −19.195 dB on F. The 3.059 dB reintegration shift prevents treating those extrema as precise physical values.

To apportion that earlier diagonal sensitivity, take the average of the two complex current changes, TF − TT and FF − FT, and separately average the two surface changes, FT − TT and FF − TF. Add TT − T and F − FF to recover the original F − T exactly. Over oblique looks the RMS field change of the full reversal is 18.72157 mm. The current part is 18.63594 mm and the surface part 0.01387 mm. Their real projections onto the full change, divided by its squared norm, are 99.475% and −0.017%. The two reintegration terms contribute 0.542% together. These are signed contributions to this reversal. They do not measure error against truth. The difference between the two complex current changes has RMS 0.02805 mm.

## Does the larger current space help?

Use the [external whole-surface control](../../PO_REVIEW_12/R2) F871 with 87,840 quadrilaterals, 175,584 unknowns and 264 connected root edges. The two-grid test adds [S24](../../PO_REVIEW_12/R7) and varies span resolution. The [eight-control test](../../PO_REVIEW_13/R4) varies the wall, fins and integration. Each selection requires no more than 0.5 dB range in total level. The component selection also requires that bound on the bare and fin-induced increment levels. The eight-control test retains 148 oblique and 144 broadside samples. The component selection retains only 24 oblique and all 144 broadside samples. The screens measure numerical sensitivity. They cannot bound errors common to the grids. No measured accuracy is available.

|Method|Misses / 432|Two grids / 416|Eight controls / 292|Components / 168|Gained / lost vs T, all|
|---|---:|---:|---:|---:|---:|
|T|96|96|36|4|0 / 0|
|F|180|172|80|16|32 / 116|
|TT|96|96|36|4|0 / 0|
|TF|176|168|76|16|32 / 112|
|FT|96|96|36|4|0 / 0|
|FF|176|168|76|16|32 / 112|
|TX|132|124|52|16|16 / 52|
|FX|132|124|52|16|16 / 52|

[Full scores](scores.csv) · [By cut](score_cuts.csv) · [By depth](score_depth.csv) · [Timings and residuals](timing.csv)

TX gains 16 and loses 52 passes against TT. FX gains 76 and loses 32 against FF. The larger space alone is insufficient to validate the original direction or the reversed one. This isolates a limitation of the external coupled discretization. It gives no evidence of a GRIM defect and no validated change to the tab.

Each new run builds a shared matrix and solves T, F and X on it. Surface T costs 590.91 CPU seconds, 718.02 elapsed and 4,654.6 MiB peak memory. Surface F costs 561.34 CPU seconds, 629.99 elapsed and 4,662.7 MiB peak memory. The original [T and F solves](../../PO_REVIEW_13/R8/timing.csv) took 313.14 and 313.43 CPU seconds respectively. The new runs add 277.77 and 247.91 CPU seconds and roughly 1,650 and 1,672 MiB respectively. Each old run checked both ±32 and ±40 on one current space. Each new run tests three spaces through ±40 only. Each surface's shared cost is repeated across its three rows in the timing table. These are single-thread Linux runs under shared load.

Across the six new solves, the maximum relative residual retested in the allowed current space is 1.66e-14. This is a check of the solved equations. The discarded equations have finite residuals in the restricted spaces. For example, the maximum over sectors of the full-system residual norm divided by the full drive norm is 0.150 for TT and 0.495 for TF. This quantity is diagnostic and depends on test-function scaling.

## Matched calculations

Use the [Round 13 comparison](../../PO_REVIEW_13/R8) at 10 GHz on drawing A. This is a 96 × 8 inch perfect conductor with a 10 inch aft taper, cylindrical middle, 24 inch tangent ogive and four swept fins, the first at 12°. The fins have 76.2 mm span, 5 mm tip thickness and roots between 50.8 and 203.2 mm from the closed base. Nose along +z, azimuth 0° to 355° by 5° from +x toward +y, elevation −60°, 0° and +60° from the waterline, VV and HH. Keep all 432 samples, including weak returns and quarter-turn repeats. There are 108 distinct combinations.

Codex built the coupled and whole-surface calculations outside GRIM. The coupled electric field integral equation joins the triangular band between stations 38.1 and 215.9 mm to GHOST's round end operators with 733 meridian intervals and angular orders through ±40. The wall triangles, ring interfaces, end operators, 18 chord cells, nine span cells, three through the fin thickness and 168 root edges stay fixed. The [prior T and F trials](../../PO_REVIEW_9/R2/wall) had 7,632 band triangles and 11,544 band unknowns. They used the original and reversed fin diagonals on the same reversed wall.

X allows all unit-flux edge functions on the finer triangles. The end operators and the triangle integration rules are the same for all six new results. Each physical surface uses one matrix assembly and one elimination of the ends. Project its resulting band equations onto each of the two smaller current spaces and also solve the unrestricted system. Thus the two current comparisons use identical matrix entries on each fixed surface.

### Separate the two effects

![One quadrilateral seen along the separation between its diagonals, and the measured separations on both drawings](patch.png)

Start with an outward-oriented fin patch ABCD. Locate the closest points P on AC and Q on BD. The connectors are orthogonal to both diagonals. All points are interior. Join each corner to P for surface T or to Q for F. This gives four triangular pieces per patch. Each surface exactly retains its old pair of triangles, subdivided without moving the boundary. The separation of P and Q bounds movement under the piecewise affine correspondence because each point on a child triangle moves by a barycentric fraction of it.

|Drawing|Patches|Largest movement|Longest T / F diagonal|T / F above half a wavelength|
|---|---:|---:|---:|---:|
|A|1,728|2.410 µm|14.435 / 21.195 mm|0 / 936|
|B|2,064|5.403 µm|11.456 / 17.558 mm|0 / 880|

Half a wavelength here is 14.990 mm. On B this is a geometric and basis check only. B uses a second swept fin design repeated four times on the same hull. The [B geometry](B_geometry.npz) uses the same 168 root edges as its two previous coupled calculations. [A patches](patches.csv) · [B patches](B_patches.csv)

The four-triangle partition increases A to 11,088 band triangles and 16,728 unconstrained edge fluxes. Keep 11,544 in each restricted space. For ABC, write P = A + u(C − A). Let a, b and d be outward fluxes on AB, BC and CA. The first child ABP inherits a on AB and ud on PA. Its integrated divergence is u(a + b + d), so the remaining flux on BP is ub − (1 − u)a. Use the opposite sign on the adjacent child. Repeat around the patch, rotating vertex order once for F. Changing the surface while keeping these flux coordinates fixed transports the currents by the flux-preserving Piola map. The physical vectors change with the surface. The allowed flux coefficients and their connectivity remain fixed.

[Geometry and subdivision](cross.py) · [Restricted equations](restrict.py) · [Mixed solve](trial.py) · [Independent vector test](audit.py) · [A vector errors](audit.csv) · [B vector errors](B_audit.csv)

On the parent triangle evaluate the Rao–Wilton–Glisson current directly from three arbitrary signed fluxes. Transport it to each child by a local affine map and compare with the three new edge fluxes at a random interior point. This checks all four combinations on 6,912 child triangles per combination on A and 8,256 on B. The largest component error divided by the largest reference component on each tested group is below 2.11 × 10⁻¹⁴ on A and 1.81 × 10⁻¹⁴ on B. The checks also verify the original A triangles, flux cancellation, integrated divergence and consistency of the projection under a quarter turn.

### Control the integration

The previous two-triangle pairs and the four-piece partition integrate the same parent currents differently. The near rule and singularity extraction depend on the ratio of centroid separation to the sum of the triangle radii. Even a small geometric shift can alter that classification. Of 1,311,204 distinct unordered near pairs on T, four would cross the 2.6 cutoff on F. None would cross 1.15. For the F assembly, [freeze](freeze.py) both decisions to T using the original centroid distances and radii, then integrate using the actual F coordinates. This changes only a temporary copy of the external review kernel. [Counts](decisions.csv) · [Both triangle sets](band.npz)

The triangle kernel uses seven points for far interactions, order five for close ones and order twelve for the static singular term. Incident fields use order five. End coupling uses seven triangle points and the existing compressed meridian tables. The coordinates, and consequently quadrature locations and interpolation tables, change with the physical surface. The observed surface effect includes numerical sensitivity to those changes. A small surface difference leaves the underlying quadrature error unresolved.
