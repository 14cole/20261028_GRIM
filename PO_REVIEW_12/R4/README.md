# R4 · What the fixed-root comparison changes at 10 GHz

**On drawing A the GHOST option cuts misses from 124 to 100 in 404 samples passing the fixed-root screen, but loses ground at +60° HH and no oblique sample survives the full historical grid screen.**

[PO and the GHOST option](tab.png) · [Nine span cells](span9.png) · [Eighteen span cells](span18.png) · [Three reference grids](controls.png) · [Which 3 dB calls change](sensitivity.png) · [Fin-induced increment](increment.png)

Run `bash PO_REVIEW_12/R4/run.sh` from the review checkout. It scores the saved complex fields and regenerates the tables and plots. For the archive checks alone use `python -B PO_REVIEW_12/R4/check.py`. No new field solves are needed. Codex built the whole-surface reference and coupled triangular trials outside GRIM. Both use electric field integral equations on perfect conductors. Only the triangular trials use GHOST for the round end operators. The independent whole-surface solver has no GHOST operators or artificial axial interfaces. The numerical spreads cannot bound common errors. There are no measurements.

## Drawing and comparison

This is drawing A at 10 GHz. The 96 × 8 inch body has a closed base, 10 inch aft taper, cylinder and 24 inch tangent ogive. Four equal swept fins of 76.2 mm span and 5 mm tip thickness attach over stations 50.8 to 203.2 mm, starting at 12° and repeating every quarter turn. The nose points along +z, the phase origin is the aft center, azimuth runs from +x toward +y at 0° to 355° by 5°, elevation is −60°, 0° or +60° from the waterline. Each of the VV and HH cuts has 72 samples. All 432 are retained, with 108 distinct combinations under quarter-turn symmetry. The largest numerical level difference under a quarter turn in either tab run is below 0.000001 dB.

All levels are 10 log₁₀(4π |F|²) dBsm with complex amplitude F in meters. Signed differences subtract the finest fixed-root result, F871. Phase is the principal argument of the complex ratio. Depth is below F871's highest azimuth on the same elevation and polarization cut. A miss means an absolute difference strictly over 3 dB before rounding. No weak levels are omitted.

[Grid levels and spreads](controls.csv) · [Signed errors against every grid](levels.csv.gz) · [Counts and sensitivity](counts.csv) · [Broadside and oblique](regions.csv) · [Cuts](cuts.csv) · [Depth](depth.csv) · [Threshold switches on screened samples](sensitive.csv) · [Gains and losses](paired.csv) · [Paired cuts](paired_cuts.csv) · [Input files and costs](timing.csv)

## Reference sensitivity

The [fixed-root controls](../R2) have 96 angular cells, 32 cells along each root, 16 across each span and one across the thickness. The aft 68 meridian intervals, 264 physical root edges, all fin faces and integration settings remain fixed. F641, F756 and F871 use 641, 756 and 871 meridian intervals, giving 65,760, 76,800 and 87,840 panels respectively. F871 has 175,584 current unknowns. These labels use meridian interval counts, as in R2.

The primary screen requires a maximum level range of 0.5 dB across F641, F756 and F871. Adding the original 527-interval [Dense grid](../../PO_REVIEW_9/R5) gives the four-grid test. The expanded test adds the other six historical whole-surface controls, C, D, Order, Angle, [Q15 and Q20](../../PO_REVIEW_10/R7). Those ten levels include earlier changes of contour spacing, angular grid, integration and fin resolution. Some historical grids are coarse. Including them tests how far the comparison transfers to other numerical choices.

The [classification plot](sensitivity.png) separates an inside result on every tested grid, uniformly high or low misses, both high and low misses on different grids, and a mix of passes and misses. A threshold switch requires at least one sampled pass and at least one sampled miss. The first row of each polarization omits samples outside the primary screen. The other rows include every sample on the indicated set of grids. The historical D comparison counts the effect of changing the nominal grid while leaving the candidate untouched.

## Misses by cut and depth

Counts below use F871 throughout. The samples included change with the screen. The six cuts and two depth rows split the 404 primary samples in two different ways.

|Selection|Samples|PO|Option|T9|F9|T18|F18|
|---|---:|---:|---:|---:|---:|---:|---:|
|−60° HH|68|28|20|24|44|36|44|
|−60° VV|72|36|12|8|36|8|4|
|0° HH|72|0|0|0|0|0|0|
|0° VV|72|0|0|0|0|0|0|
|+60° HH|68|36|48|40|52|48|64|
|+60° VV|52|24|20|4|24|16|12|
|0 to under 10 dB down|368|116|84|56|128|80|96|
|10 to under 20 dB down|36|8|16|20|28|28|28|
|**Primary**|**404**|**124**|**100**|**76**|**156**|**108**|**124**|
|Four grids|300|84|56|24|92|48|56|
|Ten grids|144|0|0|0|0|0|0|
|No screen|432|148|128|96|180|128|140|

No whole return is deeper than 18.26 dB below its cut peak. The ten-grid screen retains only broadside, where even the largest absolute discrepancies are 0.636 dB for PO, 0.976 for the option and 0.225 for any triangle case. At oblique elevations the spread across ten references is at least 4.40 dB. Even holding the 404 primary samples fixed, changing the comparison point from the historical D grid to F871 changes PO misses from 188 to 124 and option misses from 160 to 100. These shifts come entirely from the reference.

The option recovers 52 PO misses and loses 28 passes against F871. It increases absolute error on 220 of 404 samples. Requiring the gain or loss against **each** of the three primary grids gives 44 gains and 28 losses. On the primary samples PO always has 36 high and 88 low misses. The option has 24 high and 76 low misses on all three grids plus eight cases that depend on the grid. At 35° azimuth, −60° HH, the option gives −27.700 dBsm against −24.846 dBsm at 3.489 dB depth with 0.452 dB spread. The signed errors move from −3.306 through −3.046 to −2.854 dB. That look and 75° on the same cut account for all eight after quarter turns. The only remaining switches on the primary screen are F9 at 60° and F18 at 35° on this same cut and their quarter turns.

|Azimuth|Elevation|Pol|F871 dBsm|Depth dB|Spread dB|PO dBsm|PO Δ dB|Option dBsm|Option Δ dB|
|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
|80°|−60°|VV|−26.871|7.534|0.208|−31.724|−4.853|−27.685|−0.814|
|5°|+60°|HH|−38.100|15.116|0.213|−38.492|−0.392|−43.825|−5.725|
|0°|0°|HH|17.640|1.780|0.005|17.982|+0.342|18.431|+0.791|

Relative to PO the gains and losses for T9, F9, T18 and F18 are 88/40, 52/84, 80/64 and 60/60. Flipping the T9 diagonals alone gains 28 passes and loses 108. Doubling the span resolution gains 28 and loses 60 with original diagonals, but gains 72 and loses 40 with reversed diagonals. At 5° azimuth, +60° HH in the table, T9 gives −33.615 dBsm (+4.485 dB) and F18 gives −22.428 dBsm (+15.672 dB). Selecting T9 by its low miss count here would rely on this particular geometry and grid. Even T9 differs by over 0.5 dB on 216 of 404 samples.

## What the tab changes

[Every increment and bare comparison](increment.csv) · [Regional totals](inc_regions.csv) · [Elevation and polarization](inc_cuts.csv) · [Depth](inc_depth.csv)

For complex fields, define the tab increment as PO on the whole vehicle minus PO on the tab's extracted bare body. Independently reconstruct it as the tab option minus GHOST on that same extracted body. The two results agree to 2 × 10⁻¹² m over all 432 samples. The tab's change between methods is confined to the bare term.

For each reference grid, subtract its own closed bare hull field from the total to recover the change due to fitting the fins, including the change in hull currents. Check this against the sum of the four sectors and the separate arm and wall terms. The increment here represents an entire change of assembly. It cannot isolate radiation from the fin faces alone. The tab's extracted bare geometry differs from the reference shell, so differences in the increments can include that extraction.

Take the difference between the tab and reference increments in complex units, then add the bare-field difference. The sum recovers the complete field difference on each grid. A larger increment discrepancy means the magnitude of this first difference exceeds the magnitude of the bare difference on each of the three grids. These magnitudes can interfere, so they do not add in dB. The increment plots use 10 log₁₀(4π |increment|²) in dBsm. Their depth and 0.5 dB screen refer to that increment separately. The joint screen requires all three level ranges, bare, increment and total, to meet 0.5 dB.

On the 168 oblique samples passing the joint screen, the tab increment alone misses by over 3 dB on 104. Its complex discrepancy exceeds that of the option's bare field on 152 of 168 on all three grids. The root mean square complex discrepancy against F871 falls from 5.929 to 1.311 mm on the bare hull and from 12.271 to 9.965 mm on the assembly. The shared increment discrepancy is 9.892 mm. Whole misses fall from 88 to 52, with 44 gains and eight losses.

At broadside all 144 totals pass even though the increment alone misses on 100. At 0° azimuth and elevation, HH, the tab increment is −2.854 dBsm against −20.796 dBsm (+17.942 dB, depth 26.030 dB, spread 0.027 dB). Both totals still fall within 0.8 dB as shown above. Across this region, improving the bare field discrepancy from 168.276 to 31.085 mm increases the whole discrepancy from 162.743 to 168.525 mm in root mean square terms.

This identifies a limit of the bare-field replacement. The remaining change from fitting fins warrants testing on independently refined fin and root meshes. Neither an implementation defect nor a validated remedy follows from the ranking on this single drawing.

## Compared methods and cost

The [tab fields](../../PO_REVIEW_8/R2/tab.py) come from GRIM at [153e3a44](https://github.com/14cole/20261028_GRIM/tree/153e3a44f76f37cbc9c5ed317077da4fc6289f6e) on 14,752 triangles with automatic bounces. The option is **Solve the round body with GHOST**. It retains PO on the vehicle and replaces a complex bare estimate. The [coupled triangular trials](../../PO_REVIEW_10/R2) share current across the fin roots and join a triangulated band to GHOST's round end operators. T and F denote original and reversed fin diagonals in the triangles, with 9 or 18 span cells. They share the reversed wall, 18 cells along each root, three across the thickness and 168 root edges, with 733 end intervals through ±40. All methods target the same drawing. The polygonal surface, interpolation on warped faces and root sampling differ between numerical methods.

|Method|CPU seconds|Process peak MiB|Run scope|
|---|---:|---:|---|
|PO|6.13|2,027|Three frequencies|
|GHOST option|160.22|2,027|Three frequencies|
|T9|313.14|3,005|7,632 band triangles|
|F9|313.43|2,991|7,632 band triangles|
|T18|511.81|4,553|10,656 band triangles|
|F18|520.70|4,541|10,656 band triangles|

The tab batch covered 3, 5 and 10 GHz and both settings share a process high-water mark. Turning on the option added 154.08 CPU seconds to the batch. The coupled runs each cover just 10 GHz, including the ±32 check. Doubling span cells added 198.67 CPU seconds and about 1,548 MiB with the original diagonals, or 207.27 seconds and 1,550 MiB with reversed diagonals. These are archived timings under shared load and include different work. The current scoring script does no solver work.

The F871 reference took 218.48 CPU seconds, 236.35 wall seconds, 1,225 MiB peak memory and 8.28 GB of disk for the stored factors. [R2](../R2) gives the other reference costs.
