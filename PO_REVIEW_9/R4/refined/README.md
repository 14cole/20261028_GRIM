# R4 follow-up · Finer reference on the second drawing at 5 GHz

**The finer screen adds 132 eligible samples, and one repeated weak VV result falls on opposite sides of the 3 dB limit depending on the chosen reference grid.**

[Controls](control_swept_5.png) · [PO and tab option](trial_swept_5.png) · [Coupled grids](solvers_swept_5.png) · [Bare trial](adjust_swept_5.png) · [Every sample](levels.csv) · [Cuts](cuts.csv) · [Depth](bands.csv) · [Gains and losses](comparisons.csv) · [Timing](timing.csv)

Run `bash PO_REVIEW_9/R4/refined/run.sh` in the review checkout. Codex built the independent whole-conductor quadrilateral reference and both coupled grids outside GRIM. See [R4](../README.md) for the second 96 × 8 inch PEC drawing, the 15,072-triangle tab runs and the [original controls](../levels.csv). The 5 GHz looks are azimuth 0° through 355° by 5° from +x toward +y, elevation −60°, 0° and +60° from the waterline, VV and HH. Quarter turns repeat. Signed differences use nominal D. Depth uses D's peak on each elevation and polarization cut. There is no measured uncertainty bound.

## Frozen follow-up

Apply the [R1 fine test](../../R1/refined/README.md) unchanged. Keep D and C, with 40,920 and 33,696 quadrilaterals, and add higher integration order on 33,696 panels and twice the angle count on 65,472 panels. Both added solves use 20 intervals along the root and graded integration, with 96 and 192 angular cells respectively. They took 114.45 and 124.46 CPU seconds, peaking at 2,338 and 4,651 MiB. All 288 original passes and 132 more meet the 0.5 dB four-grid range criterion. Twelve remain outside it, with a maximum range of 0.805 dB.

|5 GHz at 60° azimuth, −60° elevation VV|Level dBsm|Signed difference to D, dB|
|---|---:|---:|
|D|−37.053|0.000|
|C|−36.898|+0.155|
|Higher order|−36.815|+0.239|
|Twice the angle count|−36.886|+0.167|
|PO|−27.260|+9.794|
|GHOST option|−21.835|+15.219|
|Reduced, 3,360 band triangles|−39.890|−2.837|
|Denser, 5,168 band triangles|−38.871|−1.818|
|Reduced with bare substitution|−38.138|−1.084|

At 21.755 dB below peak, the range is 0.239 dB and the reduced result is 2.837–3.075 dB low. The same test repeats at 150°, 240° and 330°. This is a borderline result. The denser grid stayed inside 3 dB against all four controls on all 420 screened samples.

## What changes

On the 212 VV and 208 HH screened levels, PO missed 108 and 84, and the tab option missed 72 and 68. Both coupled grids gained 192 passes against D and lost zero versus PO. The option gained 64 and lost 12. At depths under 10, 10 to under 20 and 20 to under 30 dB, PO missed 104/292, 68/108 and 20/20. The option missed 52, 68 and 20. Both coupled grids missed zero against D in each group. All 432 samples, including the 12 excluded, are retained in the files.

The reduced grid took 23.02 CPU seconds and 603 MiB peak. The denser grid added 49.89 seconds and about 850 MiB. It halved the count outside 0.5 dB against D from 88 to 44. The separate bare adjustment cost another 58.52 seconds over reduced and raised peak memory to 1,087 MiB. It put all 420 inside 3 dB against every fine reference but worsened 152 against D, with no net gain at 0.5 dB. The [primary screen](../README.md) also shows where the adjustment introduces new errors.
