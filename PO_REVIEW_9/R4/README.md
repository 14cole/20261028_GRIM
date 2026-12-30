# R4 · Independent check on a second full-size fin design

**The reduced and denser coupled solvers cleared 3 dB on all 712 samples passing the independent screen, and only the denser solver stayed within 0.5 dB of nominal on every one.**

[Each level and signed difference](levels.csv) · [By frequency](by_run.csv) · [Each cut](cuts.csv) · [Depth](bands.csv) · [Control sensitivity](sensitivity.csv) · [Costs](timing.csv) · [Gains and losses](comparisons.csv)

Run `bash PO_REVIEW_9/R4/run.sh` from the review checkout. It rebuilds the independent fields and the 3 GHz comparisons, using [saved 5 GHz candidates](../../PO_REVIEW_8/R4/swept) and [bare controls](../R3). The tab comes from [153e3a44](https://github.com/14cole/20261028_GRIM/tree/153e3a44f76f37cbc9c5ed317077da4fc6289f6e). Codex built both the external coupled solver and the independent whole-surface reference outside GRIM. No measurements enter this comparison.

## What changed

I retained the 96 × 8 inch PEC body, the aft root stations 50.8–203.2 mm and the rules of [R1](../R1). The [second drawing](../R1/mesh.py) turns the four roots to 19° plus quarter turns, increases span to 93.13 mm, shifts the 4 mm thick tips 5.29 mm tangentially and places their ends at 12.7 and 114.3 mm. The reduced solver settings were frozen on the first shape. This checks transfer to another fin design on the same hull. The 5 GHz candidate had already been studied using related solvers in Round 8.

Azimuth increases from +x toward +y at 0°–355° in 5° steps, elevation is −60°, 0° or +60° from the waterline, nose on +z, VV and HH. Fourfold symmetry leaves 108 distinct samples per frequency out of 432. A signed difference subtracts whole-surface D in dBsm. Depth is below D's peak on that elevation and polarization cut. All counts use unrounded absolute differences strictly over the stated threshold.

The independent reference integrates the complete closed conductor with connected quadrilateral currents, all angular modes and no axial seams. See the [assembly and sphere tests](../R1/AUDIT.md). B, E and Q each have 24,864 panels with 247 meridian intervals and 96 angular cells. They vary near-axis grading and integration order. Z doubles the angular count to 192 with 48,648 panels. C has 330 intervals and 33,696 panels. Nominal D has 395 intervals, 96 angular cells, 40,920 panels and 81,744 unknowns. The screen requires a maximum minus minimum of at most 0.5 dB over these six solutions without using the candidates. The actual absolute uncertainty is unknown.

[3 GHz mesh](mesh_swept_3.png) · [3 GHz integration](order_swept_3.png) · [5 GHz mesh](mesh_swept_5.png) · [5 GHz integration](order_swept_5.png)

## Accuracy and coverage

|GHz|Passed / total|PO misses VV / HH|Option misses VV / HH|Reduced misses VV / HH|Denser misses VV / HH|Largest screened error, reduced / denser|
|---|---:|---:|---:|---:|---:|---:|
|3|424 / 432|112 / 104|84 / 100|0 / 0|0 / 0|0.555 / 0.285 dB|
|5|288 / 432|58 / 32|32 / 24|0 / 0|0 / 0|0.550 / 0.461 dB|

Both coupled grids gained 306 passes versus PO with zero losses. The reduced grid moved farther from D on 24 screened samples and the denser one on 12. The tab option gained 94 and lost 28. At depths under 10, 10 to under 20 and 20 to under 30 dB the screened counts were 636, 72 and four. PO missed 262, 40 and four. The option missed 184, 52 and four. Both coupled grids stayed within 3 dB of every one of the six controls on the screened subset. The tighter 0.5 dB target depends on choice of nominal. Against at least one control, the reduced grid exceeded it 72 times and the denser grid 36 times.

[3 GHz tab](tab_swept_3.png) · [3 GHz coupled](solve_swept_3.png) · [5 GHz tab](tab_swept_5.png) · [5 GHz coupled](solve_swept_5.png) · [5 GHz adjustment](trial_swept_5.png)

|GHz, az / el, pol|D dBsm|Depth / range dB|PO dBsm (Δ dB)|GHOST option|Reduced|Denser|
|---|---:|---:|---:|---:|---:|---:|
|3, 50° / −60° VV|−25.049|8.764 / 0.278|−30.885 (−5.836)|−21.448 (+3.601)|−25.604 (−0.555)|−25.334 (−0.285)|
|5, 15° / +60° HH|−34.784|13.674 / 0.480|−35.603 (−0.819)|−32.913 (+1.870)|−34.234 (+0.550)|−34.587 (+0.196)|
|5, 250° / +60° VV|−18.525|2.294 / 0.461|−29.602 (−11.077)|−33.237 (−14.712)|−18.553 (−0.028)|−18.512 (+0.012)|
|5, 60° / −60° VV, excluded|−37.053|21.755 / 1.481|−27.260 (+9.794)|−21.835 (+15.219)|−39.890 (−2.837)|−38.871 (−1.818)|

The excluded 152 matter. Across all 864, PO missed 428 and the option 344 against nominal. Neither coupled solver missed against D, but 20 reduced and 16 denser samples crossed 3 dB against at least one control. The largest six-grid ranges were 1.035 dB at 3 GHz and 4.756 at 5 GHz. These tests do not establish an error bound for those samples.

## Cost and trial

|Method|Mesh|3 GHz CPU s / MiB|5 GHz CPU s / MiB|
|---|---|---:|---:|
|PO|15,072 triangles|6.23 / 198|5.91 / 199|
|Solve the round body with GHOST|Same input|22.47 / 1,247|35.22 / 1,717|
|Reduced|3,360 band triangles, 367 end intervals, ±16|22.66 / 599|23.02 / 603|
|Denser|5,168 band triangles, 550 end intervals, ±24|73.52 / 1,474|72.91 / 1,453|
|Whole D|40,920 quadrilaterals|110.38 / 3,724|114.76 / 3,724|

The reduced solver cost about 16–17 extra CPU seconds and 401–404 MiB more than PO. The tab option replaces the bare PO field coherently with GHOST. The coupled solvers enforce shared currents at the roots and two-way coupling to the round sections. All resources are per process, single runs under shared load.

The 5 GHz trial adds the smooth GHOST bare field and subtracts the reduced solver's own bare field in complex units. It cost another 58.52 CPU seconds, reaching 1,087 MiB peak with sequential runs. It gained and lost zero 3 dB passes. On screened samples it increased the number outside 0.5 dB from four to 12, worsened 88 levels and raised the worst difference from 0.550 to 1.403 dB. Although it improved the largest excluded error, I would leave it out. The data support keeping the denser solver as a cross-check where tenths of a dB matter.
