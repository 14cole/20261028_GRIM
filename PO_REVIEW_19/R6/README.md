# R6 · Can the solver rank millimeter changes to one fin dimension?

**At 5 GHz all six calculations rank all 200 qualified pairs correctly and stay within 3 dB of all 16 reference combinations, but only 200 of 1,296 pairs qualify and none is broadside.**

[Method and equations](method.md) · [All paired results](paired.csv.gz) · [Selection counts](coverage.csv) · [Summary](summary.csv) · [By cut](cuts.csv) · [By depth](depth.csv) · [By size of change](size.csv)

Run `bash PO_REVIEW_19/R6/run.sh` from the review checkout. Replay the stored results with `python -B PO_REVIEW_19/R6/check.py`. Codex built the [two-way calculation](../R4), [new drawings](../R5) and [independent whole-vehicle quadrilateral controls](../R2) outside GRIM. No measurement is available. The numerical ranges below describe sensitivity, with absolute physical uncertainty unknown.

## What is being ranked?

Use the 66 × 8 inch PEC ogive with the 10 inch aft taper and four identical fins at 12° and its quarter turns. From D change one dimension on all four fins. Each result subtracts D from the changed drawing X. Positive means X returns more. Signed error is the predicted change minus the ordinary fine reference change. Count a miss above 3 dB in magnitude and a wrong sign separately.

The coupled calculation has 13,104 triangles, 168 shared root fluxes, 493 meridian intervals and orders through ±40. Retain T12 and G12 separately with ordinary equations, then the same 192 interior body sites at weights one and ten. The independent Q246 grids use 30,624 and 44,000 quadrilaterals. Each has an ordinary and a weight-one solution. The main comparison uses ordinary grid b, the finer mesh. The 16 combinations allow independent choices of grid and fit on D and X.

Azimuth runs from +x toward +y, 0°–355° by 5°. Elevations are −60°, 0° and +60° from the waterline, VV and HH. There are 432 samples for each change, including quarter turns of 108 distinct samples. Depth is below the corresponding ordinary b peak on each elevation and polarization cut. No weak returns are dropped.

|Drawing X|Increase relative to D|All|Ordinary qualification|Both prescriptions qualify with same sign|Both qualify and four levels on each design span ≤0.5 dB|Same sign across 16 combinations|
|---|---|---:|---:|---:|---:|---:|
|S|Span +2.117 mm|432|56|56|52|260|
|O|Tangential tip offset +1.058 mm|432|52|52|48|272|
|K|Forward tip coordinate +2.117 mm|432|92|88|72|248|
|Total||1,296|200|196|172|780|

Ordinary qualification requires both ordinary-grid changes beyond ±0.5 dB in the same direction and the two ordinary levels on each drawing within 0.5 dB. This selection needs independent calculations. The qualifying samples come from −60° VV and HH (40 and 16) and +60° VV and HH (72 and 72). Quarter turns reduce 200 samples to 50 distinct comparisons. The 16 combinations disagree on the sign of 516 unqualified changes.

## Individual looks

All six trials pass the two individual level tests and the change test against ordinary b on all 1,296 pairs. The same change count holds against fitted b. There are zero 3 dB gains or losses in either comparison. Direction errors still occur. The largest absolute change error for every trial occurs on K at 25°/+60° VV. [By region](region.csv)

|Trial|Right sign vs ordinary b|Right sign vs fitted b|Max error vs ordinary b, dB|Max qualified error vs ordinary b, dB|Pass all 16 magnitude tests|
|---|---:|---:|---:|---:|---:|
|T12 plain|1,292|1,292|0.569|0.320|1,296|
|T12 weight 1|1,292|1,292|0.751|0.353|1,296|
|T12 weight 10|1,292|1,292|0.746|0.429|1,296|
|G12 plain|1,288|1,288|1.280|0.590|1,292|
|G12 weight 1|1,292|1,292|1.489|0.612|1,292|
|G12 weight 10|1,288|1,288|1.557|0.724|1,292|

Every prediction has the correct direction on the 780 pairs where all 16 reference choices agree on the sign. All sign disagreements with ordinary b come from changes of less than 0.01 dB. Weight one recovers four G12 signs. Weight ten gives them back. Both fits increase the worst change error in each space relative to plain. These data do not justify a universal minimum dimension change or a universal fit weight.

|Depth on X|Pairs|Misses vs ordinary b in each trial|Misses vs any control, T12 / G12|Wrong signs vs ordinary b, T12 / G12 W1|
|---|---:|---:|---:|---:|
|0 to <10 dB|1,088|0|0 / 0|4 / 4|
|10 to <20 dB|184|0|0 / 0|0 / 0|
|20 to <30 dB|24|0|0 / 4|0 / 0|

### At the weakest levels

At **25°/+60° VV**, ordinary D → K is **−43.312 → −48.249 dBsm**, 23.632 and 28.103 dB down. The change is −4.937 dB, compared with −4.928 fitted. Across all 16 choices the range is −5.642 to −3.153 dB. The sign is clear. The ordinary meshes differ enough to fail qualification.

|Trial|D → K, dBsm|Change, dB|Error, dB|Worst error across 16, dB|
|---|---|---:|---:|---:|
|G12 plain|−44.547 → −50.763|−6.217|−1.280|3.064|
|G12 weight 1|−44.251 → −50.677|−6.425|−1.489|3.273|
|G12 weight 10|−44.318 → −50.812|−6.494|−1.557|3.341|

Each G12 trial misses one of the 16 control combinations here and on its three rotations. At the largest **qualified** discrepancy, 0°/+60° VV on K, ordinary D → K is −41.325 → −44.034 dBsm, 21.645 and 23.888 dB down. Weight-ten G12 predicts −42.240 → −45.673, a −3.433 dB change versus −2.709 (−0.724 dB error). All 16 changes lie between −3.351 and −1.928 dB.

![K against D at 5 GHz with G12](K_G12_0.png)

### Where the order reverses

* **35°/0° VV, K.** D → K is +10.865004 → +10.864988 dBsm, 1.425 and 1.426 dB down. The change is −0.000016 dB. T12 weight one gives +0.000051 (+0.000067 error). All six trials reverse the ordinary sign. The 16 controls span −0.003077 to +0.002437 dB.
* **80°/+60° HH, S.** D → S is −28.472866 → −28.480970 dBsm, 9.793 and 9.678 dB down. G12 gives +0.001987, −0.000143 and +0.001056 dB for plain, one and ten, against −0.008104 dB. The errors are +0.010091, +0.007961 and +0.009160 dB. The 16 controls span −0.245 to +0.165 dB.

## What agreement alone can tell us

The screen sees only trial predictions. Require every matched pair to predict a common direction with changes beyond ±0.5 dB. The close test additionally limits the spread of trial levels on **each** drawing to 0.5 dB. A separate crossed test requires changes beyond ±0.5 dB with the same sign for every independent combination of the trial calculations. Count a failure once if any member is wrong. [All decisions](joint.csv.gz) · [Accepted and rejected samples](joint_counts.csv)

|Trials and test|Accepted of 1,296|Accepted of 200 qualified|Wrong sign / over 3 dB vs ordinary b|Rejected good pairs|Right sign vs all 16 controls|Pass all 16 magnitude tests|
|---|---:|---:|---:|---:|---:|---:|
|Both weight-one spaces, no test|1,296|200|4 / 0|0|780|1,292|
|Both weight-one spaces, common direction|264|200|0 / 0|1,028|232|260|
|Both weight-one spaces, close|256|196|0 / 0|1,036|224|256|
|Both weight-one spaces, crossed|232|188|0 / 0|1,060|216|228|
|Both weights in both spaces, close|252|196|0 / 0|1,036|224|252|
|All six, close|240|192|0 / 0|1,048|216|240|

The weight-one close test accepts 60 pairs outside the ordinary qualification and rejects four that qualify. The references disagree on the sign of 32 accepted samples. At 5°/+60° VV on the longer hull, both predictions passed this test and disagreed with the old 10 GHz controls in [Round 18](../../PO_REVIEW_18/R7). The [new controls](../R3) reverse the old ranking and leave the order unresolved. Keep the screen as a research comparison.

## Additional angular averages

Use linear power on centered windows before converting to dBsm. Use the same tested look as the center, with trapezoidal endpoint weights at ±5° or ±15°. The windows overlap. Each entry shows the number of correct signs against ordinary b out of 1,296. All trials have zero change misses at 3 dB against both fine controls for either window.

|Window|T12 plain / one / ten|G12 plain / one / ten|Qualified S / O / K|
|---|---:|---:|---:|
|Single look|1,292 / 1,292 / 1,292|1,288 / 1,292 / 1,288|56 / 52 / 92|
|10°|1,284 / 1,284 / 1,280|1,280 / 1,280 / 1,280|64 / 0 / 24|
|30°|1,292 / 1,292 / 1,292|1,292 / 1,288 / 1,288|40 / 0 / 8|

Every trial gets all 88 qualified 10° and 48 qualified 30° signs right. The 10° averages give more reversals than the single looks. Neither window retains a qualified offset change.

## Choosing the lowest of all four returns

For a supplementary test, let the trial select the lowest of D, S, O and K. Score the selected drawing with the control, then subtract the lowest control level available across the four. Against ordinary b all T12 trials and G12 weight one choose the same design as the reference on 428/432 samples. G12 plain and weight ten do so on 424. The largest penalty is 0.02924 dB against ordinary b, 0.08630 dB against fitted b and 0.81748 dB across all 256 independent assignments of four controls to four drawings.

At 20°/+60° VV, all trials choose S. Ordinary b gives S −31.667 and K −31.696 dBsm (12.035 and 11.550 dB down), so K is lower by 0.029 dB. Across the full sample, the 256 assignments agree on a winner on 252 looks and agree on a winner by over 0.5 dB on 24. Every trial selects that winner on those 24. Requiring all six trials to choose the same design by over 0.5 dB accepts 64 looks, including all 24, with no error versus either fine control. The 256 assignments agree on only 52 of those 64.

[Per-look choices](choices.csv.gz) · [Choice counts](choice_counts.csv) · [Choice screens](choice_agreement.csv)

## Timing and limits

This analysis reuses 5 GHz fields, with D charged once. The four vehicle builds and sweeps took 3,959.4 CPU seconds in total including 119.7 seconds for the interior observations. Their elapsed times sum to 4,705.3 seconds including pauses during shared-host scheduling. The largest single-process peak was 4,831 MiB. No new electromagnetic solve is required for averaging or ranking. [Timing](timing.csv)

On O in [fresh processes](../R5/isolated.csv), after the build, T12 plain, weight one and weight ten took 10.24, 11.99 and 12.12 CPU seconds, with 1,147, 1,207 and 1,207 MiB peak. G12 took 16.15, 20.76 and 19.14 seconds with 1,297, 1,350 and 1,350 MiB. The fit gives no 3 dB change-count gain on these small perturbations at 5 GHz. The gains on other geometries and frequencies require separate evidence. These results establish no GRIM code defect.

## All azimuth cuts

The bands cover four independent levels per drawing and all 16 possible paired changes. Errors subtract ordinary b. All cuts include weak and unqualified returns.

|Drawing and basis|Individual levels|10° mean power|30° mean power|
|---|---|---|---|
|S · T12|[Single](S_T12_0.png)|[10°](S_T12_10.png)|[30°](S_T12_30.png)|
|S · G12|[Single](S_G12_0.png)|[10°](S_G12_10.png)|[30°](S_G12_30.png)|
|O · T12|[Single](O_T12_0.png)|[10°](O_T12_10.png)|[30°](O_T12_30.png)|
|O · G12|[Single](O_G12_0.png)|[10°](O_G12_10.png)|[30°](O_G12_30.png)|
|K · T12|[Single](K_T12_0.png)|[10°](K_T12_10.png)|[30°](K_T12_30.png)|
|K · G12|[Single](K_G12_0.png)|[10°](K_G12_10.png)|[30°](K_G12_30.png)|
