# R6 · Does the better solver choose the right design?

**Both coupled grids ranked 404 of 408 eligible 5 GHz single looks correctly on the fine reference, but they agreed on the wrong direction at a repeated 0.257 dB change.**

[3 GHz](pair_3.png) · [5 GHz](pair_5.png) · [5 GHz fine](pair_5_fine.png) · [All paired levels](pairs.csv.gz) · [Scores](rates.csv) · [Elevation and polarization](sectors.csv) · [Depth](depth.csv)

Run `bash PO_REVIEW_9/R6/run.sh` in the review checkout. This rescores the saved fields. Codex built the coupled solver and the independent whole-surface quadrilateral reference outside GRIM. See [A, original](../R1/README.md), [B, second design](../R4/README.md) and the separate fine checks for [A](../R1/refined/README.md) and [B](../R4/refined/README.md). This tests a single change of drawing. Both use the same 96 × 8 inch PEC hull, with different fin orientation, span, sweep, tip offset and thickness. It cannot isolate the contribution of each parameter.

## Comparison

The quantity of interest is B minus A in dB. An error subtracts the nominal whole-surface change. A correct direction requires the same strict sign. The nose is on +z. Azimuth runs from +x toward +y at 0°–355° by 5°, elevation −60°, 0° or +60° from the waterline, VV and HH. Each sample counts four times under symmetry. For an average, integrate linear power on each design from the indicated azimuth forward by 5°, 10° or 30°, with half endpoint weights, wrapping through 360°, then convert to dBsm. The data do not resolve a 2° average. The windows overlap.

I applied [Round 8's ranking screen](../../PO_REVIEW_8/R7/README.md). Each endpoint must span at most 0.5 dB over the six R1 and R4 controls, and all matched grid changes must have one sign. The separate fine screen at 5 GHz uses the four finer meshes and integration settings on each drawing. Nominal remains D. The more restrictive disjoint test requires every pairing of the two sets of levels to give the same direction. Neither screen bounds absolute physical uncertainty. The results have no measured reference.

|GHz, screen|Window|Eligible / 432|PO correct|GHOST option|Reduced|Denser|Two-grid rule correct / issued|
|---|---|---:|---:|---:|---:|---:|---:|
|3, six grids|Single|420|292|296|420|420|408 / 408|
|3|5°|428|304|328|428|428|408 / 408|
|3|10°|432|280|304|432|432|412 / 412|
|3|30°|432|260|320|428|432|396 / 396|
|5, six grids|Single|200|144|152|200|200|196 / 196|
|5|5°|216|176|184|216|216|212 / 212|
|5|10°|260|208|212|260|260|240 / 240|
|5|30°|332|204|220|324|328|268 / 268|
|5, four finer grids|Single|408|296|304|404|404|388 / 392|
|5, fine|5°|424|308|316|420|424|408 / 408|
|5, fine|10°|420|300|312|416|416|392 / 396|
|5, fine|30°|424|262|280|416|420|360 / 360|

The two-grid rule applies the previous settings to the reduced and denser grids. It issues the denser sign if both agree and the denser change reaches both 0.05 dB and twice the absolute disagreement. It made 416 single-look calls at 5 GHz, of which 24 could not be judged even under the finer screen. It made four incorrect calls among the other 392. Requiring disjoint ranges preserves the reversal, with 388 correct out of 392 issued on 404 eligible comparisons.

## Where the rule fails

At 5 GHz, 30° azimuth, −60° elevation HH, the independent nominal levels are 3.292 and 11.083 dB below their respective cut peaks. Their four-grid ranges are 0.071 and 0.117 dB. The possible change over all grid combinations is +0.257 to +0.445 dB. Every combination ranks B higher. The failure repeats at 120°, 210° and 300°.

|Method, A / B mesh|A dBsm (error dB)|B dBsm (error dB)|B − A dB|Change error dB|
|---|---:|---:|---:|---:|
|Whole D, 40,320 / 40,920 panels|−28.414|−28.157|+0.257|0|
|PO, 14,752 / 15,072 triangles|−34.851 (−6.436)|−25.578 (+2.579)|+9.273|+9.016|
|Tab GHOST option, same inputs|−33.499 (−5.084)|−26.294 (+1.863)|+7.204|+6.947|
|Reduced, 3,136 / 3,360 band triangles|−28.211 (+0.203)|−28.368 (−0.211)|−0.157|−0.414|
|Denser, 4,896 / 5,168 band triangles|−28.266 (+0.148)|−28.495 (−0.338)|−0.229|−0.486|

Both coupled levels are close individually. Their errors have opposite signs, so the change reverses. Both tab choices recover the sign while overstating the amount. The 5 GHz fine single-look errors in the change exceeded 3 dB on 172 PO, 160 option, eight reduced and zero denser samples. In depth groups below 10, 10 to under 20 and 20 to under 30 dB, using the deeper endpoint, respective counts were 60/92/20, 52/88/20, 0/8/0 and 0/0/0. Groups contain 276, 112 and 20 samples. Reduced gained 164 passes and lost none versus PO, though its absolute change error grew on 16. At 3 GHz the reduced grid gained 172 passes and lost none.

As an exploratory check after seeing the reversal, a 0.5 dB minimum predicted change on the denser grid retained 328/420 single looks at 3 GHz and 312/408 at 5 GHz on the fine screen. All retained directions were correct on these same drawings. This discards many valid calls and needs testing on new shape pairs before use as a cutoff.

## Cost

Adding this comparison requires no new field solves. Summing the archived [A times](../R1/timing.csv) and [B times](../R4/timing.csv) across both frequencies and designs gives 17.98 CPU seconds for PO, 108.51 for the tab option, 86.39 for reduced, 348.29 for denser and 434.68 for both coupled grids. Sequential process peaks were 199, 1,729, 603, 1,474 and 1,474 MiB respectively. The A tab runs batched both frequencies, B ran them separately. The additional denser calculation improves change magnitude, but agreement between both grids still cannot certify a small ranking.
