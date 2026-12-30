# R8 · Which 3 dB decisions survive six reference calculations?

**The GHOST option gains 32 passes and loses 12 on the 296 samples with stable totals, but its only gain where all three fields have stable levels depends on which reference calculation is used.**

[PO and the tab option](tab.png) · [Nine span cells](span9.png) · [Eighteen span cells](span18.png) · [Fin increment](increment.png)

Run `bash PO_REVIEW_12/R8/run.sh` in the review checkout. Check the published values with `python -B PO_REVIEW_12/R8/check.py`. The script scores archived complex calculations without any further field solves. All 2,592 method comparisons retain their signed differences from each control. Absolute uncertainty is unknown. The same hull, junctions and equations can share an error even when these ranges are small.

## What qualifies

The case is the 96 × 8 inch four-fin PEC drawing A at 10 GHz, nose along +z. Azimuth starts at +x toward +y, 0° through 355° by 5°. Elevations are −60°, 0° and +60° from the waterline, VV and HH. The 432 samples comprise 108 distinct combinations under fourfold symmetry. Depth uses the F871 azimuth peak for each field, elevation and polarization. Differences subtract F871. Count a miss when the absolute difference exceeds 3 dB before rounding. A switch means that at least one control passes and at least one misses. Gains and losses compare with PO on the same samples and the same reference.

Codex built the independent whole-surface quadrilateral calculation and the experimental triangular coupled solvers outside GRIM. The former uses 96 angular cells and 32 cells along each root. The latter join a band of triangles to GHOST end operators and use 18 cells along each root, 3 through the thickness and 9 or 18 along the span. T and F are the original and reversed fin diagonals. The tab uses 14,752 triangles in [GRIM 153e3a44](https://github.com/14cole/20261028_GRIM/tree/153e3a44f76f37cbc9c5ed317077da4fc6289f6e). **Solve the round body with GHOST** replaces the complex bare PO estimate with GHOST while keeping the same PO change from fitting the fins. [R4](../R4) verifies that identity and documents all meshes and settings.

First require a maximum total level range of 0.5 dB across [F641, F756 and F871](../R2). The latter uses 87,840 panels, 175,584 currents and 264 connected root edges. Add [A905](../R5) for the aft mesh, [H871](../R6) for the integration orders and [S24](../R7) for span resolution, cumulatively. The controls share the same signed root traces and solved currents are free to vary. H871 tests sensitivity even though its bare result moved away from three independent smooth controls. The table counts qualifications before looking at any candidate.

|Cut|Forward|+ aft|+ integration|+ span, six total|All three levels|All three complex|Both|
|---|---:|---:|---:|---:|---:|---:|---:|
|−60° VV|72|72|64|56|0|0|0|
|−60° HH|68|68|40|36|24|16|12|
|0° VV|72|72|72|72|72|72|72|
|0° HH|72|72|72|72|72|72|72|
|+60° VV|52|40|40|24|0|0|0|
|+60° HH|68|60|44|36|0|0|0|
|Oblique only|260|240|184|152|24|16|12|

The three fields are the complete return, the bare body, and the complex complete field minus the complex bare field on the same grid. Each must have range ≤0.5 dB for the joint level test. The separate complex test requires each amplitude to be within 1 − 10⁻⁰·⁰²⁵ or 5.59% of its own F871 magnitude in the complex plane. This checks phase as well. The two tests need not be nested because the first uses the entire range and the second uses distance from one point. Adding the seven earlier controls from R4 to the six leaves only broadside within the total range limit.

[Controls](controls.csv) · [Coverage](coverage.csv) · [Per look](levels.csv.gz) · [Counts](counts.csv) · [Cuts](cuts.csv) · [Depth](depth.csv) · [Regions](regions.csv) · [Increment](increment.csv) · [Increment by depth](inc_depth.csv)

## Numerical decisions

On the 296 qualifying totals, all 144 broadside samples pass every method. The remaining 152 represent 38 oblique combinations. The tab option gains 20 and loses eight at −60° VV, gains four and loses zero at −60° HH, gains four and loses zero at +60° VV, and gains and loses four at +60° HH. Zero net gain on an individual cut can conceal opposite changes.

|Method|Misses vs F871|Gain / loss vs PO|Miss all six|Switch|Gain / loss holding on each of six|
|---|---:|---:|---:|---:|---:|
|PO|76|0 / 0|76|4|0 / 0|
|Tab GHOST option|56|32 / 12|52|8|28 / 12|
|T9|36|60 / 20|36|0|60 / 20|
|F9|84|40 / 48|80|8|40 / 44|
|T18|48|48 / 20|48|0|48 / 20|
|F18|68|32 / 24|64|4|32 / 24|

At less than 10 dB down the 292 qualifying totals have 76, 52, 32, 80, 44 and 64 misses in table order. Only four of 60 samples at 10–20 dB down qualify. PO passes all four and the other five methods miss all four. On all 432 samples before screening, PO and the option miss 120 and 88 of 372 under 10 dB down, and 28 and 40 of 60 from 10 to under 20 dB. Both miss 72 of the 136 excluded samples. The excluded rows remain available in every plot and table.

On the 24 oblique samples passing all three level checks, PO misses 12, the option eight, T9 four, F9 sixteen, T18 twelve and F18 twenty. The option gains just one distinct direction, 75°/−60° HH. Its difference changes from −2.821 dB against F871 to −3.045 against F641, −3.068 against H871 and −3.059 against S24. It passes against F756 and A905. All four repetitions switch. **No option gain on this subset holds against every control.** Requiring both level and complex agreement leaves three distinct oblique directions, including the same borderline gain.

|Azimuth / elevation, pol|F871 dBsm|Depth dB|Six range dB|PO dBsm (Δ dB)|Option dBsm (Δ dB)|
|---|---:|---:|---:|---:|---:|
|75° / −60° HH|−22.973|1.616|0.246|−26.283 (−3.310)|−25.794 (−2.821)|
|45° / −60° HH|−23.308|1.952|0.064|−16.826 (+6.482)|−16.974 (+6.334)|
|40° / −60° VV|−19.337|0.000|0.299|−23.446 (−4.110)|−20.244 (−0.908)|
|5° / +60° HH|−38.100|15.116|0.471|−38.492 (−0.392)|−43.825 (−5.725)|

The shared tab increment misses 16/24 against all six on the joint oblique selection. At 45°/−60° HH it gives −19.327 dBsm versus −30.482 (+11.155 dB), 6.961 dB down, with 0.468 dB spread. Broadside hides 100/144 misses in the increment despite passing every whole level. All 24 broadside increments 20–30 dB down miss. These observations limit what can be inferred from the total alone.

## Costs and decision

The [tab timing](../R4/timing.csv) was 6.13 → 160.22 CPU seconds for the three-frequency batch, +154.08 seconds from unrounded values, with a shared process peak of 2,027 MiB. T9, F9, T18 and F18 at 10 GHz took 313, 313, 512 and 521 CPU seconds and peaked at 3,005, 2,991, 4,553 and 4,541 MiB. F871 took 218.48 CPU seconds and 1,225 MiB plus 8.28 GB temporary disk. The jobs cover different work. The largest sensitivity run used 1,870 MiB plus 11.11 GB temporary disk, excluding cache.

This is a reference study on a single drawing. Neither the apparent T9 advantage nor the smaller tab miss count establishes performance on a held-back body. The diagonal dependence is large, the qualifying oblique set is biased toward stronger returns, and the narrowest test only accepts one elevation and polarization off broadside. No production correction follows from this comparison.
