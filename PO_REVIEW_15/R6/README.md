# R6 · A separate test of the twelve-cell circulation basis

**The twelve-cell circulation basis loses its advantage on the new hull, missing 36 levels on A and 76 on B compared with 20 and 16 for the original basis on the identical mesh.**

[Levels on A](A_parent_bases.png) · [Levels on B](B_parent_bases.png) · [Design change](change_parent_bases.png) · [All levels](levels.csv.gz) · [All paired changes](changes.csv.gz)

Run `bash PO_REVIEW_15/R6/run.sh` from this branch to repeat both solves against the saved controls. Use `python -B PO_REVIEW_15/R6/check.py` to verify the stored results. Codex built the coupled trial and the connected whole-surface controls outside GRIM. The tab comparisons are the unchanged runs in [R4](../R4). No GRIM code changed.

## What was held fixed

Select **L12** from [R1, tapered drawing A](../R1). Use twelve span cells, one normal flux per patch boundary edge, and one free interior circulation on each patch. Keep all coefficients and numerical settings from that run. The circulation changes current paths inside a patch without changing the net charge in any of the four child triangles. The [interpolation](../R1/methods.md) has no preferred diagonal in the definition of its fluxes. The surface itself still uses one of the two triangulations. R1 tested that surface choice on nine cells.

The test uses the cylindrical aft section of [R3](../R3), with the two drawings of [R4](../R4). The previous reference levels were already available. Neither new L12 field entered the choice of basis, weight or grid. This is a transfer test of one selected method. Two fin drawings share one hull, so this cannot establish a general accuracy guarantee.

Each 96 × 8 inch PEC vehicle at 10 GHz has four fins, a tangent ogive, a full-radius closure and roots from 50.8 to 203.2 mm. A has 76.2 mm span, 5 mm tip thickness and the first fin at 12°. B has 93.13 mm span, different sweep, a 4 mm tip and a 5.29 mm tangential tip offset, starting at 19°. Nose along +z, azimuth from +x toward +y at 0° through 355° by 5°, elevations −60°, 0° and +60° up from the waterline. VV and HH give 432 samples per vehicle, 108 distinct after quarter turns.

The triangular band runs from 38.1 to 215.9 mm. Use 18 chord cells, three through the thickness, 12 along the span, 2,232 fin patches, 13,104 triangles and 168 shared root edges. GHOST supplies the round ends with 733 meridian intervals and angular orders through ±40. Hold the geometry, drives, wall, quadrature and end operators fixed while changing only the allowed currents.

|Label|Space on the twelve-cell band|Band unknowns|
|---|---|---:|
|L12|Boundary fluxes plus circulation|13,056|
|T12, F12|One of the two older parent diagonal spaces|13,056|
|Q12|Boundary fluxes alone|10,824|
|G12|Boundary fluxes plus two linear charge slopes|15,288|

The second parent space is projected onto the same four child triangles as the first. The two labels therefore compare current spaces directly. The earlier T and F columns use R4's actual triangles with nine or eleven cells across the span and two triangles per patch. Comparing these to L12 also changes span, integration and surface representation.

The [geometry audit](geometry.py) reconstructs both independent drawings and checks the earlier triangular and quadrilateral meshes. R4 and this trial use all 168 root fluxes in the same order. The two [whole-vehicle meshes](../R3) use 871 × 96 wall cells, 32 chord cells and 16 or 24 span cells, with 264 shared root edges. They have 87,840 or 89,952 quadrilaterals. Their root outlines and the coupled band coincide on the long edges and at the corners. One straight segment across each short end in R3 versus three in the band gives up to 48.353 μm of separation. This difference is common to all five new spaces.

## Individual returns

Subtract the 16-cell whole-vehicle return F871. Count absolute differences strictly over 3 dB at every level and repeat with S24. Depth is below the F871 peak on the same elevation and polarization cut. Stable means the two F871 and S24 levels agree within 0.5 dB. The stronger checks in [R4](../R4) also test the bare body, the fin increment and complex differences. The references share geometry approximations and an electric integral equation. Their spread measures sensitivity to span. The absolute error against measurements is unknown.

|Space|A misses F871 / S24|B misses F871 / S24|A misses on 428 stable F871 levels|B misses on 408 stable F871 levels|
|---|---:|---:|---:|---:|
|L12|36 / 36|76 / 80|32|68|
|T12|20 / 20|16 / 8|16|4|

Against F871, L12 gains eight passes and loses 24 on A relative to T12. On B it gains eight and loses 68. Against the earlier, coarser T solutions the corresponding counts are 48 gains and 24 losses on A, eight gains and 72 losses on B. Compared with PO, L12 gains 124 passes and loses 12 on A and gains 96 and loses 48 on B. These are changes of numerical agreement at the same sampled angles.

|Misses against F871|L12|T12|F12|Q12|G12|
|---|---:|---:|---:|---:|---:|
|R1 tapered A|24|208|112|96|36|
|Cylinder A|36|20|124|28|12|
|Cylinder B|76|16|116|16|32|

Of the 36 L12 misses on A, 24 are less than 10 dB below peak, eight are 10 to under 20 dB down and four are at least 20 dB down. The 76 on B split 44, 32 and zero. The failures extend well into stronger returns. On samples passing the stronger component and complex checks L12 still misses 24/384 on A and 48/340 on B. T12 misses 8 and 4.

The sign of the advantage has changed. On the original tapered A, L12 removed 184 misses relative to T12 without a loss. Here it is behind on both designs. The counts on one drawing do not resolve which space approaches the physical answer under refinement.

[Counts](totals.csv) · [By cut](cuts.csv) · [By depth](depth.csv) · [A against Q12 and G12](A_other_spaces.png) · [B against Q12 and G12](B_other_spaces.png) · [A against earlier T](A_previous_T.png) · [B against earlier T](B_previous_T.png)

## Ranking the two designs

Compute B minus A in dB. Use the exact R4 selection. Both levels must be stable, the signs of the changes must match across span grids and both magnitudes must exceed 0.5 dB. Of 288 oblique samples, 240 qualify. The 100 qualifying broadside samples are counted separately. The stricter cross check also requires the component and complex tests plus agreement of all four combinations of the two grid levels for A and B. Red circles in the change plots mark qualifying directions where L12 predicts the wrong sign. The gray envelope spans the two references. The shaded band in each difference plot is ±3 dB.

|Method|Right sign / 240 oblique|Change error over 3 dB / 240|Right sign / 172 stricter|Change error over 3 dB / 172|
|---|---:|---:|---:|---:|
|Earlier T|220|40|160|20|
|L12|204|80|156|44|
|T12|232|24|168|12|
|F12|172|112|132|64|
|Q12|220|40|156|16|
|G12|236|24|172|4|

All five spaces rank the 100 qualifying broadside pairs correctly with zero change errors over 3 dB. Of 160 eligible oblique samples where both L12 levels agree with F871 within 3 dB, 16 still favor the wrong design.

At **10°/+60° HH**, all four combinations of reference levels favor B by 2.670 to 3.201 dB. The look passes the stronger cross check. L12 instead puts B higher by 3.323 dB.

|Drawing|Depth dB|F871 dBsm|S24 dBsm|L12 dBsm|L12 minus F871 dB|
|---|---:|---:|---:|---:|---:|
|A|5.526|−32.066|−31.949|−30.098|+1.968|
|B|9.524|−35.150|−34.736|−26.775|+8.375|
|B minus A (dB)| |−3.084|−2.787|+3.323|+6.407|

At 25°/−60° VV, the near-peak failure of R4, all five finer spaces recover the positive sign. L12 gives +0.586 dB against +1.544 and +1.674 dB. Correcting that case does not remove the other ranking failures.

![Signed design change and errors at each look](change_parent_bases.png)

[Changes against Q12 and G12](change_other_spaces.png) · [Changes against earlier T](change_previous_T.png) · [Design counts](design_totals.csv) · [By cut](design_cuts.csv) · [By depth of B](design_depth.csv)

## Cost and decision

|Drawing|Shared CPU s|Extra L12 / T12 CPU s|All five CPU s|Elapsed s|Peak MiB|
|---|---:|---:|---:|---:|---:|
|A|649.27|13.95 / 13.01|716.54|712.43|4,888|
|B|668.15|13.26 / 12.73|734.04|730.37|6,376|

Times cover the coupled calculations, excluding setup, final file writing and plots. Each run used a single worker on a shared Linux host. Both runs include the five solves in sequence, so the memory figure is the job peak. The L12 and T12 solves use matrices of identical dimensions. Compared with earlier T runs, the estimated L12-only times of 663 and 681 CPU seconds add about 336 and 300 seconds. Full experiment peaks are about 1,920 and 2,414 MiB higher, respectively.

Linear residuals tested within each selected space are below 1.3 × 10⁻¹⁴. The table also records residuals in the larger space and condition estimates. The round-end estimate reaches 1.43 × 10⁹. The small projected residual does not bound exterior error. The cutoff remains ±40 throughout this trial. R4's ±32 cutoff test applied to its own grids only.

**Do not replace the existing basis based on R1.** G12 gets all 172 stricter signs right, but this comparison examined five spaces on the same two designs and the 172 samples include only 43 distinct directions and polarizations. Treat G12 as an exploratory result. The next test should hold integration and physical geometry fixed across at least three current resolutions and include a new junction geometry. This result concerns the external coupled method and identifies no application defect.

[Timing and linear checks](timing.csv) · [Geometry checks](geometry.csv) · [A complex returns and root fluxes](A.npz) · [B complex returns and root fluxes](B.npz)
