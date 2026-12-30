# R1 · Independent full-size validation at 3 and 5 GHz

**The reduced coupled solver stayed within 3 dB of every whole-surface solution on 668 of 864 samples passing the independent reference screen, with four 5 GHz differences over 3 dB among the 196 samples outside the screen.**

[Solver and analytic checks](AUDIT.md) · [Signed levels and phase](levels.csv) · [All and screened](by_run.csv) · [Per cut](cuts.csv) · [Depth](bands.csv) · [Reference sensitivity](sensitivity.csv) · [Gains and losses](comparisons.csv) · [Resources](timing.csv)

Run `bash PO_REVIEW_9/R1/run.sh` from this checkout. It builds both versions of the new integrator, verifies the controls, runs the independent reference and compares the saved candidate fields. [R3 scripts](../R3) produce the additional 3 GHz reduced solve and bare controls. The [Round 7](../../PO_REVIEW_7/R5) and [Round 8](../../PO_REVIEW_8/R4) archives supply the other candidate fields. No application code was changed.

## Independence

Codex built both numerical methods outside GRIM. The new reference is an electric field integral equation on one closed surface with bilinear quadrilaterals and divergence-conforming edge currents. It has separate geometry generation, testing functions, singular integrals, incident and receiving fields, matrix assembly and elimination. It uses every discrete angular index and no GHOST operators or axial seams. The earlier coupled solver uses triangular functions through the fin roots, two circular interfaces and GHOST operators on the round sections.

The methods share the prescribed PEC boundary, electric field formulation, symmetry and ideal geometry. Their comparison cannot exclude a common physical bias or an interior resonance. There is no measurement here. Independent means an independent numerical implementation. See [the Mie series, local integrals and direct matrix tests](AUDIT.md).

## Test geometry and screen

The 96 inch body has radius 4 inches on the cylinder, a 10 inch aft taper starting at two-thirds radius, a cylinder ending at 72 inches and a 24 inch tangent ogive along +z. Four 76.2 mm span fins at 12° plus quarter turns meet the taper over 3.75° between 2 and 8 inches. Each 5 mm thick tip spans stations 16.93–93.13 mm. Azimuth runs from +x toward +y at 0°–355° by 5°, with −60°, 0° and +60° elevations from the waterline, VV and HH. Four identical sectors are counted for comparison with the tab. Each 432-sample cut has only 108 distinct combinations under symmetry.

|Grid|Circumferential cells|Meridian intervals|Panels|Flux unknowns|Root edges|Integration|
|---|---:|---:|---:|---:|---:|---|
|D, nominal|96|395|40,320|80,544|200|Graded|
|C|96|330|33,360|66,624|168|Standard|
|B|96|247|24,608|49,120|128|Standard|
|E|96|247|24,608|49,120|128|Graded|
|Q|96|247|24,608|49,120|128|Higher order|
|Z|192|247|48,376|96,560|136|Standard|

Use the full range of these six levels as numerical sensitivity. Keep a sample for the main comparison when that range is at most 0.5 dB. No candidate level enters the screen. D is the finest meridional and fin grid. Z tests angular refinement separately. The [coarse 3 GHz pilot](full_3_a.npz) with ten intervals on the root was a setup check and is excluded.

Standard Gauss orders for far, near and singular integrals are 2, 4 and 6 in each variable. Q uses 3, 5 and 8. All incident and receiving integrations use order 4. The graded method specifically resolves the narrow panels near the axis. Comparing B to E, the maximum level change was 0.170 dB at 3 GHz and 0.649 at 5 GHz. Raising the order alone moved B by up to 0.235 and 2.083 dB. The C to D changes were at most 0.094 and 0.321 dB. They include both mesh and integration changes. Across all six runs maximum ranges were 0.505 and 2.936 dB.

[3 GHz mesh](mesh_full_3.png) · [5 GHz mesh](mesh_full_5.png) · [3 GHz integration](order_full_3.png) · [5 GHz integration](order_full_5.png)

## Accuracy

The tab uses the 14,752-triangle STL at [153e3a44](https://github.com/14cole/20261028_GRIM/tree/153e3a44f76f37cbc9c5ed317077da4fc6289f6e). Its option is **Solve the round body with GHOST**. This adds GHOST on the bare body and subtracts PO on that same bare body from the complex whole-vehicle PO field. The separate reduced solver uses 3,136 band triangles with 367 meridian intervals and modes through ±16. The larger coupled comparisons use 4,896 or 6,864 triangles with 550 intervals through ±24.

|Method|3 GHz over 3 dB / 428|5 GHz over 3 dB / 240|Over 3 dB, all 864|Largest screened error, 3 / 5 GHz|
|---|---:|---:|---:|---:|
|PO|188|92|404|25.036 / 11.918|
|GHOST option|164|60|324|27.393 / 14.400|
|Medium, 1,696 triangles|0|16|96|1.242 / 8.463|
|Reduced, 3,136 triangles|0|0|4|0.984 / 0.388|
|Coupled, 4,896 triangles|0|0|0|0.426 / 0.246|
|Larger, 6,864 triangles|0|0|0|0.279 / 0.244|

Both larger meshes stayed within 0.5 dB of nominal on every screened sample. The reduced mesh exceeded 0.5 dB on 12, all at 3 GHz. It gained 280 passes and lost none versus PO, with larger absolute error on eight. It gained 224 passes versus the GHOST option. Relative to nominal across all 864 samples it gained 400 passes and lost none versus PO. The four misses repeat one unique look. No 3 dB failure of the reduced solver holds against all six whole-surface levels on this drawing.

The screen kept 284/288 oblique samples at 3 GHz but just 96/288 at 5 GHz. For 0–10 and 10–20 dB down at 3 GHz, PO missed 152/380 and 36/48, option 120 and 44. At 5 GHz all 240 screened samples were less than 10 dB down. No level floor was applied. The weaker levels are in the unscreened scores.

[Tab at 3 GHz](tab_full_3.png) · [5 GHz](tab_full_5.png) · [Coupled grids at 3 GHz](solve_full_3.png) · [5 GHz](solve_full_5.png) · [Bare correction at 3 GHz](trial_full_3.png) · [5 GHz](trial_full_5.png)

## Individual samples

Differences in parentheses subtract D. Levels are dBsm. Depth is dB below D's azimuth peak at fixed frequency, elevation and polarization. Counts use absolute difference strictly over 3 dB before rounding.

|GHz, az / el, pol|D|Depth / range|PO (Δ)|Option (Δ)|Reduced (Δ)|4,896 triangles (Δ)|
|---|---:|---:|---:|---:|---:|---:|
|3, 35° / +60° HH|−17.331|0.000 / 0.106|−42.367 (−25.036)|−25.317 (−7.987)|−17.338 (−0.007)|−17.308 (+0.023)|
|3, 70° / −60° VV|−30.492|13.540 / 0.395|−27.030 (+3.462)|−23.114 (+7.377)|−31.476 (−0.984)|−30.918 (−0.426)|
|5, 235° / +60° VV|−18.783|0.000 / 0.400|−30.701 (−11.918)|−33.183 (−14.400)|−18.611 (+0.172)|−18.652 (+0.131)|
|5, 65° / −60° VV|−39.115|21.456 / 2.534|−34.708 (+4.408)|−23.302 (+15.814)|−42.932 (−3.817)|−41.418 (−2.302)|

## Cost and decision

One worker, Linux. CPU seconds summed over the two frequencies and largest process peak in MiB were PO 5.84 / 199, option 50.81 / 1,729, reduced 40.70 / 501, coupled 201.86 / 1,200 and larger 302.41 / 1,675. Whole grid D took 176.92 / 3,291. Versus PO the reduced method added 34.87 CPU seconds and 302 MiB. The runs came from several sessions with shared loads. The [timing table](timing.csv) records elapsed times, residuals and condition estimates.

A diagnostic adds the complex smooth GHOST bare field and subtracts the corresponding coupled bare field from the reduced answer. That requires two additional solves per frequency. These added 87.95 CPU seconds and raised the overall peak to 1,087 MiB. It kept all 668 screened samples within 0.5 dB and cleared the four unscreened differences against nominal, but increased absolute error on 280 screened samples. No screened 3 dB pass was gained. Test this on the held-back drawing before deciding whether to pursue it. The evidence supports the connected method on this geometry and these frequencies. The last row needs a stronger 5 GHz check.
