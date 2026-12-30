# R7 · Ranking eleven spans on a new nose

**On 1,525 eligible single-look comparisons among four withheld spans, PO chose the correct direction 78.2% of the time, the GHOST option 84.2% and the connected band 100%, but the absolute-level screen excluded 1,715 other comparisons.**

[Every level](levels.csv.gz) · [Every paired change](pairs.csv.gz) · [Scores](rates.csv) · [Sector and polarization](sectors.csv) · [Physical step](steps.csv) · [Predicted margin](thresholds.csv) · [Absolute misses by depth](depth.csv) · [Changes by depth](weak.csv) · [Coverage and paired changes](paired.csv) · [Paired cuts](paired_cuts.csv) · [Timing](cost.csv)

Run `bash PO_REVIEW_8/R7/run.sh` from the review checkout. Codex built the whole-conductor reference and reduced band solver outside GRIM, using GHOST operators for the latter. The tab is [153e3a44](https://github.com/14cole/20261028_GRIM/tree/153e3a44f76f37cbc9c5ed317077da4fc6289f6e) with automatic bounces. The option is **Solve the round body with GHOST**, the [bare-body substitution](../R2). This study uses a single new scale family and frequency. It cannot establish accuracy on unrelated drawings or on a full-size asymmetric vehicle.

## Design and uncertainty

The 3 GHz PEC body is 240 mm long, 48 mm in diameter, with a 60 mm taper starting at 16 mm radius, a cylinder to station 156 mm and a conical nose. Four fins begin at 12° in 90° increments. Roots span stations 12 to 48 mm, tip stations 5 to 27 mm, tip thickness 3 mm. The 11 spans are 14 to 34 mm in steps of 2. I reserved 28 through 34 mm for a finer check. At this size the body is only 2.4 wavelengths long.

The +z axis is the nose. Azimuth runs from +x toward +y. I computed 0° through 89° at 1° increments, one period of the ideal geometry. Elevations −60°, 0° and +60° from the waterline, VV and HH. For an average of width w I integrated linear power from each azimuth to that azimuth plus w with trapezoidal endpoint weights, then converted to dB. Extending the sampled sector periodically assumes symmetry in the numerical estimates. [Excluding windows that wrap](nowrap.csv) gives 887/1,015 correct for PO and 938/1,015 for the option at 30°. Looks, overlapping averages and pairs sharing a design are correlated.

The [initial whole-conductor runs](family.py) include electric field and combined field solutions at grid 3 and both diagonals of grid 2. The [finer check](refine.py) uses both formulations at grid 4 and both diagonals of grid 3. The nominal result is electric field at the finest grid in each set. The fine set uses 5,472 to 5,920 triangles for the nominal levels. The tab uses 3,040 to 3,200 on those four spans. The external band uses a separate wall strip, physical connections and two modal end sections through ±8. The whole reference and band share some integral kernels. Absolute uncertainty remains unknown.

For each smaller and larger span, both levels must span at most 0.5 dB across the six whole solutions. The six corresponding changes must have one strict sign. For the four held spans this leaves 1,525 of 3,240 single-look pairs. Of the exclusions, 1,677 failed the level screen and another 38 had ambiguous direction. Requiring [nonoverlapping level ranges](disjoint.csv) leaves 974. PO ranked 845, option 922 and band 3 all 974 correctly. A prediction of zero gets no credit. The high rates below apply only to the screened cases.

## Held-back results

|Power average|Eligible|PO correct|Option correct|Band 3 correct|Two-grid rule correct / issued|
|---|---:|---:|---:|---:|---:|
|Single|1,525|1,193|1,284|1,525|1,314 / 1,314|
|2°|1,525|1,200|1,297|1,523|1,315 / 1,315|
|5°|1,527|1,197|1,291|1,527|1,321 / 1,321|
|10°|1,528|1,227|1,312|1,524|1,322 / 1,322|
|30°|1,551|1,306|1,416|1,545|1,326 / 1,326|

On eligible single looks, PO ranked 590/773, 400/509 and 203/243 correctly for 2, 4 and 6 mm changes. The option ranked 638, 433 and 213 correctly. A large predicted change alone was unreliable. For predicted margins at least 1 dB PO was right on 88/182 and the option on 20/43. At least 3 dB left 36/64 for PO and zero qualifying pairs for the option. The initial set of 21 development pairs yielded 1,505/3,501 and 2,440/3,501 for PO and option, compared with 714/902 and 803/902 for the six held pairs under that same coarser screen. The other 28 pairs cross the two span groups and are reported separately.

**Trial decision rule.** Use the band 3 direction only where the band 2 and 3 changes have the same sign and the band 3 magnitude reaches both 0.05 dB and twice the magnitude of their disagreement. Otherwise leave the pair undecided. The rule uses no reference at prediction time. It declined 211 of the 1,525 eligible single looks, including none that band 3 actually got wrong. Across all 3,240 it made 2,619 calls. Of these 1,305 could not be checked under the primary screen. This is a conditional research result. There is no similarly supported cutoff for PO or the tab option.

|Single-look cut|Eligible|PO right|Option right|Rule issued and right|
|---|---:|---:|---:|---:|
|0° VV|538|413|502|500|
|0° HH|538|469|465|500|
|+60° HH|449|311|317|314|
|−60° VV, −60° HH, +60° VV|0|—|—|—|

**Secondary check on matched changes.** After seeing the empty sectors, I also tested whether the six changes themselves have one sign and a range no greater than 0.5 dB, without requiring stable endpoint levels. This can cancel common errors. It is weaker evidence for the levels. It covers 3,074 single-look pairs. PO got 2,102 right, option 2,397, band 3 all 3,074 and the rule 2,608 out of 2,608 issued. At −60° HH the option was right on only 123/501 versus PO's 354/501. At +60° VV the option got 449/507 versus PO's 173/507. At 30° width band 3 got 3,061/3,073 correct and the rule retained 2,633, all right. A universal ranking claim would conceal the sector dependence.

## Example and levels

[Change from 28 to 34 mm, single](delta_0deg_3.png) · [5°](delta_5deg_3.png) · [30°](delta_30deg_3.png)

At 76° azimuth, +60° HH, the six whole solutions predicted an increase of 0.111 to 0.176 dB from 28 to 34 mm. The nominal change was +0.116 dB. PO predicted −16.060 dB, the option −0.171 and band 3 +0.113. Differences in parentheses subtract the nominal whole level, in dB.

|Span, tab / whole / band 3 triangles|Whole dBsm|Depth / range dB|PO dBsm (Δ)|Option dBsm (Δ)|Band 3 dBsm (Δ)|
|---|---:|---:|---:|---:|---:|
|28 mm, 3,040 / 5,472 / 1,648|−23.421|3.359 / 0.483|−42.499 (−19.078)|−32.338 (−8.917)|−23.391 (+0.030)|
|34 mm, 3,200 / 5,920 / 1,808|−23.305|3.801 / 0.420|−58.559 (−35.254)|−32.509 (−9.204)|−23.278 (+0.028)|

Of 2,160 held single levels, PO, option and band 3 differed by over 3 dB from nominal on 1,636, 1,077 and zero. The 1,077 passing the level screen were all less than 10 dB below the corresponding nominal azimuth peak. PO missed 553, option 354 and band 3 zero. Band 3 gained 553 passes and lost none versus PO, while increasing absolute error on two. The raw table retains weaker and unsettled samples. A correct ordering does not imply a correct level.

Level and signed difference by span in mm · [14](look_14mm_3.png) · [16](look_16mm_3.png) · [18](look_18mm_3.png) · [20](look_20mm_3.png) · [22](look_22mm_3.png) · [24](look_24mm_3.png) · [26](look_26mm_3.png) · [28](look_28mm_3.png) · [30](look_30mm_3.png) · [32](look_32mm_3.png) · [34](look_34mm_3.png)

## Cost

All eleven runs together used 89.23 CPU seconds for PO, 135.08 for the option, 35.56 for band 3 alone and 51.57 for both grids. That last choice saves 37.66 seconds versus PO but includes abstentions. The per-span processes shared a cumulative high-water mark. On 34 mm I repeated each choice in a fresh single-worker process, checking its complex fields. [PO](isolated_po.csv) took 7.76 CPU seconds and 119.7 MiB, [option](isolated_option.csv) 12.04 seconds and 228.8 MiB, and the [two grids](isolated_rule.csv) 5.31 seconds and 232.0 MiB. The two-grid check uses 112.3 MiB more than PO there. Input preparation and output include file handling in the tab runs. No time for plotting is included.
