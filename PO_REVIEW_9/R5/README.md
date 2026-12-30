# R5 · Independent whole-surface calculations at 10 GHz

**Five independent whole-surface grids support broadside comparisons but span 4.406–27.279 dB on the oblique cuts, even with the circular interfaces removed.**

[Meridian refinement](meridian_full_10.png) · [Other controls](control_full_10.png) · [Tab](tab_full_10.png) · [Original diagonals](normal_full_10.png) · [Reversed](reverse_full_10.png) · [Three rows](pair_full_10.png) · [Every level](levels.csv) · [Depth](bands.csv) · [Cuts](cuts.csv) · [Gains and losses](comparisons.csv) · [Timing](timing.csv)

Run `bash PO_REVIEW_9/R5/run.sh` in this review checkout. It computes the whole-surface fields and two smooth controls and scores the archived [Round 8 candidates](../../PO_REVIEW_8/R2) and [R2 strip tests](../R2). Codex built the independent quadrilateral solver and the coupled triangular solver outside GRIM. Only the latter uses GHOST operators. The smooth checks call the existing GHOST solver on a separate profile. There are no measurements.

## Reference sensitivity

The [R1 rocket](../R1/README.md) is a 96 × 8 inch PEC body with four swept 76.2 mm fins. Its nose is on +z with azimuth measured from +x toward +y, 0° through 355° by 5°, elevation −60°, 0° and +60° from the waterline, VV and HH. Fourfold symmetry leaves 108 distinct samples per frequency. See the [integral and assembly checks](../R1/AUDIT.md). Each solve includes the complete closed conductor, every discrete angular harmonic, continuous currents at physical junctions and graded integration near the poles.

|Grid|Meridian × angular|Root × span|Panels|Unknowns|CPU seconds|Peak MiB|
|---|---:|---:|---:|---:|---:|---:|
|C|330 × 96|20 × 10|33,360|66,624|49.49|2,139|
|D, nominal|395 × 96|24 × 12|40,320|80,544|88.59|3,291|
|Order|330 × 96|20 × 10|33,360|66,624|98.36|2,139|
|Angle|330 × 192|20 × 10|65,120|130,048|100.75|4,260|
|Dense|527 × 96|32 × 16|54,816|109,536|255.97|6,754|

Order raises the baseline far, near and singular Gauss orders from 2, 4 and 6 to 3, 5 and 8. D remains the same nominal grid used at lower frequencies. Dense was added after the first four controls disagreed. It cuts the maximum meridian step from 6.709 to 5.032 mm versus D at a wavelength of 29.979 mm. Their oblique levels still differ by over 3 dB on 96/288 and up to 11.962 dB. Maximum relative solve residual is below 2.4 × 10⁻¹³ and the largest condition estimate is 3.10 × 10⁵. Those checks address the discrete equations only.

A sample passes when the five whole-surface levels span at most 0.5 dB. All 144 broadside levels qualify, with worst range 0.0172 dB VV and 0.1911 HH. None of 288 oblique levels qualify. This reproduces the split found independently with the [triangular solver](../R2). Absolute reference uncertainty is unknown, including any shared electric-field formulation error.

## Candidate comparisons

Differences subtract D in dBsm. Depth is below D's peak on the same elevation and polarization cut. All counts use unrounded magnitudes strictly over 3 dB. PO and **Solve the round body with GHOST** used 14,752 input triangles at [153e3a44](https://github.com/14cole/20261028_GRIM/tree/153e3a44f76f37cbc9c5ed317077da4fc6289f6e). The coupled comparisons use 6,864, 7,248 and 7,632 band triangles with 733 end intervals and modes through ±40.

|Az / el, pol|D dBsm|Depth / range dB|Dense dBsm (Δ dB)|PO|Tab option|Coupled three rows, original|
|---|---:|---:|---:|---:|---:|---:|
|65° / 0° HH|+16.941|2.472 / 0.162|+16.942 (+0.001)|+17.538 (+0.597)|+17.920 (+0.979)|+17.022 (+0.081)|
|45° / +60° HH|−32.971|11.989 / 5.292|−28.959 (+4.013)|−29.043 (+3.928)|−27.622 (+5.349)|−25.157 (+7.814)|
|15° / +60° HH|−32.424|11.442 / 27.279|−43.118 (−10.693)|−40.176 (−7.751)|−45.499 (−13.075)|−39.859 (−7.435)|

Only the first example is resolved. Every candidate stayed inside 3 dB of every whole-surface grid on the 144 screened samples. PO's maximum deviation from D was 0.641 dB, the option's 0.979 and the six coupled variants' at most 0.230. The option moved farther from D on 120, the three-row original on eight. No method gained or lost a 3 dB pass there.

For completeness, the following differences to D include all 288 excluded samples. They cannot establish a physical ranking.

|Depth below peak|Samples|PO over 3 dB|Option|One row|Three rows|Three rows reversed|
|---|---:|---:|---:|---:|---:|---:|
|0 to under 10 dB|360|152|124|96|80|120|
|10 to under 20 dB|68|52|52|44|56|56|
|20 to under 30 dB|4|4|4|4|4|4|

The [three-row run](../R2/cost.csv) took 296.46 CPU seconds and 2,980 MiB, against 274.11 seconds and 2,788 MiB for one row. The tab's archived three-frequency batch took 6.13 CPU seconds for PO and 160.22 for the option. Its 2,027 MiB process peak is shared across calls.

## Removing the fins as a control

[Bare grid](grid_bare_10.png) · [Bare integration](rule_bare_10.png) · [Replacement trial](grid_trial_10.png) · [Trial integration](rule_trial_10.png) · [Signed levels and phase](diagnostic.csv) · [Depth](control_depth.csv) · [Statistics](sensitivity.csv) · [Cost](control_timing.csv)

Before adding the four fins, the elimination already gives the complex field of the closed polygonal body. I checked that field against direct GHOST on the [prescribed smooth body](../R3/smooth.py), restoring the common aft phase origin. The two combined-field calculations used 683 and 1,019 intervals and 33 modes. Their maximum difference was 0.029 dB and 0.335°. This checks six distinct responses. The polygonal mesh, formulation and integration all differ from the smooth solution.

At 0° azimuth, +60° elevation HH, smooth gave −47.018 dBsm, 64.667 dB below the highest HH level across elevations, 0 dB down on its own azimuth cut and a 0.004 dB inter-grid difference. D gave −28.063 (+18.955 dB) and Dense −45.127 (+1.890). The five bare grids spanned 30.585 dB. D missed 216 of 288 oblique levels against smooth. Dense missed zero, yet its maximum phase discrepancy still reached 50.711°. This instability is present without fin geometry or end strips.

For each grid I tried whole field − its bare field + the same 1,019-interval GHOST field before converting to dBsm. The latter control costs 139.10 CPU seconds and 564 MiB once, with no higher peak when run sequentially. Across the five adjusted grids the median oblique range decreased from 11.487 to 10.640 dB, the maximum increased from 27.279 to 27.772 dB and 260/288 still exceeded 3 dB. Only four repeated samples met the 0.5 dB range test. This adjustment does not provide an independent reference or establish a physical gain. I would retain the original broadside comparison only.
