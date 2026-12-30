# R2 · Fin-face refinement at 10 GHz

**Doubling the span cells removed every fin edge longer than half a wavelength and cut diagonal shifts over 3 dB from 184 to 136 of 288 oblique samples, yet the RMS complex field shift grew by 57%.**

[Fin diagonals at 9 span cells](coarse_full_10.png) · [18 cells](fine_full_10.png) · [Refinement with original diagonals](original_full_10.png) · [Reversed](reversed_full_10.png) · [All paired shifts](shifts.csv) · [Depths](by_depth.csv) · [Costs](cost.csv)

Run `bash PO_REVIEW_10/R2/run.sh` in the review checkout. It rebuilds two 10 GHz fields and compares the archived [Round 9 fixed-wall cases](../../PO_REVIEW_9/R2/wall) and [independent whole-surface solutions](../../PO_REVIEW_9/R5). Run `python -B PO_REVIEW_10/R2/check.py` to verify the saved data without rerunning the solvers. Codex built both numerical solvers outside GRIM. The coupled solver uses GHOST for the round ends and triangular currents across the fin junctions. The independent implementation uses quadrilateral currents on the entire conductor with no GHOST operators or seam constraints. Neither provides a measured error bound.

## What changed

The [96 × 8 inch PEC rocket](../../PO_REVIEW_9/R1/README.md) has a 24 inch tangent ogive and a 10 inch aft taper. Four swept fins at 12°, 102°, 192° and 282° have 76.2 mm nominal span and 5 mm tip thickness. The roots span stations 50.8–203.2 mm. The circular interfaces at 38.1 and 215.9 mm retain three rows of wall triangles between each interface and the nearby end of the root. The modal calculation has 733 meridian intervals, a ±40 cap and a ±32 check. All integrations use [the same high-order solver settings](../../PO_REVIEW_8/R2/solve.py).

I used the reversed wall from Round 9 throughout. This preserves the earlier C → D comparison when only the fin diagonals change. Here **original** and **reversed** always describe the fins. Each fin has 18 cells along the root, three through the thickness and either nine or 18 from root to tip. At 18 span cells, the [geometry check](check.py) recovers all 1,512 bisected parent panels and the opposite edge midpoints, unchanged 216 tip panels, all 4,176 wall triangles in the same order and all 168 physical root edges. Changing the fin diagonals leaves the vertices fixed. The slight panel warp changes the linear interpolation between them.

|Span cells|Band triangles|Band currents|Fin triangles|Longest fin edge, original / reversed|Diagonals above λ/2, original / reversed|
|---|---:|---:|---:|---:|---:|
|9|7,632|11,544|3,456|14.435 / 21.195 mm|0 / 936|
|18|10,656|16,080|6,480|8.643 / 14.581 mm|0 / 0|

At 10 GHz half a wavelength is 14.990 mm. The maximum distance of closest approach between the two diagonals of any fin panel falls from 0.002410 to 0.001251 mm. [All panels](panels.csv) · [Area, diagonal length and warp](geometry.csv)

![Span subdivisions and diagonal choices on one fin side, with diagonals above half a wavelength in orange](faces.png)

## Sensitivity to diagonals and spacing

Azimuth runs from +x toward +y at 0°–355° by 5°. Elevation is −60°, 0° or +60° from the waterline with the nose on +z. Both VV and HH are included. Each of the four 90° sectors repeats, leaving 72 distinct oblique and 36 distinct broadside samples. A level is 10 log₁₀(4π |F|²) dBsm for a field F in meters. Signed shifts use the second level minus the first, and depth is below the first level's peak on the same elevation and polarization cut. Counts include all weak levels and use absolute shifts strictly above 3 dB before rounding.

[Each elevation](by_cut.csv) · [Polarization](by_pol.csv) · [RMS field change](by_region.csv) · [Which looks improved](sensitivity.csv) · [Threshold counts](coverage.csv)

|Oblique change|Over 3 dB, VV / 144|Over 3 dB, HH / 144|Median / maximum absolute shift, dB|RMS field shift, mm|
|---|---:|---:|---:|---:|
|Fin reversal, 9 span cells|80|104|4.003 / 16.139|18.722|
|Fin reversal, 18 span cells|44|92|2.639 / 16.095|29.357|
|9 to 18 cells, original|60|80|2.860 / 12.052|24.976|
|9 to 18 cells, reversed|92|96|4.107 / 21.501|23.270|

Refinement brought 68 oblique pairs within 3 dB of each other and put 20 outside. The absolute difference increased on 140/288. All 48 net gains came at −60° elevation. At +60° both grids had 36 VV and 56 HH shifts over 3 dB. The refined oblique VV field change fell from 14.389 to 8.477 mm RMS, but HH grew from 22.225 to 40.642 mm. The HH median absolute level change also increased from 4.433 to 6.039 dB. This measures numerical stability only.

|Depth below original cut peak|9 cells, over 3 dB / all|18 cells, over 3 dB / all|
|---|---:|---:|
|0 to under 10 dB|148 / 372|44 / 332|
|10 to under 20 dB|32 / 56|92 / 100|
|20 to under 30 dB|4 / 4|0 / 0|

Depth is computed separately on each original grid. There are no shifts over 3 dB among 144 broadside samples. At broadside the largest shift from flipping the fins fell from 0.168 to 0.051 dB. Raising the cap from ±32 to ±40 shifted the [refined original](cap_full_10.png) by at most 0.00525 dB and the [refined reversed](cap_reversed_full_10.png) by at most 0.00223 dB across all samples.

## Why the 3 dB count is insufficient

|Az / el, pol|9 cells, original → reversed dBsm (Δ dB)|18 cells, original → reversed dBsm (Δ dB)|18 original depth, dB|Coupled / independent range, dB|
|---|---:|---:|---:|---:|
|65° / 0° HH|+17.018 → +16.850 (−0.168)|+17.036 → +17.014 (−0.022)|2.516|0.213 / 0.162|
|55° / −60° VV|−21.227 → −17.220 (+4.007)|−21.293 → −21.182 (+0.112)|2.539|4.978 / 5.961|
|65° / −60° HH|−18.105 → −34.243 (−16.139)|−26.042 → −12.742 (+13.300)|12.743|21.502 / 9.210|
|35° / +60° HH|−29.745 → −22.204 (+7.541)|−34.749 → −18.654 (+16.095)|16.561|16.096 / 20.617|

At 55°/−60° VV the two new meshes agree closely. The wider control sets still disagree. The four fresh levels, covering two diagonals and two mode limits, span at most 0.5 dB on only 28 oblique samples, or seven distinct looks. Adding the corresponding four nine-cell levels drops this count to zero. The full 25-level screen adds the new four levels to the [21 earlier triangle controls](../../PO_REVIEW_9/R2/wall). It qualifies all 144 broadside samples and zero obliques. So does the independent [five-grid quadrilateral screen](../../PO_REVIEW_9/R5). Ranges measure sensitivity to these choices. Absolute uncertainty is unknown.

The [root current check](root.csv) compares complex flux coefficients on the same 168 edges, weighted by the inverse square root of edge length. Across the 72 distinct oblique samples, the norm of the root change under diagonal reversal increased by a factor of 2.67. The leading singular vector accounted for 26.0% of the squared change at nine cells and 70.4% at 18. The reduced matrix condition estimate for the original mesh rose from 3.65 × 10⁵ to 4.25 × 10⁶ while all solve residuals remained below 1.7 × 10⁻¹⁴. This suggests testing sensitivity to the integral equation and frequency around 10 GHz. These data alone do not identify a resonance or prove a coding defect.

## Independent comparison and cost

[Whole D and both refined meshes](independent_full_10.png) · [Tab comparisons](tab_full_10.png) · [Signed levels and ranges](levels.csv) · [Depth groups](bands.csv) · [Totals](by_run.csv) · [Per cut](cuts.csv)

The independent nominal D uses 40,320 quadrilaterals and 80,544 currents. The tab used 14,752 triangles for PO and **Solve the round body with GHOST**. At 65°/0° HH, D gave +16.941 dBsm at 2.472 dB below peak. PO gave +17.538 (+0.597 dB), the option +17.920 (+0.979), refined original +17.036 (+0.096) and refined reversed +17.014 (+0.073). Against D on the 144 screened samples all methods gained and lost zero 3 dB passes. The refined grids' worst absolute differences were 0.175 and 0.157 dB. Including the unresolved samples gives 208 PO, 180 option, 124 refined original and 164 refined reversed differences over 3 dB. Those totals cannot rank physical accuracy.

|Run|CPU seconds|Elapsed seconds|Process peak MiB|
|---|---:|---:|---:|
|9 original|313.14|310.67|3,005|
|9 reversed|313.43|477.06|2,991|
|18 original|511.81|564.48|4,553|
|18 reversed|520.70|586.18|4,541|

Refinement added 198.67 and 207.27 CPU seconds, each with about 1,550 MiB more peak memory. The two new runs used one worker each under concurrent load. The repeat command runs them in sequence. I would retain the broadside comparison only. More span cells by themselves do not produce a dependable oblique reference on this drawing.
