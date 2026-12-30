# R4 · A smaller coupled calculation for 3 and 5 GHz

**A reduced connected solver brought 138 PO misses to zero in 348 screened samples on a second 96 inch rocket at 5 GHz, but still differed by up to 2.43 dB from the finer calculation.**

[Reserved shape over azimuth](swept/test_swept_5.png) · [Mesh checks](swept/grids_swept_5.png) · [Signed levels](swept/levels.csv) · [Depth](swept/bands.csv) · [VV and HH](swept/cuts.csv) · [Costs](swept/timing.csv) · [All and screened](swept/by_run.csv)

Run `bash PO_REVIEW_8/R4/run.sh` from the review checkout. Codex built the candidate and reference solvers outside GRIM. The candidate keeps a connected triangular wall band and both halves of each physical root. It couples to both end sections with GHOST operators. The PO tab at [153e3a44](https://github.com/14cole/20261028_GRIM/tree/153e3a44f76f37cbc9c5ed317077da4fc6289f6e) uses automatic bounces. Its option replaces the complex PO field of the bare body with GHOST, as verified in [R2](../R2). On the full-size problems both coupled resolutions share equations, seams and numerical kernels. There is no independent full-size truth here. The smaller bodies have separate whole-conductor controls. No demonstrated transfer to 10 GHz.

All shapes are PEC and point up +z. Azimuth goes from +x toward +y, 0° through 355° by 5°. Elevations are −60°, 0° and +60° from the waterline. VV and HH each supply 216 samples per frequency and body. Fourfold repetition introduces correlation. Signed differences subtract the nominal reference. Depth measures dB below the sampled azimuth peak for the same elevation, frequency and polarization. All differences strictly above 3 dB in magnitude count, including weak returns. The reference screen requires at most 0.5 dB between the highest and lowest checked levels. This measures numerical sensitivity and leaves common bias unknown.

## Transfer to a different full-size drawing

After testing the band resolution on the original rocket, I fixed band 4, end mesh 8 and modes through ±16. I then changed the fins on the [96 × 8 inch body](../../PO_REVIEW_6/R7/long.py). The [new shape](swept/run.py) has four swept fins on the taper, starting at 19° in 90° increments, 93.13 mm span, tips from station 12.7 to 114.3 mm, 4 mm thick with a 5.29 mm tangential shift. Each root spans stations 50.8 to 203.2 mm. The 15,072-triangle STL is closed.

The reference is band 6 with 7,536 triangles, 11,400 unknowns, 550 meridian intervals and modes through ±24. Compare caps ±16 and ±24 on that grid and on 5,168 triangles with both diagonal choices. These six controls exclude the trial's band 4 and end mesh 8. The trial uses 3,360 triangles, 5,104 unknowns and 367 meridian intervals. It beats the 3 dB threshold against all six levels on all 348 screened samples. On the remaining 84, eight samples differ by over 3 dB from at least one control.

|5 GHz calculation|Over 3 dB, all / 432|Screened VV + HH misses|Median / maximum screened error, dB|CPU / elapsed seconds|Peak MiB|
|---|---:|---:|---:|---:|---:|
|PO|194|98 + 40|0.943 / 11.677|5.91 / 7.79|199.4|
|GHOST option|156|72 + 32|1.124 / 14.704|35.22 / 37.12|1,716.9|
|Reduced coupled|0|0 + 0|0.064 / 2.429|23.02 / 59.95|603.4|
|Reference, nominal|—|—|—|125.92 / 198.15|2,207.3|

Compared with PO the candidate gained 138 screened passes and lost zero, adding 17.11 CPU seconds and 404.0 MiB. Absolute error still increased on 16. Compared with the option it gained 104 passes and lost zero, saving 12.20 CPU seconds and 1,113.4 MiB. Elapsed time varied under shared load. Timings use one Linux worker. These are field runs and exclude building the inputs. Of 348 screened samples, 40 still exceeded 0.5 dB. In the 0–10, 10–20 and 20–30 dB depth bands, PO missed 94/276, 36/60 and 8/12. The option missed 44, 48 and 12 respectively.

|At 5 GHz|Reference dBsm|Depth / range dB|PO dBsm (Δ dB)|Option dBsm (Δ dB)|Trial dBsm (Δ dB)|
|---|---:|---:|---:|---:|---:|
|250° / +60° VV|−18.532|2.305 / 0.043|−29.602 (−11.069)|−33.237 (−14.704)|−18.553 (−0.021)|
|25° / +60° HH|−44.463|23.320 / 0.430|−32.787 (+11.677)|−31.183 (+13.280)|−42.034 (+2.429)|

## How the resolution was chosen

[3 GHz](resolution/scale_full_3.png) · [5 GHz](resolution/scale_full_5.png) · [Single changes](resolution/vary_full_5.png) · [Every level](resolution/levels.csv) · [5 GHz gains and losses vs medium](resolution/five/by_run.csv) · [Depth](resolution/five/bands.csv) · [Costs](resolution/timing.csv)

The [first rocket](../../PO_REVIEW_7/R5) uses a 14,752-triangle STL. The earlier eight-level screen includes a band 4 solution at higher shell resolution. This makes agreement with that screen alone insufficient validation. At 5 GHz, 368 samples passed the screen. PO missed 172 and the option missed 108.

|5 GHz mesh test|Band triangles|Meridian intervals|Mode cap|Misses / 368|CPU s|Peak MiB|
|---|---:|---:|---:|---:|---:|---:|
|Medium|1,696|367|16|52|12.57|334|
|Higher integration|1,696|367|16|52|17.75|333|
|More modes|1,696|367|24|52|15.72|395|
|More meridian intervals|1,696|459|16|56|15.09|410|
|More band triangles|3,136|367|16|0|21.25|501|
|Both mesh changes|3,136|459|16|0|25.28|586|

Changing only the band gained 52 passes with no losses against medium. The largest screened deviation fell from 11.165 to 0.404 dB. The error grew on 20 versus medium and on 12 versus PO. At 3 GHz even 848 triangles passed all 428 screened samples, though 120 exceeded 0.5 dB. At 5 GHz that coarse choice missed 136 of 368.

Both mesh changes together gained 192 and 172 screened passes over PO at 3 and 5 GHz with no losses. Across those frequencies that cost 50.64 CPU seconds and 586 MiB peak, compared with the fresh paired PO run at 5.84 seconds and 199 MiB, and the option at 50.81 seconds and 1,729 MiB. Dropping 10 GHz from the tab list moved these levels by less than 10⁻¹⁰ dB. At 3 GHz, 35°/+60° HH, the reference gave −17.308 dBsm at peak, range 0.032. PO gave −42.367 (−25.058 dB), the option −25.317 (−8.009) and the combined mesh −17.321 (−0.013).

## Smaller, independent whole-conductor checks

[Meshes and numerical method](../../PO_REVIEW_6/R5/geometry.md) · [Levels](levels.csv) · [Screened comparisons](eligible.csv) · [Depth](bands.csv) · [Timing](timing.csv) · [All samples](by_run.csv)

The 240 × 48 mm bodies have either four equal fins or two unequal wings on a taper. Nominal whole-body EFIE uses 5,248 and 4,408 triangles respectively, as do the tab runs. The screen covers whole EFIE and combined-field solutions on that mesh and two coarser diagonal choices. The reduced short-body trials use modes through ±8. Light and medium use 704 and 1,488 triangles for the symmetric shape, 480 and 1,048 for the unequal wings. High increases integration on medium, including the projection in the asymmetric solver. No cyclic reduction is used on the unequal wings.

|Cut and plots|Screened / 432|PO misses|Option misses|Light / medium / high misses|
|---|---:|---:|---:|---:|
|[Quad 3 GHz](comparison_quad_3.png)|256|136|48|0 / 0 / 0|
|[Quad 5 GHz](comparison_quad_5.png)|260|24|44|0 / 0 / 0|
|[Unequal 3 GHz](comparison_offset_3.png)|341|195|86|0 / 0 / 0|
|[Unequal 5 GHz](comparison_offset_5.png)|234|44|37|0 / 0 / 0|

At 3 GHz on the unequal wings, 20°/+60° HH, whole EFIE gave −23.406 dBsm, 0.697 down, range 0.413. PO gave −59.689 (−36.283 dB), the option −30.812 (−7.406), medium −23.452 (−0.046). For the two frequencies on that body, medium cost 21.05 CPU seconds and 345 MiB versus PO at 5.21 seconds and 142 MiB. The higher rule raised the cost to 65.45 seconds and 747 MiB without adding a 3 dB pass. The small body is only 2.4 wavelengths long at 3 GHz. Its results cannot predict the cost of full-size asymmetric wings.

**Recommendation.** Continue the connected band prototype as a separate calculation, retaining a resolution check and testing an independent full-size geometry before treating these internal agreements as an accuracy guarantee.
