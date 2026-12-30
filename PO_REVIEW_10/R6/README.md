# R6 · Ranking two new pairs of drawings

**Requiring at least 0.5 dB of predicted change and agreement between coupled meshes gave the correct direction on all 4,868 judged calls, leaving 1,920 eligible comparisons unanswered.**

[All paired changes and endpoints](pairs.csv.gz) · [Overall rates](rates.csv) · [Each pair](drawing.csv) · [Polarization and elevation](sector.csv) · [Depth](depth.csv)

Run `bash PO_REVIEW_10/R6/run.sh` in this review checkout. It reads archived complex fields and needs no additional field solves. Codex built the coupled solver and independent quadrilateral references outside GRIM. GHOST supplies the round end operators in the coupled solver. There is no measurement or absolute error bound.

## Frozen test

The [Round 9 ranking study](../../PO_REVIEW_9/R6/README.md) explored an extra 0.5 dB minimum after a repeated +0.257 dB comparison came out with the wrong sign on both coupled grids. I applied that rule without changing it to [C](../R5) against [A and B](../R1). These are two new pairs on the same 96 × 8 inch PEC hull. Both pairs share C. They are correlated, and the earlier A versus B comparison is excluded.

A change is the level for C minus the level for the initial drawing. A correct rank requires the same strict sign. Use the minimum and maximum levels across all independent control grids on each drawing. Each range must be at most 0.5 dB and the two ranges must be disjoint. This requires every combination to give the same sign. It is the stricter Round 9 screen. A and B use six controls at 3 GHz and four at 5 GHz, C uses four at each frequency. Nominal changes and errors use D. R3's additional runs diagnose earlier exceptions separately.

The paired rule calls the denser sign only where both coupled grids agree in sign and the denser magnitude reaches both 0.05 dB and twice their disagreement. The additional floor raises 0.05 to 0.5 dB. These rules do not consult the references. The tables distinguish total calls, calls made on eligible samples and incorrect calls among those judged. An abstention earns no credit. The 3 dB tests apply to magnitude of the error in the change, independently of whether the direction was right.

Azimuth is 0° to 355° by 5° from +x toward +y. Elevations are −60°, 0° and +60° from the waterline. All noses point along +z. Each pair has 432 samples at each frequency with VV and HH. Quarter turns repeat. Power averages integrate forward from each azimuth with half weights on the endpoints and wrap at 360°. Convert the two averaged powers separately to dBsm. The sampled cuts support 5°, 10° and 30° windows. These windows overlap. Depth uses the deeper of the two levels below their respective cut peaks.

[A to C, 3 GHz](pair_AC_3.png) · [A to C, 5 GHz](pair_AC_5.png) · [B to C, 3 GHz](pair_BC_3.png) · [B to C, 5 GHz](pair_BC_5.png)

## What the rules cost

Drawings A, B and C use 14,752 / 15,072 / 14,752 tab triangles and 40,320 / 40,920 / 40,120 nominal reference panels, respectively. The coupled bands have 3,136 / 3,360 / 2,912 triangles at ±16 and 4,896 / 5,168 / 4,624 at ±24. See [R1](../R1) and [R5](../R5) for material, root constraints and reference grids.

Using the archived runs, the denser grids cost 266.04 CPU seconds across all three drawings at both frequencies, with a peak of 1,482 MiB. Both paired rules add about 119.5 CPU seconds for reduced solves and require no increase in peak memory if run sequentially. This combines Round 9 reduced runs for A and B with the new C run. Raising the threshold alone adds no field solves.

## Direction

Each count in the four ungated columns is the number right out of all eligible comparisons. The last two columns give right / judged. The files also count calls on excluded comparisons. No success is assigned there.

|GHz|Width|Eligible|PO|Option|Reduced|Denser|Paired|Paired with 0.5 dB floor|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|3|Single|852|600|664|844|844|824 / 824|676 / 676|
|3|5°|856|568|640|852|852|824 / 824|676 / 676|
|3|10°|852|596|640|852|852|828 / 828|640 / 640|
|3|30°|856|532|596|852|852|784 / 788|512 / 512|
|5|Single|812|552|560|812|812|784 / 784|616 / 616|
|5|5°|852|620|612|844|852|812 / 812|636 / 636|
|5|10°|852|616|588|844|848|820 / 820|592 / 592|
|5|30°|856|612|596|840|844|744 / 744|520 / 520|

On single looks the denser grid ranked 1,656/1,664 correctly, the original paired rule 1,608/1,608 and the 0.5 dB rule 1,292/1,292. Including the averaged windows, the original paired rule was wrong four times, all quarter turns of one window. Requiring 0.5 dB removed those four errors at the cost of also losing 1,552 correct calls. Of 4,924 total calls at this threshold, 56 have no qualifying independent comparison. The result supports a conservative direction test on these two pairs. It cannot determine a universal minimum change or a statistical failure rate.

## Small changes and shared errors

* At 3 GHz, B → C, 5°/+60° VV, D goes from −22.163 to −22.117 dBsm, 6.607 and 6.381 dB below their peaks. The reference ranges are 0.133 and 0.028 dB. All control pairings give +0.018 to +0.179 dB. Denser goes from −22.059 to −22.146, a change of −0.087 dB and signed error −0.133 dB. Reduced gives −0.147 dB. Both rules abstain.
* At 3 GHz, B → C, the 30° window starting at 75°/+60° VV gives −22.128 to −22.110 dBsm on D, 4.655 and 4.585 dB down. The ranges are 0.152 and 0.005 dB. The change is +0.017 dB with all pairings +0.013 to +0.170 dB. Denser gives −21.998 to −22.108, a change of −0.110 dB and error −0.127 dB. Reduced gives −0.121 dB. This passes the original rule in the wrong direction.
* At 3 GHz, B → C, 85°/+60° HH, D gives −17.433 to −31.735 dBsm, 0.985 and 13.744 dB down. The ranges are 0.020 and 0.067 dB. PO gives −51.122 to −28.768 dBsm, a change of +22.354 dB against −14.302 dB on D, error +36.656 dB. The option gets the direction right with an error of +13.312 dB. Denser gives −14.227 dB, error +0.075 dB.

## Errors in the size of a change

On individual eligible looks PO missed 808/1,664 changes by more than 3 dB and the option missed 668, gaining 204 passes and losing 64. The two coupled grids each gained 808 passes with no losses. Denser increased absolute error relative to PO on 20 comparisons. Its worst error was 2.288 dB. By depth, PO and the option missed 548 and 428 of 1,348 below 10 dB, 232 and 216 of 284 from 10 to under 20 dB, and 28 and 24 of 32 from 20 to under 30 dB. Including averages, errors over 3 dB were 2,850 for PO, 2,286 for the option and zero for either coupled grid in 6,788 eligible comparisons. A sign reversal can occur well inside this error tolerance.
