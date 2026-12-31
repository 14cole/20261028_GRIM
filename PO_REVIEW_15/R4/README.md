# R4 · Can a fin ranking survive a new aft section at 10 GHz?

**On the cylindrical aft section, both coupled meshes rank the designs backward at 25°/−60° VV even though their predicted changes differ by just 0.260 dB and the reference passes every span and complex check.**

At that look, both tapered hulls favored B. With the cylindrical joint every pairing of reference spans puts B **1.544 to 1.674 dB higher** than A. All four predictors still favor B. The reversal is visible near the peaks of both designs.

[PO and the GHOST option on A](A_tab.png) · [B](B_tab.png) · [B minus A](change_tab.png) · [Coupled trials on A](A_coupled.png) · [B](B_coupled.png) · [B minus A](change_coupled.png)

From the review checkout, run `bash PO_REVIEW_15/R4/run.sh` to repeat the six tab calculations and four coupled runs against the saved [R3 controls](../R3). Run `python -B PO_REVIEW_15/R4/check.py` for an offline check.

## Changing the joint

The 96 × 8 inch PEC hull retains the [Round 13](../../PO_REVIEW_13/R5) tangent ogive. The straight cylinder now reaches the closing disk. Removing the 10 inch aft taper puts both ends of the root at radius 101.6 mm. The four roots still run from 50.8 to 203.2 mm above the disk, each centered in an angular strip of ±1.875°. At midroot this moves the tip centerline outward by 16.92 mm. The original span, sweep and offset are defined relative to the new skin.

|Drawing|First fin|Span|Tip axial limits|Tip thickness|Tangential offset|
|---|---:|---:|---:|---:|---:|
|A|12°|76.20 mm|16.93 to 93.13 mm|5 mm|0 mm|
|B|19°|93.13 mm|12.70 to 114.30 mm|4 mm|5.29 mm|

At 10 GHz the nose points along +z. Azimuth runs from +x toward +y, 0° through 355° every 5°. Elevations are −60°, 0° and +60° from the waterline, each in VV and HH. The 432 samples per drawing include 108 distinct combinations under quarter turns. The external solvers use symmetry. The tab runs every angle and all differences among copies remain in the tables.

- [R3](../R3) uses 96 angular cells and 871 meridian intervals. The quadrilateral grids F871 and S24 have 87,840 and 89,952 panels, 32 chord cells, one cell across the thickness and 16 and 24 span cells respectively. They share 264 root edges and a common bare solution. The span difference measures sensitivity along one refinement direction. Absolute reference uncertainty is unknown.
- The [unmodified tab](https://github.com/14cole/20261028_GRIM/tree/153e3a44f76f37cbc9c5ed317077da4fc6289f6e) uses automatic bounces with 14,752 triangles on A and 15,072 on B. [Captured fields](tabs.py) verify **Solve the round body with GHOST** to within 2 × 10⁻¹² m. It takes the complex PO whole field, subtracts PO on the extracted bare body and adds GHOST on the bare body. It retains the PO fin increment.
- The [external coupled trials](candidate.py) solve the simultaneous interaction of a triangular fin and wall band with GHOST round ends. The band extends from 38.1 to 215.9 mm, with 18 chord cells, three through the thickness, nine or eleven across the span and 168 root edges. The ends have 733 meridian intervals. Use orders through ±40 and audit against ±32. T and F reverse only the fin diagonals relative to each other. These settings carry over from [Round 13](../../PO_REVIEW_13/R8) and [Round 14](../../PO_REVIEW_14/R4).

Codex built the R3 controls and coupled trials outside GRIM. Both use the electric field integral equation and may share systematic errors. There are no measurements in this test.

## How the choices are scored

Level is 10 log₁₀(4π |E|²) dBsm for complex scattering amplitude E in meters. Errors subtract F871. Depth is measured down from the azimuth peak of F871 for the drawing, elevation, polarization and field. Design tables group by B depth and include A depth separately. An absolute difference above 3 dB is a miss, including at the weakest levels.

A level is **stable** when F871 and S24 differ by at most 0.5 dB. A comparison is **eligible** when both totals are stable and the two paired B minus A changes are both above +0.5 dB or both below −0.5 dB. The change plots mark these samples. Direction is correct when the prediction has the F871 sign. Size error subtracts the F871 change from the predicted change.

The `joint` check extends stability to the bare field and the complex increment. The `both` check also requires a complex difference at most 1 − 10⁻⁰·⁰²⁵ (5.59%) of F871 in all three fields. The `cross` selection requires both designs to pass those tests and all four pairings of A and B span levels to clear the same directional floor of 0.5 dB.

[All levels](levels.csv.gz) · [Counts](methods.csv) · [By elevation and polarization](cuts.csv) · [By depth](depth.csv) · [Changes](change.csv) · [Ranking](design.csv) · [By cut](design_cuts.csv) · [By depth](design_depth.csv)

## Ranking the two fins

The four method columns give correct directions / size errors over 3 dB. The last column gives T and F agreements / jointly wrong directions.

|Cylinder sample|Count|PO|GHOST option|T|F|Agree / wrong|
|---|---:|---:|---:|---:|---:|---:|
|Broadside, eligible|100|100 / 0|100 / 0|100 / 0|100 / 0|100 / 0|
|Oblique, all|288|152 / 180|152 / 200|260 / 48|168 / 188|156 / 8|
|Oblique, eligible|240|116 / 148|116 / 168|220 / 40|144 / 152|140 / 8|
|Oblique, with joint test|212|104 / 140|108 / 152|200 / 28|128 / 132|124 / 4|
|Oblique, with complex and cross tests|172|92 / 104|96 / 116|160 / 20|104 / 100|100 / 4|

The 240 eligible oblique samples represent 60 distinct combinations. Among the 140 agreements T misses the change by over 3 dB in 20 samples and F in 60. Both methods are wrong in direction on eight samples, four each at the two new angles below. The last three rows revisit the [cone failures](../../PO_REVIEW_14/R4). All five angles qualify on every hull.

|Azimuth / elevation, pol|F871 A → B dBsm|Depth A / B dB|F871 / S24 change dB|T change (error) dB|F change (error) dB|
|---|---:|---:|---:|---:|---:|
|10° / −60° HH|−23.079 → −24.232|3.955 / 6.039|−1.152 / −1.123|+1.873 (+3.026)|+14.255 (+15.407)|
|25° / −60° VV|−19.475 → −17.931|2.560 / 0.485|+1.544 / +1.674|−0.539 (−2.082)|−0.799 (−2.343)|
|35° / +60° HH|−40.369 → −34.400|13.829 / 8.774|+5.969 / +6.646|−1.168 (−7.137)|+13.465 (+7.496)|
|75° / −60° HH|−19.550 → −18.192|0.425 / 0.000|+1.357 / +1.421|+1.967 (+0.609)|+15.635 (+14.277)|
|85° / −60° HH|−23.230 → −24.198|4.105 / 6.005|−0.968 / −0.895|−1.508 (−0.541)|+5.787 (+6.754)|

At **25°** the span changes on A and B are 0.084 and 0.046 dB. T gives −17.495 → −18.034 dBsm, errors +1.979 and −0.103 dB. F gives −16.397 → −17.196, errors +3.077 and +0.735 dB. PO and the option predict changes of −1.411 and −2.162 dB. Even T's two passing levels give the wrong order. At **10°** both span changes are below 0.2 dB, but the joint test fails. The reference direction remains unchanged from the taper. The old 35° and 85° HH cases both reverse in the reference, and T and F now disagree at each.

## Following a reversal between hulls

The original tapered ogive and the cylinder have 152 oblique samples eligible on both, representing 38 distinct directions and polarizations. Of those, 80 samples (20 distinct) reverse the reference ordering of A and B. A predictor gets credit here only for returning the right direction on **both** hulls.

|Reference behavior|Samples|PO|GHOST option|T|F|T and F agree on both / correct on both|
|---|---:|---:|---:|---:|---:|---:|
|All matched|152|56|56|108|76|64 / 56|
|Reversal|80|28|28|60|36|32 / 28|
|Same order|72|28|28|48|40|32 / 28|

[Shift in B minus A for the tab](change_aft_tab.png) · [Coupled](change_aft_coupled.png) · [All shifts](tracking.csv) · [Tracking counts](tracking_counts.csv) · [By cut](tracking_cuts.csv) · [By cylinder B depth](tracking_depth.csv)

The shift plots subtract the tapered result from the cylindrical result for each method's B minus A change. The dots mark the matched samples.

Simply predicting a switch would overstate success. PO switches sign on 60 of the 80 reversals, but 32 of those switches have the wrong direction on both hulls. T switches on 60, all correct on both. T still misses the size of the shift by over 3 dB on 20 of the 80 against both span grids.

## Can agreement support a ranking?

[Three-hull decision map](decisions.png) · [Matched records](transfer.csv.gz) · [Rule counts](rules.csv) · [Repeated tests of the failing angles](failures.csv)

The cone produced three distinct eligible joint failures, all HH, one with almost identical predictions for B minus A despite large discrepancies on the separate levels. Before the new B controls were available, I fixed two extra tests in addition to the earlier rules. Start with the same sign and both predicted changes greater than 0.5 dB in magnitude. Then either restrict to VV or require T and F to agree within 0.5 dB separately on the A and B levels. These are separate tests. The decision map shows the size floor, then two ways to tighten it, based on closeness of changes or closeness of levels.

Each entry gives accepted / jointly wrong on the eligible oblique samples. The floor requires **both** predicted changes to exceed 0.5 dB in magnitude.

|Hull|Eligible|Same sign|Plus floor|Floor and VV|Floor and close levels|
|---|---:|---:|---:|---:|---:|
|Tapered ogive|188|120 / 0|120 / 0|76 / 0|0 / 0|
|Tapered cone|184|144 / 12|140 / 8|96 / 0|8 / 0|
|Cylindrical ogive|240|140 / 8|128 / 8|84 / 4|4 / 0|

The VV test loses its clean record on the new hull. Without any reference selection it accepts 88 of 288 oblique samples, with four wrong. For eligible samples the size errors exceed 3 dB on 12 of 84 for T and 32 for F. Requiring close **changes** as well as the floor retains 28 eligible samples across polarizations, including the four wrong VV samples. Requiring close **levels** instead retains just one distinct angle on the new hull. Among the 124 samples eligible on all three hulls that last rule accepts none on the cylinder. There is too little coverage to infer reliability.

## Whole-vehicle levels

Each method column counts misses against F871. Flip counts changes over 3 dB between T and F.

|Drawing, selection|Samples|PO|GHOST option|T|F|Flip|Largest flip dB|
|---|---:|---:|---:|---:|---:|---:|---:|
|A, all|432|148|120|60|208|188|23.812|
|A, stable|428|144|116|60|204|184|23.812|
|A, joint|416|144|112|56|192|172|23.812|
|A, both|384|128|96|44|168|152|23.812|
|B, all|432|124|120|12|148|148|26.853|
|B, stable|408|100|100|0|128|128|17.962|
|B, joint|384|96|96|0|112|112|17.962|
|B, both|340|76|72|0|80|84|17.962|

At 60°/+60° VV on A the two controls give −34.865 and −34.819 dBsm. This is 9.925 dB down and passes both level and complex tests. T gives −38.120 (−3.255 dB) and F gives −61.933 (−27.068 dB). This is the largest flip on A.

|All levels by depth|Samples|PO misses|GHOST option|T|F|
|---|---:|---:|---:|---:|---:|
|A, 0 to under 10 dB|400|124|92|44|184|
|A, 10 to under 20 dB|28|20|24|16|20|
|A, 20 to under 30 dB|4|4|4|0|4|
|B, 0 to under 10 dB|380|88|88|0|100|
|B, 10 to under 20 dB|52|36|32|12|48|

For stable levels the following counts give gains / losses relative to PO. A gain puts a previous miss within 3 dB and a loss takes a previous pass outside 3 dB.

|Drawing|Samples|GHOST option|T|F|
|---|---:|---:|---:|---:|
|A|428|48 / 20|108 / 24|52 / 112|
|B|408|4 / 4|100 / 0|48 / 76|

The largest F871 to S24 level differences are 0.727 dB on A and 1.467 dB on B. Every T miss on B falls outside the stable set. Across the 408 stable B samples T stays within 2.917 dB of F871 and 2.712 dB of S24. For the complex fin increment alone, PO and the option share 168 oblique misses out of 288 on A and 184 on B.

## Surface, bare term and cost

The [geometry check](panel_audit.py) rebuilds the two diagonal choices, verifies the tip rectangles and checks that every STL edge has opposite traversals. For each pair of triangles, project the gap between its two possible diagonal midpoints on the panel area normal. On the old taper this gap reaches 2.41 µm on A's side panels and 5.40 µm on B's. On the cylinder it is below 1 nm on **all 2,880 side panels**. The narrow end panels still have up to 2.17 µm on A and 1.47 µm on B. [Panel counts and areas](panels.csv) quantify this geometry check. It does not bound field error.

Both [round profiles](profiles.csv) extracted by the tab match the full cylinder and the STL's 36 straight meridian segments along the ogive to within 2.1 × 10⁻¹⁴ m. The primary STLs retain the three interior disk rings at their old radii. Redistributing these rings evenly across the enlarged disk as a PO check changes the complex fields by less than 7 × 10⁻¹⁷ m, with zero pass changes. The coupled grids and R3 controls use evenly spaced disk rings. All PO and option quarter-turn level differences are below 10⁻⁸ dB.

The tab's two GHOST bare fields agree within 5.53 × 10⁻¹⁰ m. Against F871, at −60°, 0° and +60° the bare GHOST differences are +0.224, −0.001 and +0.072 dB in VV and −0.506, +0.109 and +2.015 dB in HH. The largest absolute phase change is 9.13° or less. These comparisons cover six distinct bare cases.

[Bare A](A_bare.png) · [Bare B](B_bare.png) · [Increment A](A_increment.png) · [Increment B](B_increment.png) · [Component data](parts.csv.gz) · [Counts](part_counts.csv) · [Depth](part_depth.csv)

The [bare sensitivity check](stress.py) adds A's tab GHOST bare field to each whole-surface solver's own complex fin increment, leaving its original currents and the selection fixed. This is an algebraic perturbation. Because it reuses the tab's bare term, it cannot serve as an independent reference.

[Substitution on A](A_stress.png) · [B](B_stress.png) · [All substitutions](stress.csv) · [Counts](stress_counts.csv)

The substituted fields preserve both reference signs on all 240 eligible oblique samples. Reapplying the span and change criteria retains 236, including all eight joint failures. At 25°/−60° VV the two changes become +1.738 and +1.870 dB. This perturbation of the common bare field cannot explain the wrong sign there.

## Resources

[Timing and memory](timing.csv) give single-worker runs under shared Linux load. The coupled runs include both mode cutoffs and use 7,632 band triangles with 11,544 band currents on A and 8,304 with 12,552 on B.

|Method|A CPU seconds / peak MiB|B CPU seconds / peak MiB|
|---|---:|---:|
|PO|4.95 / 192|5.33 / 192|
|GHOST option|101.49 / 1,554|101.17 / 1,570|
|T|327.19 / 2,968|380.93 / 3,962|
|F|313.73 / 2,968|369.24 / 3,962|

Relative to PO, T adds 322 CPU seconds and 2,776 MiB on A and 376 seconds and 3,770 MiB on B. The largest level change on raising the end cutoff from ±32 to ±40 is 0.0266 dB.

## Decision

T gives the most correct oblique directions of the four choices here. Keep the 25° VV reversal and 10° HH false reversal as separate tests, alongside the three cone cases. These are limits of the tested numerical approximations and ranking rules. This comparison establishes no new GRIM code defect.
