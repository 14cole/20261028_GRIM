# R7 · Can the coupled calculation rank drawings A and C?

**At each frequency the fitted T12 and G12 solutions each rank 288 of 296 qualified comparisons correctly, yet both put C above A at 5°/+60° VV where all 16 combinations of center references put it below.**

[Every paired level and signed error](paired.csv.gz) · [Totals](summary.csv) · [Cuts](cuts.csv) · [Depth](depth.csv) · [Broadside and oblique](region.csv) · [Test plan](../protocol.md)

Run `bash PO_REVIEW_18/R7/run.sh` from the review checkout. Use `python -B PO_REVIEW_18/R7/check.py` to verify the saved results without regenerating figures. Both commands use the saved R2, R4 and R5 calculations. Codex built the two-way coupled solver and a separate quadrilateral full-wave reference outside GRIM. Both are numerical approximations. The comparisons below measure disagreement with the reference. Absolute physical uncertainty remains unknown.

## Frozen test

Keep the 96 × 8 inch PEC ogive, full aft taper and four fin roots. From [A](../R4) to [C](../R5), span increases from 76.2 to 84.667 mm and tip chord from 76.2 to 101.6 mm. Move the tip to z = 25.4–127 mm, offset it tangentially by −4.233 mm and reduce tip thickness from 5 to 4.5 mm. The [coupled calculation](../R4/method.md) uses 13,104 band triangles, 168 root fluxes, 733 meridian intervals and orders −40 through +40. Compare each plain solution to W1, which also fits zero interior field at 192 body sites with unit weight. No exterior reference enters the solve.

Each frequency has 432 samples, 108 distinct under quarter turns. Use azimuth 0°–355° by 5° from +x toward +y, elevation −60°, 0° and +60° from the waterline, VV and HH. The upper frequency is a diagnostic just above the requested band. Define change as **C minus A** in dB, signed error as trial change minus reference change, and a miss as absolute error over 3 dB. Count every sign error, even if the magnitude passes. Depth is below the ordinary reference peak for that drawing, frequency, elevation and polarization. Group by C depth.

The [Q246 controls](../R2) use 87,840 quadrilaterals, with 871 meridian intervals, 96 circumferential cells and 32 × 16 × 1 fin cells. Compare ordinary and fitted controls separately. At 10 GHz also use 24 span cells, giving 89,952 quadrilaterals. Test all four choices on each drawing independently, giving 16 reference changes. These share the body and other mesh dimensions. Only 10 GHz has a second span grid.

The [ordinary qualification](../R2/method.md) requires both ordinary grids to agree within 0.5 dB per drawing at 10 GHz and both changes to have the same sign and magnitude over 0.5 dB. Keep those **296** samples fixed at both offsets. Report all **432** separately. The qualification uses reference data and cannot be used to choose predictions in the absence of a reference.

## What the fit buys

Each frequency column gives ordinary-control change misses out of 432, plain → W1. Gains and losses count individual changes that enter and leave ±3 dB across all 1,296 samples. Keep the control fixed when switching the trial.

|Space|9.9999 GHz|10 GHz|10.0001 GHz|Ordinary gains / losses|Fitted control gains / losses|W1 misses vs fitted|
|---|---:|---:|---:|---:|---:|---:|
|T8|148 → 164|288 → 164|172 → 168|180 / 68|180 / 52|492|
|T8c|180 → 160|176 → 160|160 → 160|140 / 104|144 / 108|468|
|T12|60 → 4|192 → 4|36 → 4|276 / 0|284 / 4|24|
|L12|40 → 24|60 → 24|76 → 24|124 / 20|128 / 12|48|
|G12|84 → 4|28 → 4|16 → 4|124 / 8|140 / 8|12|

T12 corrects 172 signs and spoils eight. G12 corrects 80 and spoils four. Both reach 420/432 correct at each frequency. Their 12 ordinary misses apiece occur at **15°/+60° VV** and its rotations across all three frequencies. Every one passes the two individual level tests. Opposed errors on the two drawings add when the levels are subtracted.

|Depth on C, all frequencies|Samples|T8 misses|T8c misses|T12 misses|L12 misses|G12 misses|
|---|---:|---:|---:|---:|---:|---:|
|0 to <10 dB|1,068|432 → 336|356 → 300|168 → 0|84 → 24|44 → 0|
|10 to <20 dB|216|168 → 160|148 → 168|108 → 0|80 → 36|80 → 0|
|20 to <30 dB|12|8 → 0|12 → 12|12 → 12|12 → 12|4 → 12|

![C minus A and its error for T12 by azimuth](center_T12.png)

## The reversals at 10 GHz

The tables use ordinary Q246 with 16 span cells as the baseline. Levels are A → C in dBsm, depths are A / C in dB. Brackets give the complete range across all 16 reference pairings. Each angle represents four rotations.

|Azimuth / elevation, polarization|Ordinary A → C|Depth|Reference change [range], dB|Fitted reference change, dB|
|---|---:|---:|---:|---:|
|5°/+60° VV|−33.039 → −33.973|8.839 / 14.915|−0.933 [−1.233, −0.230]|−0.230|
|15°/+60° VV|−38.418 → −42.824|14.218 / 23.766|−4.406 [−4.828, −1.130]|−1.479|
|85°/+60° VV|−37.761 → −36.968|13.562 / 17.910|+0.793 [+0.470, +1.262]|+1.128|
|80°/0° VV|17.919356 → 17.919661|1.454 / 1.036|+0.000305 [−0.000050, +0.002111]|+0.0004|
|15°/+60° HH|−41.235 → −37.852|18.251 / 12.340|+3.382 [+1.379, +4.283]|+2.526|
|30°/+60° HH|−33.037 → −41.886|10.054 / 16.373|−8.848 [−9.364, −8.226]|−9.364|

|Same directions|T12 W1 A → C|Change (error), dB|G12 W1 A → C|Change (error), dB|
|---|---:|---:|---:|---:|
|5°/+60° VV|−34.276 → −33.103|+1.174 (+2.107)|−34.150 → −33.561|+0.589 (+1.522)|
|15°/+60° VV|−40.946 → −40.161|+0.784 (+5.190)|−40.825 → −41.308|−0.483 (+3.923)|
|85°/+60° VV|−40.091 → −39.142|+0.949 (+0.155)|−38.391 → −39.935|−1.544 (−2.337)|
|80°/0° VV|17.916182 → 17.911312|−0.004869 (−0.005174)|17.917853 → 17.911018|−0.006834 (−0.007139)|
|15°/+60° HH|−43.472 → −37.607|+5.865 (+2.482)|−43.770 → −37.839|+5.930 (+2.548)|
|30°/+60° HH|−34.603 → −40.816|−6.213 (+2.635)|−34.840 → −41.713|−6.873 (+1.975)|

* **5° VV** fools both fitted spaces on every frequency. Across the six estimates A spans 0.129 dB and C spans 0.462 dB. Even combining the trial settings independently gives +0.585 to +1.177 dB. Ordinary Q246 gives −0.597, −0.933 and −1.154 dB in ascending frequency order. Fitted Q246 gives −0.227, −0.230 and −0.234 dB. Both controls agree on the sign, while the fitted changes fall below the 0.5 dB qualification threshold.
* **15° VV** gives T12 level errors of −2.528 and +2.662 dB. Their difference is +5.190 dB. G12 gets the direction right but understates the change. At 10 GHz T12 misses 11 of 16 reference pairings, G12 seven. Against fitted Q246 their errors fall to +2.264 and +0.997 dB. G12 plain had predicted −1.971 dB at the center, inside 3 dB of ordinary Q246. The fit loses that pass.
* **85° VV** reverses with G12 alone. Its change passes the magnitude test against all 16 controls. At **80° broadside VV**, both fitted predictions reverse the tiny ordinary change. One crossed reference also reverses it. Keep this in the full tally and treat its sign as unresolved.
* **15° and 30° HH** account for the fitted-control misses. At 15° the fitted-control errors are +3.339 and +3.405 dB. At 30° T12 reaches +3.151 dB. The 30° comparison fails ordinary qualification.

Over the 296 qualified samples each fitted space gets the sign right against all 16 pairings on 288 samples and passes all 16 magnitude tests on 288. The failures differ. On all 432, T12 passes every magnitude test on 420 and G12 on 424. The worst discrepancies are 5.612 and 4.551 dB. [Per-look sensitivity](center.csv.gz) · [Pairing counts](center_counts.csv)

![G12 changes and errors at 10 GHz](center_G12.png)

## Does agreement predict reliability?

Apply the [Round 17 thresholds](../../PO_REVIEW_17/R1) to T12 and G12. Here the comparisons use the two spaces within each solution prescription, then both prescriptions together. The additional axis is the interior fit. The integration order stays fixed. Require a common sign beyond ±0.5 dB. The close test also limits the range on **each drawing** to 0.5 dB. A separate crossed test requires a common sign beyond ±0.5 dB for every combination of trial settings on A and C.

Use only predicted levels in the [screen](joint18.py). Select once at the center and transfer the decision to the offsets. Separately select using all three frequencies together. [Checks](check.py) reconstruct the decisions from trial columns alone, verify center qualifications from the Q246 levels and compare every trial's reference columns with R2 at that frequency. All scores use contemporaneous references. A failure by either space at any frequency counts once. Rejected good samples would have passed both sign and magnitude against ordinary Q246 at every frequency.

|On 296 qualified samples|Accepted|Wrong sign vs ordinary|Over 3 dB vs ordinary|Rejected good|Correct sign and within 3 dB vs both controls at all three frequencies|Over 3 dB under any center trial and control pairing|
|---|---:|---:|---:|---:|---:|---:|
|W1, no screen|296|12|4|0|280|8|
|W1, center sign|280|4|0|8|272|4|
|W1, center close|252|4|0|36|244|4|
|W1, three-frequency close|252|4|0|36|244|4|
|W1, three-frequency crossed|276|4|0|12|268|4|
|Plain, center close|44|0|0|40|44|0|
|Plain and W1, center close|40|0|0|44|40|0|

The W1 close test keeps 40/40 qualified broadside comparisons and 212/256 oblique comparisons. It admits the shared wrong sign at 5° VV and the fitted-reference miss at 15° HH. Across all 432, the center close test keeps 264 with four wrong signs and zero ordinary misses. Using all three frequencies keeps 260 with the same failures. Requiring agreement with plain also leaves very few comparisons.

Across all three frequencies, T12 qualified sign reversals **between frequencies** drop from 132 to zero and G12 from 56 to zero. Requiring the correct sign and a change within 3 dB at all three frequencies against **both** prescriptions improves from 92 to 284 for T12 and from 188 to 280 for G12. Among 204 samples where both reference pairs qualify and each drawing's four controls span at most 0.5 dB, both fitted spaces meet this test on all 204. That subset requires independent reference calculations. The trial agreement test alone still accepts the shared reversal.

[All frequency trajectories](frequency.csv.gz) · [Counts](frequency_counts.csv) · [Every joint decision](joint.csv.gz) · [Screen counts](joint_counts.csv)

## Cost and decision

This pairing step needs no additional field solve. Forming and propagating the interior observations at 10 GHz used 44.2 CPU seconds on [A](../R4/timing.csv) and 44.7 on [C](../R5/timing.csv) within shared builds. Observation data occupy 80.2 MiB per build. Peak assembly RSS was 4,534 and 5,396 MiB. On C, [isolated solves](../R5/isolated.csv) from the same matrices add 2.45 CPU seconds and 58 MiB for T12, 3.30 seconds and 54 MiB for G12. A fresh plain-only build was not timed.

Keep the fitted T12 and G12 trials for further tests. The 5° reversal rules out treating their agreement as sufficient evidence of design order. These are two fin drawings on one hull, with repeated rotations and closely spaced frequencies. The results establish a limitation of this numerical comparison and identify no GRIM defect.

## Azimuth plots

Each sheet shows C minus A and its signed error against ordinary Q246 for every cut. Full absolute levels and errors appear in the [A plot index](../R4/results.md), [C plot index](../R5/results.md) and [reference comparison](../R2/paired.png).

|GHz|T8|T8c|T12|L12|G12|
|---|---|---|---|---|---|
|9.9999|[T8](low_T8.png)|[T8c](low_T8c.png)|[T12](low_T12.png)|[L12](low_L12.png)|[G12](low_G12.png)|
|10|[T8](center_T8.png)|[T8c](center_T8c.png)|[T12](center_T12.png)|[L12](center_L12.png)|[G12](center_G12.png)|
|10.0001|[T8](high_T8.png)|[T8c](high_T8c.png)|[T12](high_T12.png)|[L12](high_L12.png)|[G12](high_G12.png)|
