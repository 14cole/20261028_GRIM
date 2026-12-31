# R3 · Two fin sets on a second 96 × 8 inch hull

**The fin ranking holds across both hulls on all 148 oblique samples passing the matched span test, with a change in size over 3 dB on four.**

[Hull and fins](profile.png) · [A total](A.png) · [B total](B.png) · [B minus A](change.png) · [A increment](A_increment.png) · [B increment](B_increment.png) · [Bare hull](bare.png)

Run `bash PO_REVIEW_14/R3/run.sh` from the review checkout, or `python -B PO_REVIEW_14/R3/check.py` to check the archived calculations without new field solves. Codex built the whole-surface reference and compact direct checks outside GRIM. The comparisons are numerical. Neither measurements nor an absolute uncertainty bound are available.

## One geometric change

Replace the 24-inch tangent ogive of [Round 13](../../PO_REVIEW_13/R5) with a straight cone from station 72 to 96 inches. The radius in inches is (96 − z) / 6 on that interval. Both hulls are perfect conductors. The cylinder, 10-inch aft taper, base closure, fin vertices and physical root connections stay fixed for each fin design. The [mesh generator](hull.py) checks every vertex of the 224 × 96 nose panels against the cone. All panel coordinates behind the nose are identical to the corresponding ogive mesh. The nose changes the radius by about an inch at station 84.

Four fins repeat every 90°. Their roots run from 50.8 to 203.2 mm on the taper. Set A starts at 12°, has 76.2 mm span and 5 mm tip thickness. Set B starts at 19°, has 93.13 mm span, 4 mm tip thickness, 5.29 mm tangential offset and different sweep. This is one new hull with two existing fin sets. It tests sensitivity to the forward shape with the same junctions.

Use 10 GHz. The nose points along +z, azimuth starts on +x and increases toward +y from 0° through 355° by 5°. Elevation is −60°, 0° or +60° from the waterline, VV and HH. Fourfold symmetry repeats 108 solved samples to give 432 per drawing. Every total includes the physical fin currents and induced hull currents coupled together. The increment is the complex whole field minus the bare field, both referenced to the aft origin.

## Controls and limitations

Use the [streamed whole-surface electric field integral equation](../../PO_REVIEW_12/R1) with 871 meridian intervals, 96 angular cells and 32 cells along each fin chord, one through its thickness. F871 has 16 span cells, 87,840 physical quadrilaterals and 175,584 currents. S24 changes only the span count to 24, giving 89,952 panels and 179,808 currents. Both grids retain 264 connected root edges. Matrix integration orders are 2, 4 and 6 for far, near and singular pairs and order 4 for excitation and observation.

The two controls use the identical bare hull calculation on each drawing. A small range only checks span sensitivity. Shared wall, integration, root and current approximation errors remain possible. In particular, [Round 13 R9](../../PO_REVIEW_13/R9) showed a sharp change on the ogive near 10 GHz with a different integration order.

[Geometry and field checks](check.py) · [Compact direct replay](compact.csv) · [Time, storage and matrix diagnostics](timing.csv)

The independent edge count pairs each noncollapsed side once, verifies opposite flux signs and finds Euler characteristic two. For both fin sets a compact replay closes the truncated taper with a two-interval cone. The 720 panels, 1,344 currents and 24 root edges form a deliberately coarse control. Direct dense solves number the physical edges independently and evaluate all 432 angles and polarizations. This checks the sector algebra with the same panel integrals.

Across both compact checks the largest relative differences were 1.58e−13 for the total field, 3.75e−14 for the bare field and 2.47e−13 for the root vectors. On the four full-size cone runs, the largest solve residual was 5.86e−14. The largest random probe residual in coupling compression was 3.64e−10. The order 6 shell condition estimate was 22,219. The largest shell estimate was 683,623 at order 0. Small residuals check the solved equations only.

## Level changes

[Each sample, phase and span range](levels.csv.gz) · [Counts](summary.csv) · [Each cut](cuts.csv) · [By depth and component](depth.csv)

Levels use 10 log₁₀(4π |F|²) dBsm with F in meters. The nominal point is cone F871. Depth is below its own peak for that field, elevation and polarization. Signed geometry differences subtract the cone level at matching resolution. Span differences subtract F871 on the same hull. A difference over 3 dB means an absolute difference strictly greater than 3 dB before rounding. A geometry difference measures sensitivity to a design change.

On the cone 420 of 432 A totals and 384 of 432 B totals stay within 0.5 dB between span grids. The largest shifts are 0.751 and 1.438 dB, respectively. Neither set moves by over 3 dB under this refinement. Requiring the total, bare and increment levels to pass 0.5 dB separately leaves 392 on A and 364 on B.

The nose change moves four A totals and 16 B totals over 3 dB on F871. All are VV. A has four at +60°. B has four at −60° and twelve at +60°. All 20 remain over 3 dB on S24. There are no broadside total changes over 3 dB.

|Cone F871 depth|A samples|A ogive over 3 dB|A S24 over 0.5 dB|B samples|B ogive over 3 dB|B S24 over 0.5 dB|
|---|---:|---:|---:|---:|---:|---:|
|0 to under 10 dB|364|0|0|336|0|4|
|10 to under 20 dB|68|4|12|88|12|36|
|20 to under 30 dB|0|0|0|8|4|8|

|Set|Azimuth / elevation, VV|Cone F871 dBsm|Depth dB|Cone S24 dBsm|S24 − F871 dB|Ogive F871 dBsm|Ogive − cone dB|
|---|---|---:|---:|---:|---:|---:|---:|
|A|10° / +60°|−35.360|11.339|−35.521|−0.162|−38.898|−3.538|
|B|55° / −60°|−37.785|20.904|−38.805|−1.020|−42.447|−4.662|
|A|15° / +60°|−37.653|13.632|−37.972|−0.319|−38.418|−0.765|
|B|15° / +60°|−39.624|15.949|−40.161|−0.536|−35.663|+3.961|
|B|25° / +60°|−41.134|17.458|−42.018|−0.885|−36.709|+4.424|
|B|80° / +60°|−45.500|21.825|−44.904|+0.596|−43.836|+1.664|

## What moves the comparison

[Paired changes](paired.csv.gz) · [Counts](changes.csv) · [By depth of B](paired_depth.csv) · [Each cut](paired_cuts.csv)

Subtract A in dBsm from B in dBsm. For each hull require a total span range up to 0.5 dB on A and B and both matched differences to be greater than +0.5 dB or both below −0.5 dB. The first selection uses this test on the cone. The common selection requires it on both hulls. The **robust** rows additionally require the sign and 0.5 dB margin for every pairing of span grids on each hull, the three separate level checks, and complex changes of at most 5.594% (1 − 10⁻⁰·⁰²⁵) relative to F871 on each field. The **wider** rows also require [Round 13's eight A and two B ogive controls](../../PO_REVIEW_13/R8/change.csv) to pass their component level and direction tests.

The following table compares the F871 design changes. The last column first replaces the ogive bare field by the cone bare field in each complex sum while retaining each ogive fin increment. Both bare fields come from their respective whole-surface solves. This diagnostic isolates how the bare term affects cancellation. It needs the original full-wave increment, which includes the induced change in hull current.

|Region|Selection|Samples|Distinct|Opposite sign|Difference over 3 dB|After bare change, over 3 dB|
|---|---|---:|---:|---:|---:|---:|
|Broadside|cone eligible|76|19|0|0|0|
|Broadside|common|72|18|0|0|0|
|Broadside|robust|72|18|0|0|0|
|Broadside|wider|68|17|0|0|0|
|Oblique|cone eligible|184|46|0|8|0|
|Oblique|common|148|37|0|4|0|
|Oblique|robust|48|12|0|4|0|
|Oblique|wider|12|3|0|0|0|

The four differences over 3 dB on the common selection are quarter turns of one +60° VV look. At 50° azimuth, changing A to B moves the F871 level from −25.474 to −43.489 dBsm on the ogive and −25.253 to −39.228 on the cone. B is 15.552 dB below the cone cut peak. The design changes differ by −4.041 dB on F871 and −4.454 dB on S24. This direction fails the wider check.

Across the 288 oblique samples before screening, F871 gives 24 sign reversals between hulls. The red markers on the [paired plot](change.png) show 20 of them with each hull's sign repeated on S24. All 20 fall outside the common selection. One example shows why.

![Complex field sums at 15 degrees, +60 degrees VV](vectors.png)

The dark arrow is the bare field and each solid colored arrow adds the corresponding fin increment. Dashed lines connect the origin to the complete field. Circles are 1 mm apart. Both panels use the ogive bare phase as zero. Open markers use the cone bare term and the ogive increments.

At 15°/+60° VV on F871 the bare field moves 2.240 mm in the complex plane. A and B increments move 0.437 and 0.476 mm. On B the angle between bare field and increment increases from 137.459° to 155.301°, increasing cancellation. The design change computed with only the bare term replaced is −2.375 dB, 0.404 dB below the full cone result. The ogive and cone S24 design changes are +2.952 and −2.189 dB respectively. The F871 changes have opposite signs too, +2.755 and −1.971 dB. The cone B range is 0.536 dB between span grids. This exceeds the 0.5 dB limit, so even this repeatable reversal is excluded from the matched result.

Across both F871 drawings replacing the bare term alone leaves zero total differences over 3 dB, down from 20, with maximum deviations of 1.953 dB on A and 2.281 dB on B. S24 also goes from 20 to zero. Yet two total deviations smaller than 3 dB can affect the design comparison by more than 3 dB. At 80°/+60° VV on F871 they are −0.980 dB on A and +2.281 dB on B, for +3.262 dB in B minus A. Cone B is −45.500 dBsm there, 21.825 dB down.

## Costs

|Set|Grid|CPU seconds|Elapsed seconds|Peak MiB|Scratch GB|
|---|---|---:|---:|---:|---:|
|A|F871|197.43|203.00|1,260|8.28|
|A|S24|292.83|410.93|1,899|11.11|
|B|F871|234.27|319.88|1,260|8.28|
|B|S24|273.92|339.46|1,897|11.11|

Single-worker runs on a shared Linux host. B S24 elapsed time includes a 42-second scheduling pause for a concurrent test. CPU time excludes that pause. Peak process memory excludes the filesystem cache. The bare replacement above is a partition of already computed fields. It establishes no independent computational saving. The new hull tests a forward profile change while holding the entire aft geometry fixed. No evidence here establishes a general threshold for trusting comparisons between designs.
