# R3 · What survives a different 10 GHz reference?

**Both weight-one trials pass all 864 individual levels against the new ordinary control, but each reverses a different design change whose sign holds across all 36 reference pairings.**

[Signed levels and plots](tables.md) · [Changes, gains, losses and disputed directions](pairs.md) · [All pairs](paired.csv.gz) · [Method and costs](method.md) · [Original ranking](../../PO_REVIEW_18/R7) · [New independent control](../R1)

Run `bash PO_REVIEW_19/R3/run.sh` in the review checkout. Verify with `python -B PO_REVIEW_19/R3/check.py`. Codex built both the two-way trial and the independent whole-vehicle control outside GRIM. The trial fields are the saved 10 GHz results from Round 18. No trial currents, weights or phases have changed.

## The comparison

Use four fins on the original 96 × 8 inch PEC ogive with an aft taper. C changes several fin dimensions from A, including span from 76.2 to 84.667 mm and tip thickness from 5 to 4.5 mm. The coupled trial uses 13,104 triangles on the fin belt and 733 meridian intervals on the round ends with orders −40 through +40. The independent control uses 175,680 quadrilaterals on Q192, with 192 × 887 body cells and 40 × 16 × 2 fin cells. Retain the older 87,840 and 89,952 panel controls. Compare ordinary and independently fitted levels on each grid. The combined range measures sensitivity to these numerical choices. Absolute uncertainty is unknown.

Count all 432 samples per drawing including 108 distinct combinations and their quarter turns. Azimuth runs 0°–355° by 5° from +x toward +y, elevations −60°, 0° and +60° from the waterline, VV and HH. Report trial minus ordinary Q192 unless specified. A change is the level on C minus the level on A. A miss exceeds 3 dB in magnitude. Wrong order is a separate test. Use depth below the peak at that elevation and polarization on each drawing.

## Four disputed directions

All four are at +60° elevation. Values in the table are C minus A in dB. The last column includes every crossed choice of the six controls on A and C. The [detailed table](pairs.md) includes both absolute levels and signed errors for every trial.

|Azimuth and polarization|F871 ordinary|Q192 ordinary|Q192 fitted|T12 W1|G12 W1|Range across 36|
|---|---:|---:|---:|---:|---:|---:|
|5° VV|−0.933|+0.147|+0.113|+1.174|+0.589|−1.233 to +0.153|
|15° VV|−4.406|−1.150|−1.250|+0.784|−0.483|−4.828 to −1.106|
|85° VV|+0.793|+1.463|+1.359|+0.949|−1.544|+0.153 to +2.034|
|15° HH|+3.382|+3.175|+2.880|+5.865|+5.930|+1.379 to +4.283|

* **5° VV is unresolved.** All 16 older pairings put C below A. The two new matched controls put C slightly above A. The ordinary levels are −33.762 and −33.615 dBsm (9.764 and 14.448 dB down). Withdraw the earlier interpretation of this look as evidence that both W1 spaces give the wrong order. Their predicted changes still exceed the new ordinary change by +1.027 and +0.442 dB.
* **15° VV still reverses in T12 W1.** A and C give −40.946 and −40.161 dBsm against −39.558 and −40.708 (15.560 and 21.541 down). The signed level errors of −1.388 and +0.547 dB each pass. Their difference is +1.935 dB. That passes the magnitude test while reversing the order. Weight ten gives −1.183 dB, an error of −0.032 dB. Some older reference choices still differ from that answer by over 3 dB.
* **85° VV reverses in G12 W1.** The trial gives −38.391 and −39.935 dBsm against −38.723 and −37.260 (14.725 and 18.093 down). Individual errors of +0.332 and −2.675 dB combine into **−3.007 dB**. Using fitted Q192 changes this discrepancy to −2.903 dB. The sign reversal holds for every pairing, while only 9 of the 36 place the error over 3 dB. Weight ten predicts −0.360 dB, still the wrong direction.
* **15° HH remains sensitive to the fit.** On A, G12 W1 gives −43.770 dBsm against −41.175 ordinary and −40.562 fitted (−2.594 and −3.207 dB). The ordinary depth is 18.233 dB. T12 W1 gives −43.472, passing both at −2.297 and −2.910 dB. The six references span 1.757 dB.

![T12 levels of change and signed error against Q192](contrast_T12.png)
![G12 levels of change and signed error against Q192](contrast_G12.png)

## What the fit gains and what it costs

Each level row below counts both drawings (864 samples). Each change row counts 432 comparisons. Use Q192 ordinary throughout. All improvements in the 3 dB counts below have zero losses relative to plain. The sign counts compare independently of the 3 dB criterion.

|Test|Plain misses|W1 misses|Weight ten misses|Plain / W1 / weight ten wrong signs|
|---|---:|---:|---:|---:|
|T12 levels|336|0|0|—|
|G12 levels|72|0|0|—|
|T12 changes|192|0|0|116 / 4 / 0|
|G12 changes|28|4|0|16 / 4 / 8|

On the 296 samples qualified before this refinement both W1 trials rank 292 correctly against Q192 ordinary. T12 and G12 at weight ten rank 296 and 288 correctly. All four fitted trials pass both the order and the 3 dB test against all 36 pairings on the stricter 204-sample subset from Round 18. That subset requires independent controls. These are 51 distinct comparisons. Only four of the 204 entries are at least 10 dB down on C under the original control.

Weight ten gives the correct T12 order on all 432 against both matched Q192 solutions. With the fitted Q192 reference its change misses rise from four with W1 to eight. The additional four are 15°/+60° HH and its rotations. G12 weight ten doubles the ordinary wrong signs by adding the unresolved 5° group. On C the median absolute G12 level error increases from 0.107 to 0.197 dB. No single weight resolves every disagreement.

On C the [isolated T12 and G12 solves](method.md) add 2.45 and 3.30 CPU seconds with W1 and 58 and 54 MiB peak, after common assembly. Weight ten adds 2.50 and 3.37 seconds and 60 and 52 MiB over plain. Preparing observations took 44.7 seconds inside the shared 1,100.6-second build. Reusing the fields costs no new coupled solve. These are limits of the tested approximations. They establish no GRIM defect.
