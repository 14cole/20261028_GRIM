# R8 · Do the coupled trials transfer to the second fin design?

**On B the two coupled meshes miss 76 and 112 of 396 span-qualified totals, and changing just the fin diagonals changes one level by 16.363 dB.**

[Drawing A](A.png) · [Drawing B](B.png) · [B minus A](change.png) · [Levels and differences](levels.csv.gz) · [Counts](methods.csv) · [Regions](by_region.csv) · [By cut](cuts.csv) · [Depth](depth.csv) · [Change by look](change.csv) · [Direction and size](design.csv) · [Solver costs](timing.csv)

Run `bash PO_REVIEW_13/R8/run.sh` on the review branch to rebuild the B trials. For the saved fields use `python -B PO_REVIEW_13/R8/check.py`. Codex built the whole-surface quadrilateral reference and coupled triangular candidates outside GRIM. Both solve the electric field integral equation for perfect conductors. Only the triangular candidates use GHOST's round end operators. All comparisons are numerical, with no measured uncertainty.

## Matched test

Use [R5's drawings A and B](../R5), 96 × 8 inch hull, four fins, 10 GHz. Azimuth 0° through 355° by 5° from +x toward +y, elevation −60°, 0° and +60° from the waterline, VV and HH, nose along +z. Keep all 432 samples per drawing. The fourfold calculations have 108 distinct combinations. Subtract the F871 level for the same drawing, cut and azimuth. Depth uses its peak over that cut. Difference of designs is B minus A in dB. Count an absolute difference over 3 dB before rounding. The tab is the unaltered version tested in R5.

Apply both [previous A settings](../../PO_REVIEW_12/R4) to B without fitting to B's reference. The triangular band runs between 38.1 and 215.9 mm. There are 18 chord cells, three through the thickness and 168 physical root edges. A has nine span cells, B has eleven under the same spacing rule. The two runs on each drawing retain identical wall diagonals and reverse only the fin diagonals. **T** uses the original fin split and **F** uses the opposite one. The cuts through warped quadrilaterals also change the interpolated surface slightly. Both use 733 meridian intervals on the ends and angular cutoffs ±32 and ±40. The reported level uses ±40. Raising the cutoff changes B by at most 0.0044 dB on T and 0.0089 on F, with zero changes over 3 dB. This tests the cutoff only.

The two independent full-vehicle controls use 871 × 96 wall cells and 32 chord cells, one through the thickness and either 16 or 24 along the span. The selection requires their total level range ≤0.5 dB. Their common wall, discretization and integration errors remain unknown. In particular, [R9](../R9) found a sharp sensitivity in the bare polygonal hull at a nearby frequency and a different integration order.

|Selection|Samples|PO misses|GHOST option|T misses|F misses|Flip changes over 3 dB|
|---|---:|---:|---:|---:|---:|---:|
|A, all|432|148|128|96|180|184|
|A, span test|416|144|120|96|172|176|
|B, all|432|150|132|84|132|96|
|B, span test|396|126|108|76|112|80|
|B, including bare and increment tests|336|108|88|52|88|64|
|B, adding complex agreement|288|84|68|36|60|44|

On B's 396 qualifying totals, T gains 86 and loses 36 relative to PO. F gains 50 and loses 36. Moving from T to F gains 16 and loses 52. Against both F871 and S24, T misses 72 and F misses 104. Both triangular trials pass all 144 broadside totals. Among all B samples, T and F miss 48 and 72 of 328 less than 10 dB down, 36 and 56 of 96 at 10–20 dB, zero and four of eight at 20–30 dB. None of those last eight pass the span test.

|B azimuth / elevation, pol|F871 dBsm|Depth / span range dB|T dBsm (Δ dB)|F dBsm (Δ dB)|
|---|---:|---:|---:|---:|
|15° / +60° HH|−34.598|9.823 / 0.167|−44.829 (−10.231)|−28.466 (+6.132)|
|70° / +60° HH|−38.666|13.891 / 0.410|−44.597 (−5.931)|−29.063 (+9.603)|
|85° / +60° HH|−31.149|6.373 / 0.006|−26.195 (+4.954)|−39.153 (−8.005)|

The last row survives all three level and complex checks across span meshes. The diagonal choices fall on opposite sides of both controls. At the other extreme eight B samples pass the span test and have diagonals within 0.5 dB of each other, yet both candidates miss the nominal level. Agreement of the coupled variants alone cannot certify a look.

## Design changes

Use exactly the [R5 selection](../R5/changes.csv.gz). Require the reference span test for each design, and both matched changes to have the same sign with magnitude over 0.5 dB. Dots in the change plot mark these samples.

|Eligible oblique set|Samples|PO correct sign / size errors >3 dB|Option|T|F|
|---|---:|---:|---:|---:|---:|
|Matched span tests|188|124 / 116|128 / 116|160 / 84|148 / 128|
|All three levels|116|88 / 72|92 / 68|100 / 48|96 / 76|
|Eight A controls, two B controls and all three levels|12|12 / 4|12 / 4|12 / 0|8 / 8|

The two coupled estimates agree in direction on 120/188 and all 120 match the reference direction. Only 30 distinct oblique combinations are represented. Even on these, the predicted magnitude misses by over 3 dB on 44 for T and 72 for F. For comparison, among all 288 oblique samples the two predict the same direction on 176 and are jointly wrong against F871 on four, all copies of 0°/+60° HH. The controls give +0.61 and +0.35 dB, while T and F give −1.38 and −3.31 dB. This failure cannot be identified from agreement on direction alone.

The last row adds [chord](../R3) and [thickness](../R4) to the earlier A controls. Require all 16 paired comparisons to retain the sign and magnitude floor. All twelve qualifying samples are −60° HH, three distinct directions. At 40° the F871 change of +3.147 dB becomes +4.612 for T and −4.801 for F. At 65° the change of +4.943 dB becomes +2.543 and +19.140. That is too little evidence to adopt a general ranking rule.

## Cost and decision

B uses 8,304 band triangles and 12,552 band currents. T took 373.41 CPU seconds, 534.04 elapsed and 3,979 MiB peak process memory. F took 376.09, 544.18 and 3,989 respectively. Relative to B's PO run at 5.86 CPU seconds and 204 MiB, T adds about 368 seconds and 3,775 MiB. The coupled jobs include both cutoffs. The reference grids cost 204.42 and 292.52 CPU seconds plus temporary disk. All are single-worker jobs under shared load.

T transfers the lower miss count to this second set of fins on the same hull. The diagonal sensitivity and remaining errors in the predicted size of a change prevent recommending a solver switch. A useful next check would separate the change in the physical interpolated surface from the current approximation by keeping each patch geometry fixed while refining the current basis.
