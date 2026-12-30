# R2 follow-up · Which part of the mesh still matters at 10 GHz?

**Reversing the three-row mesh in stages moved 0 of 288 oblique samples by over 3 dB on the outer strips, 112 on the inner wall and 184 on the fins.**

[Levels and signed changes](overview_full_10.png) · [Inner wall](inner_full_10.png) · [Fins](fins_full_10.png) · [PO and tab option](tab_full_10.png) · [Every pair](stages.csv) · [Depth groups](stage_depth.csv) · [Every level and range](levels.csv) · [Timings](cost.csv)

Run `bash PO_REVIEW_9/R2/wall/run.sh` from the review checkout to rebuild this one additional field solution using the saved [R2](../README.md), [strips](../strips) and [Round 8](../../../PO_REVIEW_8/R2) controls. Codex built this coupled full-wave electric field integral equation solver outside GRIM using GHOST for the round ends. The comparisons here all share that solver. Absolute reference uncertainty remains unknown.

## Three changes, one at a time

The PEC rocket measures 96 × 8 inches with four swept fins at 12°, 102°, 192° and 282° on the aft taper. The nose points along +z. The calculation uses 733 meridian intervals, modes through ±40, high integration, 7,632 band triangles, 11,544 band current unknowns and 168 root edges. Each of the two 12.7 mm strips between the roots and round interfaces has three axial rows. See the [unwrapped wall](../strips.png).

Start with the original diagonals (A). Reverse only the outer strips (B), add the intervening wall (C, the [new solve](fields_6_10_16_s3_wall.npz)), then add the fins (D). D corresponds to the final state called C in the earlier strip report. The [checks](check.py) verify 1,152, 3,024 and 3,456 triangles change in sequence and no vertex moves.

At 10 GHz, half a free-space wavelength is 14.990 mm. The wall panels stay planar with longest diagonal 10.890 mm. Among 1,728 fin panels, reversing diagonals takes the longest from 14.435 to 21.195 mm and puts 936 over half a wavelength, up from zero. The maximum distance of closest approach between the two diagonals of a fin panel is 0.002410 mm. This small warp allows a slight change in the interpolated surface. [All panel measurements](panels.csv)

![One side of the first fin, with diagonals longer than half a wavelength in orange](face.png)

## Changes in level and complex field

Azimuth runs from +x toward +y, 0° to 355° by 5°, with elevations −60°, 0° and +60° up from the waterline and both VV and HH. Four 90° sectors repeat. There are 288 oblique samples and 144 at broadside. Each pair uses second minus first, with depth below the first level's azimuth peak for the same elevation and polarization. Counts include all weak returns and use absolute changes strictly over 3 dB. The counts depend on order and do not add.

|Oblique comparison|Over 3 dB, VV / 144|Over 3 dB, HH / 144|Median / maximum absolute change, dB|RMS field change, mm|
|---|---:|---:|---:|---:|
|A → B, strips|0|0|0.119 / 2.838|0.986|
|B → C, inner wall|36|76|1.594 / 15.237|7.510|
|C → D, fins|80|104|4.003 / 16.139|18.722|
|A → D, all|92|100|4.004 / 14.807|19.783|

For A → C the entire wall moved 96 over 3 dB. All 144 broadside samples stayed within 0.169 dB at each individual step. The inner wall and fin steps separately crossed 3 dB on 84 and 148 of the 192 oblique samples that crossed overall. Twelve crossed overall without crossing at any individual step, and 40 crossed at a step without crossing overall. [By polarization](stage_polar.csv) · [All comparisons](by_stage.csv)

The three complex field changes sum to D minus A. Projecting each change onto that total across all oblique samples gives 2.26%, 10.66% and 87.07%, using the real part of the complex inner product divided by the squared norm of the total change. The fin projection is 97.14% for VV and 83.40% for HH. These are signed contributions to this particular mesh change. They cannot tell us which mesh is more accurate. [Complex field statistics](field.csv) · [Root current changes](root.csv)

|Depth below the first peak, dB|B → C over 3 dB / all|C → D over 3 dB / all|
|---|---:|---:|
|0 to under 10|72 / 364|148 / 372|
|10 to under 20|32 / 60|32 / 56|
|20 to under 30|4 / 4|4 / 4|
|30 to under 40|4 / 4|0 / 0|

## Examples and limits

The overview and example table use A as the baseline for all signed differences and depths. Levels are 10 log₁₀(4π |F|²) dBsm with complex field F in meters. Range is the maximum minus the minimum of 21 coupled values, eight three-row and four two-row levels at caps ±32 and ±40 plus nine earlier controls from Round 8.

|Az / el, pol|A dBsm|Depth / range dB|B dBsm (Δ dB)|C dBsm (Δ dB)|D dBsm (Δ dB)|
|---|---:|---:|---:|---:|---:|
|65° / 0° HH|+17.022|2.486 / 0.202|+17.022 (+0.001)|+17.018 (−0.003)|+16.850 (−0.172)|
|45° / +60° HH|−25.157|3.005 / 16.436|−25.141 (+0.016)|−24.869 (+0.288)|−35.169 (−10.012)|
|10° / +60° VV|−54.305|31.026 / 16.927|−53.958 (+0.347)|−38.722 (+15.583)|−40.898 (+13.407)|
|65° / −60° HH|−22.620|6.357 / 16.139|−22.596 (+0.024)|−18.105 (+4.515)|−34.243 (−11.623)|

At 65°/−60° HH, changing the fins after reversing the wall shifts the level by −16.139 dB. The 14,752-triangle PO result with automatic bounces is −19.750 dBsm (+2.870), and replacing the bare-body contribution with GHOST in the tab gives −20.017 (+2.602). Both agree within 3 dB with A and miss by over 14 dB against D. The [tab counts by depth](bands.csv) give 164 and 148 over 3 dB against A across all 432 samples. Neither misses any of the 144 broadside samples.

The ±32 to ±40 cap change on C moves no level by more than 0.0044 dB. Only eight oblique samples pass a 0.5 dB range screen on the eight three-row levels. Across all 21 controls all 144 broadside samples and zero oblique samples pass. C took 313.14 CPU seconds, 310.67 elapsed seconds and 3,005 MiB peak, 9.88 CPU seconds and about 1.4 MiB above B under shared load.

**Next test.** Refine the fin faces first, holding the wall and root coordinates fixed, then repeat the inner-wall comparison. The planar wall alone still affects 76 of 144 oblique HH samples by over 3 dB on this path. This is a diagnostic on one drawing. No solver correction or gain in physical accuracy has been demonstrated.
