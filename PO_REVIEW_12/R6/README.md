# R6 · Integration on an identical mesh

**Increasing matrix integration orders moved one fin increment by 14.137 dB and the corresponding total by just 1.036 dB, with large opposing changes in the bare and induced fields.**

Run `bash PO_REVIEW_12/R6/run.sh` in the review checkout. Verify the saved run with `python -B PO_REVIEW_12/R6/check.py`.

The common point is [R2's F871](../R2), a 10 GHz whole-vehicle solve of 96 × 8 inch PEC drawing A on 871 meridian intervals × 96 angular cells. F871 has 87,840 physical panels and 175,584 current unknowns, with four swept fins at 12° plus quarter turns, 32 cells along each root and 16 along each span. All 264 physical root edges retain the same coordinates and signed traces. Codex built this external quadrilateral electric-field solver outside GRIM. It has no measured error bound.

The nose points along +z. Azimuth increases from +x toward +y by 5° from 0° through 355°, with elevation −60°, 0° and +60° from the waterline, VV and HH. The 432 samples include 108 distinct combinations. Differences subtract F871, phase uses the angle of the complex ratio and depth is below the F871 peak of the same field on that cut. The increment is the complex whole field minus its own bare field. Count unrounded absolute differences strictly over 3 dB. The old range uses F641, F756 and F871. The four-grid range adds this run. Ranges indicate sensitivity and cannot rule out shared bias.

[Total](amp.png) · [Bare](bare.png) · [Fin increment](increment.png) · [Levels, ranges and phase](levels.csv.gz) · [Changes](changes.csv.gz) · [Summary](summary.csv) · [Counts](screen.csv) · [Depth](depth.csv) · [Cuts](cuts.csv) · [Resources](timing.csv)

## Change the matrix only

H871 raises the nominal far, near and singular Gauss orders together from 2/4/6 to 3/5/8 in the [panel integration](../../PO_REVIEW_9/R1/enhanced.cpp). The extra order on selected slender and polar cells is retained. Drive and reciprocal observation both stay at order 4. The panel coordinates, connections and quadrilateral basis functions are identical. This pair cannot distinguish the three integration changes.

|Oblique field|Over 0.5 dB vs F871|Max level shift|Max phase shift|Three → four grids within 0.5 dB|
|---|---:|---:|---:|---:|
|Complete|40 / 288|2.800 dB|19.706°|260 → 204|
|Bare|216 / 288|5.766 dB|32.775°|216 → 72|
|Fin increment|172 / 288|14.137 dB|84.233°|260 → 80|

The bare and increment changes oppose each other on 280/288 oblique samples, meaning their complex inner product has negative real part. Their RMS sizes of 1.975 and 2.223 mm leave only 0.647 mm RMS in the total. The median relative change of the root-current vector is 26.41%, maximum 77.72%. All 144 broadside levels stay inside the 0.5 dB screen for each field.

|Azimuth / elevation, pol, field|F871 dBsm|Depth dB|H871 dBsm|Signed shift dB / degrees|Three → four grid range dB|
|---|---:|---:|---:|---:|---:|
|5° / +60° VV, increment|−35.225|10.632|−49.361|−14.137 / +31.907|0.106 → 14.200|
|10° / +60° VV, total|−38.898|14.698|−36.098|+2.800 / −7.256|0.474 → 2.897|
|0° / +60° HH, bare|−47.872|0|−42.106|+5.766 / −6.632|1.063 → 6.829|

At the first look the complete return goes from −33.039 dBsm, 8.839 dB down, to −34.075 dBsm (−1.036 dB, −3.416°). The bare shift is 3.503 mm and the increment shift 4.105 mm, leaving a 0.790 mm change in the total.

The total has zero changes over 3 dB among 372 samples less than 10 dB down or 60 at 10 to under 20 dB. For increments, 8/260, 20/140 and 4/32 exceed 3 dB at 0–10, 10–20 and 20–30 dB down respectively. All 72 bare +60° HH samples exceed 3 dB, one repeated response. A round hull has essentially zero depth within an azimuth cut. The [smooth comparisons](smooth.csv) use the largest level over the three elevations of that polarization to show its actual weakness.

## Conditioning and an independent check

[Angular changes](angular.csv) pair positive and negative angular indices before taking RMS over azimuth. The ±6 pair leads the bare shift in all four oblique cuts. At +60° VV its contribution moves 3.543 mm RMS. The estimated one-norm condition number of wall block 6 rises from 186,000 to 2,505,000. The reduced system for sector 2 also becomes sensitive, rising from 69,258 to 1,524,240. These estimates and small linear residuals characterize the systems actually solved. They cannot prove a physical resonance or assign the error of the complete field to a single order.

The [R3 smooth calculations](../R3) put the nominal +60° HH bare level at −47.018 dBsm, 64.667 dB down, with 0.146 dB spread. F871 is −0.854 dB low and H871 +4.912 dB high. At +60° VV bare phase error grows from +10.484° to +43.259°. H871 loses 72 passes against the smooth bare reference and gains zero. A higher integration order alone gives no reason to promote H871 to the nominal reference for the finned body.

H871 cost 542.34 CPU seconds, 564.47 elapsed, 1,237 MiB peak process memory and 8.28 GB temporary disk. These add 323.87 CPU seconds and 12 MiB to F871 with unchanged disk. Cache is additional. This is a limitation of the external reference. There is no demonstrated gain on a held-back finned drawing and no evidence here for a GRIM code change.
