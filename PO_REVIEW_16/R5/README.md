# R5 · Transfer to the half-taper hull

**The original diagonal T12 and the charge-slope candidate G12 both get all 296 eligible design signs right on the new hull, but only T12 keeps all 296 predicted changes within 3 dB of both ordinary references.**

[Drawing A](A_final.png) · [Drawing B](B_final.png) · [B minus A](paired.png) · [Test design and scoring](design.md) · [Levels](levels.csv.gz) · [Paired predictions](paired.csv.gz)

Run `bash PO_REVIEW_16/R5/run.sh` on the review checkout or audit the stored fields with `python -B PO_REVIEW_16/R5/check.py`. Codex built these external coupled trials and the separate whole-vehicle quadrilateral controls outside GRIM. The PO and option results come from the [unchanged tab](../R4).

## Does the previous choice travel?

Keep G12 as the candidate chosen for its sign performance on the cylinder in [Round 15](../../PO_REVIEW_15/R6). Compare it with T12 and with L12, which did best on the original tapered A. Use two 96 × 8 inch PEC four-fin ogives at 10 GHz. The closure now has radius 5R/6, rising linearly to R at 254 mm. Both drawings have roots from 50.8 to 203.2 mm. A has 76.2 mm nominal span, a 5 mm thick tip and the first fin at 12°. B has 93.13 mm span, different sweep, a 4 mm thick tip, 5.29 mm tip offset and first fin at 19°.

The axis points along +z. Azimuth is 0° through 355° by 5° from +x toward +y. Elevation is −60°, 0° or +60° from the waterline. VV and HH give 432 samples per drawing, 108 distinct under quarter turns. In the band keep 13,104 triangles, 168 shared root edges, 18 chord cells, 12 span cells and three thickness cells. GHOST supplies both ends on 733 meridian intervals with orders through ±40. Vary the allowed currents as in [R1](../R1/method.md), with the original integration. The [independent full-wave controls](../R3) have 87,840 and 89,952 quadrilaterals with 16 and 24 span cells, each solved with and without interior equations. No measured absolute uncertainty bound is available.

## Predicting the design change

The primary qualification uses the two ordinary grids. Both levels must move at most 0.5 dB. Both B minus A changes must exceed 0.5 dB in magnitude and agree in sign. This leaves 200 oblique and 96 broadside comparisons, or 50 and 24 distinct. All three coupled spaces get all 96 qualifying broadside signs right and have zero change errors over 3 dB there. Counts below compare to F871.

|Method|Right oblique sign / 200|Change error over 3 dB / 200|Right sign on four-control cross check / 84|Change error over 3 dB / 84|
|---|---:|---:|---:|---:|
|PO|132|108|56|56|
|GHOST option|132|112|56|52|
|[T12](paired_T.png)|200|0|84|0|
|[L12](paired_L.png)|192|44|84|16|
|[G12](paired_G.png)|200|4|84|4|

Without any selection on the 288 oblique samples, T12 gets 276 signs right, L12 264 and G12 272. The respective counts over 3 dB in the signed change are 28, 80 and 36. Qualifying the reference is consequential.

![Predicted changes and signed discrepancies by cut](paired.png)

At **70°/+60° VV**, the tab gets the direction wrong even with a 6 dB reference change. The table gives levels in dBsm. F871 is at the cut peak for A and 9.326 dB down for B. The four-level ranges are 0.313 and 0.080 dB. Across all 16 pairings the change lies between −6.265 and −5.871 dB.

|Method|A|B|B minus A, dB|Change minus F871, dB|
|---|---:|---:|---:|---:|
|F871|−24.651|−30.746|−6.095|0.000|
|PO|−32.922|−30.413|+2.509|+8.604|
|GHOST option|−33.232|−30.702|+2.530|+8.625|
|T12|−24.812|−30.651|−5.839|+0.256|
|L12|−26.114|−30.699|−4.585|+1.510|
|G12|−24.489|−32.877|−8.388|−2.293|

At **80°/+60° HH**, A and B are −33.677 and −26.790 dBsm, 8.345 and 3.397 dB down. Their four-level ranges are 1.426 and 0.421 dB. G12 gives −31.971 and −28.216. Both levels pass 3 dB, but the change is +3.755 against +6.888, an error of −3.133 dB. This one direction and its repeats account for all four qualifying G12 change misses.

## Sensitivity to the reference

Keep the same 296 samples. T12's largest change discrepancy is 2.606 dB against F871 and 2.496 against S24. Comparing to the fitted 16- and 24-cell controls instead produces eight and four discrepancies above 3 dB. The corresponding G12 counts are 12 and 12. At 55°/+60° HH the ordinary +2.798 dB change becomes −0.402 and −0.142 dB after the interior fits. T12 gives +1.170. That case fails the four-control sign and size test. On the remaining 292 comparisons T12 and G12 retain all directions. T12 stays within 3 dB for all 16 cross combinations on 284 of those 292 and G12 on 276.

The [candidate-only screens](filters.csv) require no reference at prediction time. Requiring the same sign and a 0.5 dB margin at 8, 10 and 12 groups on both paths keeps 120 of the 200 qualifying oblique comparisons for T, 80 for L and 104 for G. All retained signs are correct, but the L set still contains 12 change errors over 3 dB. Also requiring a 0.5 dB range across those predicted changes retains zero for every method.

## Individual levels and cost

All 432 looks per drawing include weak returns. Depth is below the F871 peak at the same elevation and polarization. A has 344, 76 and 12 samples in successive 10 dB bins, B has 372, 56 and four. Neither reference reaches 30 dB down.

|Drawing and space|Misses, first / second / third bin|All misses|Against S24|Against fit 16 / fit 24|Gained / lost passes vs PO|Median root gap|
|---|---|---:|---:|---|---|---:|
|[A T12](A_T_ladder.png)|0 / 12 / 4|16|4|12 / 16|128 / 12|38.4%|
|[A L12](A_L_ladder.png)|24 / 28 / 12|64|76|52 / 60|96 / 28|69.4%|
|[A G12](A_G_ladder.png)|4 / 8 / 8|20|12|16 / 16|120 / 8|47.0%|
|[B T12](B_T_ladder.png)|4 / 8 / 0|12|4|12 / 16|136 / 0|45.1%|
|[B L12](B_L_ladder.png)|0 / 16 / 4|20|20|36 / 32|136 / 8|81.2%|
|[B G12](B_G_ladder.png)|0 / 4 / 0|4|4|12 / 12|144 / 0|45.8%|

Against F871, G12 gains 16 passes and loses 12 relative to T12 across the two drawings. Against S24 it misses 16 to T12's eight. On the 276 samples per drawing satisfying the four-level 0.5 dB range check, T12 and G12 each have zero misses. L12 misses eight on A and zero on B. The median root gaps use the 18-bin comparison against F871. The [A](A_roots.png) and [B](B_roots.png) traces and [steps](step.csv) show substantial discrepancies. The T10 → T12 median root changes are 60.5% and 60.4%. No 10% joint screen passes. The largest projected equation retest is below 7.88 × 10⁻¹⁵.

|Drawing|Build CPU s|All 21 additional CPU s|Total elapsed s|T12 / L12 / G12 projection CPU s|Peak MiB|
|---|---:|---:|---:|---|---:|
|A|731.3|274.0|1,120.8|16.69 / 15.94 / 21.93|4,938|
|B|760.1|236.6|1,078.1|13.43 / 13.48 / 18.76|6,390|

After the build, G12 costs about 5.3 more CPU seconds per vehicle than T12 without increasing peak memory. The build itself dominates. The tab used about 5–6 CPU seconds for PO or 107–120 for its GHOST option. Timings are from a shared Linux machine on one BLAS thread per solve.

**Decision.** Keep T12 and G12 paired for the next independent integration and frequency checks. G12's small level-count advantage changes sign with the comparator. T12's strong design result here coexists with the large failures on the original taper. L12 loses its original advantage again. This one hull supplies no general rule for switching spaces and identifies no new application defect.

[Reference sensitivity](reference_sensitivity.csv) · [Sign and change counts](rank.csv) · [By depth](rank_depth.csv) · [By cut](rank_cuts.csv) · [All gains and losses](gains.csv) · [Level counts](level.csv) · [Timing](timing.csv) · [A currents](A.npz) · [B currents](B.npz)
