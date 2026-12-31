# Half-taper vehicle tests at 10 GHz

These tests ask how much integrating the same triangles differently changes the answer for a complete vehicle. Codex built the two-way coupled solver and the separate whole-vehicle quadrilateral controls outside GRIM. Neither is a measurement. PO and the tab's GHOST option come from the [earlier tab runs](../../PO_REVIEW_16/R4). The option retains the PO fin increment when it replaces the bare body. In the coupled calculation current on the fins can drive the round ends and return to the fins.

## Fixed choices

* The closed 96 × 8 inch perfect conductor has a 24 inch tangent ogive toward +z. The radius rises linearly from 5R/6 at the aft disk to R = 101.6 mm at z = 254 mm. There are four identical fins, 90° apart. Each root spans 3.75° from z = 50.8 to 203.2 mm. Drawing A starts at 12°, with a nominal span of 76.2 mm and a 5 mm thick tip from z = 16.93 to 93.13 mm. B starts at 19°, with 93.13 mm span and a 4 mm tip from z = 12.7 to 114.3 mm, offset tangentially 5.29 mm. The tip radius tracks the mid-root radius. The comparison changes several dimensions together.
* The band from z = 38.1 to 215.9 mm has 13,104 triangles, with 18 chord, 12 span and three thickness cells per fin. The 19,752 fine edge coordinates include 168 independent wall–fin fluxes. Two round ends use 733 meridian intervals with orders through ±40. The vehicle is solved in four rotation sectors with 4,938 fine coordinates apiece.
* From +x toward +y take 0° through 355° by 5°. Elevation from the waterline is −60°, 0° or +60°. Use VV and HH throughout. This gives 432 levels including weak returns and 108 distinct look and polarization combinations per vehicle. We solve the first quadrant and repeat its scalar results. The four copies count once each in the lists, and provide no extra independent evidence.
* For each polarization use 10 log₁₀(4π |E|²) dBsm with complex amplitude E in meters. No level floor or null exclusion is applied. A miss means absolute difference strictly above 3 dB. The 0.5 dB comparisons test numerical sensitivity.

## What changes

Use the [Round 16 spaces](../../PO_REVIEW_16/R1/method.md) at their full 12-patch span resolution. T12 uses the original diagonal basis. L12 has a free interior circulation on each patch. G12 uses two charge slopes. These choices were already in use before this comparison. Keep the same projection, drives and radiation operators when testing the local corrections.

|Stage|Triangle interaction used|
|---|---|
|base|[Round 16 R5](../../PO_REVIEW_16/R5) with 7, 25 and 144 quadrature points in the far, near and static-subtracted rules|
|higher|Reassemble the complete band with 12, 36 and 256 points respectively. Keep both distance cutoffs and the analytic inner static moments.|
|direct|Start from higher. Replace every self and shared-edge block by a [separately integrated block](../R2).|
|cycle|Start from higher. At each of the 168 wall–fin contacts only, move the fin triangle's starting corner forward by one, then restore the original row and column order.|
|local|Start from higher. Replace only those 168 blocks by their direct values.|

R1 compares the first two stages. R5 adds direct. R7 tests cycle and local separately against higher and against each other. These are numerical experiments on the same surface. A triangle paired with itself and two triangles sharing an edge require singular integration. Vertex-only and separated interactions still use the higher rule in all three local experiments. No claim of exact integration of the complete matrix follows.

For each contact apply both local edge signs. Include the ordinary transpose for the reversed interaction. The resulting band correction adds directly to the Schur complement after elimination of the ends because none of the changed terms involves the eliminated coordinates. In each sector project the resulting matrix Z with the same sparse map Q. Solve (QᴴZQ)y = QᴴD for drive D and return I = Qy. Form the monostatic field by reciprocity with the opposite sector, including the fixed response of the ends. Retest Qᴴ(ZI − D) and separately store the unrestricted residual, which includes equations outside the chosen space. Matching the reduced equations verifies the discrete solve only.

## Control uncertainty

The [separate whole-vehicle controls](../../PO_REVIEW_16/R3) use 96 circumferential cells, 871 meridian intervals, 32 chord cells and one through the tip thickness. F871 uses 16 span cells and 175,584 unknowns. S24 uses 24 span cells. Two further controls use the same grids with 192 interior sites fitted at weight one. The span step and full four-level range are sensitivity estimates. These controls share geometry and parts of their approximation, so the range gives no absolute bound.

For standard levels take trial minus F871. For a numerical step use second minus first. Each depth is relative to the peak of the comparison's reference level on that elevation and polarization cut. For a numerical step this is the first solution. The F871 depth is also saved. Ten-decibel bins include their lower endpoint. Gains and losses record crossings of the 3 dB criterion against F871. Compare two coupled root solutions with the norm of their complex difference divided by the norm of the first solution over all 168 signed fluxes. Comparisons to the quadrilateral grid use [the common root bins](../../PO_REVIEW_16/R1/method.md) without phase or magnitude fitting.

## Design ranking

Take B minus A at each look. Positive means a stronger return on B. Use the B reference for depth and save the A depth alongside it. A right sign requires a positive product of the predicted and reference changes. Freeze [the earlier selection rules](../../PO_REVIEW_16/R5/design.md) before inspecting the new answers. In particular, **eligible** requires both ordinary levels to move by at most 0.5 dB on span refinement, with consistent signs and both changes exceeding 0.5 dB in magnitude. The 296 qualifying samples include 200 oblique and 96 broadside, giving 74 distinct combinations. All 432 remain available.

* In `sensitivity.csv` hold the selected looks fixed and change the comparison solver. In `paired.csv.gz` retain all four controls and the tab predictions for each coupled stage.
* In `design_spread.csv.gz` compare the stages within one basis. First pair identical settings on A and B. Then let A and B choose settings independently. The interval from min(B) − max(A) to max(B) − min(A) covers every such change. Compare its extreme values to F871 and separately to all 16 independent pairs of control levels. `both_envelopes` means every trial and control combination agrees within 3 dB. `both_directions` requires every combination to have the same sign and magnitude above 0.5 dB.
* `close` in that file requires a common trial sign beyond ±0.5 dB on matched settings and a trial level range at most 0.5 dB on each design. In `level_spread.csv.gz` it requires just that one design's range to be within 0.5 dB. `close_miss` counts a failure against F871 at the final stage despite that agreement. These are diagnostic checks on two related vehicles.

### T12 and G12 together

The joint check pools T12 and G12 over all stages in each report. Each row in `joint.csv.gz` covers a single look and polarization. In `joint_counts.csv` a level miss means **at least one** level missed on either drawing. A change miss means **at least one** matched B minus A missed. Count that look once. Test the following choices without consulting the controls, then score against the controls.

* **same** requires that every matched change has a common sign beyond ±0.5 dB.
* **same_close** also requires that the levels stay within a total span of 0.5 dB on each drawing across all the settings and both spaces.
* **cross_signal** requires a common sign beyond ±0.5 dB even when the two designs use different settings or different spaces. In the last two columns, compare all such combinations to the 16 possible control pairs. The direction count requires the full 0.5 dB margin on both sides.

## Cost and reproduction

The one-thread Linux runs use Bash, Git, patch, g++ with C++17, Python, NumPy, SciPy, pandas and Matplotlib. Run each report's command from a disposable checkout. The [preparation script](../../PO_REVIEW_3/R1/prepare.sh) extracts pinned external kernels. A complete band build writes about 1.56 GB of scratch matrices. The full commands rebuild them. In this review R5 and R7 reused the very same higher matrices as R1 through private memory mappings. Run R2 first to regenerate the local inputs if needed.

Build time in `timing.csv` is shared by all three spaces. Per-space `extra_cpu_s` covers projection, solution and retest. `entire_sweep_cpu_s` includes setup and any correction assembly. The base run swept 21 spaces. Use individual times to compare like workloads. Peak process memory includes mapped data and is cumulative within a sweep. Elapsed times include contention with other jobs. Plotting, compilation and control builds are outside the solve timers.
