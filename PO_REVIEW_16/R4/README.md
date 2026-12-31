# R4 · Do PO and the GHOST option agree on the better fins at 10 GHz?

**On the new half-slope hull both tab choices agree on all 84 oblique comparisons that pass the four-control cross check, and both rank the fins backward on 28.**

[Drawing A](A_amp.png) · [Drawing B](B_amp.png) · [B minus A](change.png) · [Agreement by angle](decisions.png) · [Reproduce](#reproduction-and-cost)

## A reversal at the peak

At **70° azimuth, +60° elevation, VV**, A is at the peak of its cut. The four numerical controls put B between **5.871 and 6.265 dB lower** than A across every pairing. PO puts B 2.509 dB higher. The GHOST option puts B 2.530 dB higher. The two predictions differ by only 0.021 dB. Their signed errors in B minus A are +8.604 and +8.625 dB.

At the same azimuth and polarization, **0° elevation**, all six predictions from both tab choices and all three aft slopes put B higher by more than 0.5 dB. The half-slope controls put B 0.583 to 0.589 dB lower. Both predicted levels pass 3 dB on both vehicles, yet PO gives +0.657 dB and the option +0.613 dB against −0.588 dB. This reversal is just beyond the 0.5 dB comparison threshold.

|Elevation|Drawing|F871 dBsm|Below peak dB|Span gap dB|Four-level range dB|PO dBsm|Error dB|Option dBsm|Error dB|
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
|+60°|A|−24.651|0.000|0.090|0.313|−32.922|−8.271|−33.232|−8.581|
|+60°|B|−30.746|9.326|0.078|0.080|−30.413|+0.333|−30.702|+0.044|
|0°|A|+18.338|1.018|0.003|0.004|+18.053|−0.285|+17.695|−0.643|
|0°|B|+17.750|0.753|0.001|0.002|+18.710|+0.960|+18.308|+0.558|

## What changed between hulls

The 96 × 8 inch perfect conductor points along +z. In millimeters the radius is 84⅔ + z/15 from the aft disk to z = 254, 101.6 up to z = 1828.8, then a tangent ogive to z = 2438.4. The aft slope is halfway between the [original taper](../../PO_REVIEW_13/R8) and [cylinder](../../PO_REVIEW_15/R4). Every vertex on the standard tab mesh lies within 3.0 × 10⁻¹⁴ m of the midpoint between the corresponding endpoint meshes. [Mesh audit](geometry.csv) checks closed oriented triangles and shared junctions. The additional uniform disk mesh redistributes only the interior rings on the disk.

Four identical swept fins repeat every 90°. Each root runs from 50.8 to 203.2 mm in a strip ±1.875° about its centerline. Span starts at the midroot chord, 127 mm from the disk. Increasing radius moves both the roots and the tips. Going from A to B changes several dimensions together.

|Drawing|First fin|Span|Tip axial range|Tip thickness|Tangential offset|Tab triangles|
|---|---:|---:|---:|---:|---:|---:|
|A|12°|76.20 mm|16.93–93.13 mm|5 mm|0 mm|14,752|
|B|19°|93.13 mm|12.70–114.30 mm|4 mm|5.29 mm|15,072|

All runs use 10 GHz. Azimuth goes from +x toward +y, 0° through 355° by 5°. Elevations are −60°, 0° and +60° above the waterline, each in VV and HH. Counts retain all 432 samples per drawing. Under symmetry these cover 108 distinct combinations. The reference repeats quarters. The tab evaluates every angle.

## Solver checks and uncertainty

The [unmodified GRIM version](https://github.com/14cole/20261028_GRIM/tree/153e3a44f76f37cbc9c5ed317077da4fc6289f6e) runs automatic bounces on a 48-sector hull with 15, 93 and 36 axial cells on the taper, cylinder and ogive. Each fin has 9 chord cells, one cell through its thickness and 4 span cells on A or 6 on B. [Complex field captures](tabs.py) verify the **Solve the round body with GHOST** choice at every sample to 2 × 10⁻¹² m. It subtracts PO of the extracted bare hull from PO of the entire vehicle and adds GHOST of the bare hull. Both choices share the PO increment due to adding fins. [Extracted profiles](profiles.csv) record the axisymmetric geometry.

Codex built the [connected whole-surface reference](../R3) outside GRIM. F871 and S24 use 96 angular cells, 871 meridian intervals, 32 chord cells, one thickness cell and 264 shared root fluxes. Their 16 and 24 span cells give 87,840 and 89,952 quadrilaterals and 175,584 and 179,808 unknowns respectively. The [interior test](../../PO_REVIEW_15/R2/method.md) adds electric field equations at 192 sites inside the body at unit weight to each grid. The two fitted controls use the same surface equations, geometry and Q246 integration. Differences across all four measure numerical sensitivity. No measurement or absolute uncertainty bound is available.

- Level is 10 log₁₀(4π |F|²) dBsm for complex field amplitude F in meters. Signed errors subtract unweighted F871. The depth below the F871 azimuth peak is per elevation, polarization, drawing and field. Design tables group by B depth and give A depth separately. A miss is an absolute error strictly above 3 dB at any level.
- A level is **stable** when F871 and S24 differ by at most 0.5 dB. A comparison is **eligible** when both levels are stable and the two B minus A changes both exceed +0.5 dB or both fall below −0.5 dB. The eligible samples have dots in the change plot. Correct means the predicted direction agrees with F871. A size error subtracts the signed F871 change.
- **Cross** also requires every pairing of span levels to clear the same 0.5 dB floor, and span agreement within 0.5 dB and 5.59% in complex amplitude relative to F871 on total, bare and increment for each vehicle. The span grids share their bare solution.
- **Four eligible** requires the same eligibility and direction in the two fitted grids. **Four stable** adds the requirement that each drawing's four levels fit within 0.5 dB. **Four cross** starts with four eligible, requires the unweighted cross checks and all 16 pairings to clear the same directional floor. A fitted bare field is unavailable. These selections measure different sensitivities.

## Ranking

The denominator includes all sampled azimuths, so the 84 oblique four-cross comparisons represent 21 distinct directions with polarization. Seven of those 21 are wrong in both columns. The size columns count errors over 3 dB in the predicted change.

|Sample|Count|PO correct|Option correct|PO size misses|Option size misses|Agree|Both wrong|
|---|---:|---:|---:|---:|---:|---:|---:|
|Broadside, all|144|128|128|0|0|144|16|
|Broadside, eligible|96|92|92|0|0|96|4|
|Broadside, four cross|88|84|84|0|0|88|4|
|Oblique, all|288|188|196|172|168|248|76|
|Oblique, eligible|200|132|132|108|112|184|60|
|Oblique, cross|88|56|56|60|56|88|32|
|Oblique, four eligible|196|132|132|104|108|180|56|
|Oblique, four stable|80|48|48|40|36|72|28|
|Oblique, four cross|84|56|56|56|52|84|28|

On eligible oblique looks the option fixes eight directions and loses eight. Correct counts for PO and the option are 44 and 48 of 60 at −60° VV, both 36 of 48 at −60° HH, both 36 of 64 at +60° VV and 16 and 12 of 28 at +60° HH. Of the 60 joint reversals, 56 occur within 10 dB of B's cut peak. At the weakest four eligible oblique looks, over 20 dB down, both methods get the direction right and miss the size by over 3 dB every time.

[All changes and signs](change.csv) · [Counts](design.csv) · [By cut](design_cuts.csv) · [By depth](design_depth.csv)

### Can the two tab choices screen their own predictions?

Use only the predicted fields to accept a comparison. Assess the answer afterward against the 200 eligible oblique comparisons. The size floor requires both changes to exceed 0.5 dB in magnitude with a common sign. The next two tests add separate conditions to this floor.

|Rule|Used|Declined|Wrong direction|Correct and both sizes within 3 dB|
|---|---:|---:|---:|---:|
|Same sign|184|16|60|68|
|Same sign and size floor|164|36|52|60|
|Also agree within 0.5 dB on B minus A|96|104|32|40|
|Also agree within 0.5 dB on each level|64|136|16|32|
|Same sign and size floor on all three slopes|12|188|0|8|

The last test costs six tab predictions per drawing, accepts only three distinct oblique cases and still fails at 70° broadside. The level-agreement test also fails on the earlier hulls. It gives 8 wrong directions in 44 accepted on the original ogive taper, 8 in 56 on the [cone taper](../../PO_REVIEW_14/R4), 44 in 76 on the cylinder and 16 in 64 on the new hull. The 0.5 dB tests were carried into the new drawing without adjusting the thresholds.

[Rules](rules.csv) · [Rules by cut](rule_cuts.csv) · [Four hulls](history.csv.gz) · [Counts](history_counts.csv)

### Moving between slopes

Compare eligible looks common to each endpoint and the half slope. The reference switches preference on 76 of 132 oblique comparisons from the original taper. PO follows the correct direction at both ends of 28 of these 76 switches and the option does so at 44. From the cylinder the preference switches on 32 of 172, and each method follows only 4 of 32. Of the other 140, PO changes sign 96 times and the option 80.

At 25°/+60° VV the reference B minus A changes from −3.808 dB on the taper to +5.506 at half slope, then −3.972 on the cylinder. PO and the option correctly predict +4.610 and +4.736 in the middle and both miss the cylinder sign. At 55°/+60° HH on the new hull, the unweighted pair gives +2.798 and +2.395 dB while the fitted pair gives −0.402 and −0.142 dB. The tab gives −3.132 and −6.725 dB. That disagreement drops out of the four-control comparison.

[Original taper to half slope](tracking_taper.png) · [Cylinder to half slope](tracking_cylinder.png) · [Per-look shifts](tracking.csv.gz) · [Counts](tracking_counts.csv) · [By cut](tracking_cuts.csv) · [By depth](tracking_depth.csv)

## Absolute levels

Across the two vehicles all 288 broadside levels are within 3 dB of F871 for both choices. Of the 576 oblique samples, PO misses 280 and the option misses 300. Changing the bare field rescues 20 and spoils 40. At +60° HH the option raises the miss count from 100 to 112 out of 144. At −60° VV there are 48 misses in either column, with 16 gains and 16 losses hidden by the tie.

|Drawing and depth below peak|Samples|PO misses|Option misses|Gains|Losses|
|---|---:|---:|---:|---:|---:|
|A, 0 to <10 dB|344|60|84|4|28|
|A, 10 to <20 dB|76|64|68|4|8|
|A, 20 to 23.36 dB|12|8|12|0|4|
|B, 0 to <10 dB|372|108|108|0|0|
|B, 10 to <20 dB|56|36|24|12|0|
|B, 20 to 20.20 dB|4|4|4|0|0|

[All complex fields and levels](levels.csv.gz) · [Methods](methods.csv) · [By elevation and polarization](cuts.csv) · [By depth](depth.csv)

|Reference|A PO misses|A option|B PO misses|B option|Combined gain in passes|
|---|---:|---:|---:|---:|---:|
|F871|132|164|148|136|−20|
|S24|132|168|148|132|−20|
|Fitted, 16 span cells|132|140|140|128|+4|
|Fitted, 24 span cells|132|140|144|124|+12|

The sign of the pooled gain depends on the numerical control. The direction of the effect on each drawing persists. Twelve losses on A and eight gains on B persist across all four controls. Span gaps reach 3.278 dB on A and 1.106 dB on B, with 372 and 404 stable levels. The four-level ranges reach 5.941 and 4.259 dB. On each drawing 276 levels agree within 0.5 dB across all four controls. Of those the F871 miss counts move from 44 to 56 on A and 60 to 52 on B. Quarter-turn differences in tab totals stay below 0.00000004 dB.

## What the bare-field change leaves behind

The complex increment is the whole field minus the corresponding bare field. It includes changes on the hull as well as scattering from the fins. The shared PO increment misses F871 on 132/288 oblique samples on A and 192/288 on B. At broadside 88/144 and 64/144 increments miss even though **every total passes**.

At 0° azimuth, +60° elevation, HH, F871 on the bare hull is −40.099 dBsm (0.000 dB below that cut's peak). PO on A's extracted hull gives −44.772 dBsm (−4.673 dB). GHOST gives −46.246 dBsm (−6.146 dB, +25.18° phase difference). This bare discrepancy persists across the span check by construction. It leaves the absolute baseline uncertain. The two GHOST bare fields agree within 1.05 × 10⁻⁹ m.

A [sensitivity test](stress.py) holds both whole-surface fin increments fixed and gives them the same bare term from A's GHOST run. It reuses a tab field and cannot validate the solver independently. At 70°/+60° VV this substitution gives −4.892 and −5.040 dB on the two spans, preserving the sign. All 84 four-cross oblique comparisons keep their direction on both grids and 80 still clear the span and direction thresholds. They include all 28 joint failures.

[Bare A](A_bare.png) · [Bare B](B_bare.png) · [Increment A](A_increment.png) · [Increment B](B_increment.png) · [Components](parts.csv.gz) · [Counts](part_counts.csv) · [Depth](part_depth.csv)

[Bare substitution A](A_stress.png) · [B](B_stress.png) · [Fields](stress.csv.gz) · [Counts](stress_counts.csv) · [By cut](stress_cuts.csv) · [By depth](stress_depth.csv)

## Why the ranking can fail in two ways

For complex fields define the mean M = (A + B)/2 and difference D = B − A. The sign of the change follows the identity `|B|² − |A|² = 2 Re[D conj(M)]`. Changing either complex quantity can reverse the sign. Starting from each reference pair, [replace just D or just M](interference.py) with its tab value and reconstruct the fields M ± D/2. These are algebraic tests with a common phase origin. They do not represent new physical solves.

Of the 28 jointly wrong four-cross oblique samples, replacing D alone is sufficient and replacing M alone is insufficient on 8. Only M suffices on another 8. Either swap alone flips 4, and the remaining 8 require both swaps. The category counts are the same for both choices and each sample's classification persists across all four controls.

- At 70°/+60° VV the reference gives −6.095 dB. Substituting just the PO field difference gives +2.165 dB. Substituting just the PO mean gives −4.497 dB. The wrong sign survives the correct mean.
- At 45°/+60° VV the reference gives +3.672 dB. Substituting just the PO field difference gives +5.074 dB. Substituting just the PO mean gives −7.124 dB. The wrong sign survives the correct field difference.

[PO swaps](interference_po.png) · [Option swaps](interference_option.png) · [All levels and differences](interference.csv.gz) · [Counts](interference_counts.csv) · [By cut](interference_cuts.csv) · [By depth](interference_depth.csv)

**Method finding.** Agreement between the two choices cannot establish the direction of a design change. Both retain the same fin increment, and the common bare field can also change the interference. Extraction and field accounting passed the tested checks. This experiment identifies no new code defect. A useful test for future coupled calculations is to reproduce both the complex mean and the design difference at 45° and 70°, then check transfer on the other slopes.

## Reproduction and cost

Run `bash PO_REVIEW_16/R4/run.sh` from the review checkout. It extracts the pinned GRIM source into a temporary directory, runs six fresh tab solves and scores them against the archived R3 controls and three earlier hulls. Run `python -B PO_REVIEW_16/R4/check.py` to verify the archived calculations offline. Both commands leave GRIM unchanged.

|Drawing and choice|CPU seconds|Wall seconds|Peak MiB|
|---|---:|---:|---:|
|A PO|5.34|5.35|205|
|A option|106.76|111.84|1,562|
|B PO|5.76|5.83|207|
|B option|120.28|143.11|1,559|

[Timings](timing.csv) measure each successful tab call and result read in a separate Linux process, one BLAS thread, with other solvers sharing the machine. Peak RSS includes imports. The option added 215.94 CPU seconds for both drawings and raised peak memory by about 1.3 GiB per run. Two earlier B option attempts stopped at the GHOST live RAM gate during competing matrix jobs. The same call succeeded when memory was free. The table excludes those attempts. No budget check was bypassed.

Both extracted profiles have 44 sides and match the submitted piecewise linear meridian to 2.1 × 10⁻¹⁴ m. Redistributing disk rings by up to 12.7 mm changed PO by at most 4.18 × 10⁻¹⁷ m and changed no 3 dB decisions. These checks cover extraction and one disk remesh. They leave fin and hull resolution open.
