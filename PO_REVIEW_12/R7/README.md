# R7 · Increase span resolution at fixed wall and chord

**Increasing the span count from 16 to 24 removed 32 oblique totals from the 0.5 dB screen and moved one weak fin increment by 2.752 dB.**

Run `bash PO_REVIEW_12/R7/run.sh` in the review checkout or verify the saved run with `python -B PO_REVIEW_12/R7/check.py`.

The common point is [R2's F871](../R2), a 10 GHz whole-vehicle solve of 96 × 8 inch PEC drawing A on 871 meridian intervals × 96 angular cells. F871 has 87,840 physical panels and 175,584 current unknowns, with four swept fins at 12° plus quarter turns, 32 cells along each root and 16 along each span. All 264 physical root edges retain the same coordinates and signed traces. Codex built this external quadrilateral electric-field solver outside GRIM. It has no measured error bound.

The nose points along +z. Azimuth increases from +x toward +y by 5° from 0° through 355°, with elevation −60°, 0° and +60° from the waterline, VV and HH. The 432 samples include 108 distinct combinations. Differences subtract F871, phase uses the angle of the complex ratio and depth is below the F871 peak of the same field on that cut. The increment is the complex whole field minus its own bare field. Count unrounded absolute differences strictly over 3 dB. The old range uses F641, F756 and F871. The four-grid range adds this run. Ranges indicate sensitivity and cannot rule out shared bias.

[Total](amp.png) · [Bare](bare.png) · [Fin increment](increment.png) · [Levels, ranges and phase](levels.csv.gz) · [Changes](changes.csv.gz) · [Summary](summary.csv) · [Counts](screen.csv) · [Depth](depth.csv) · [Cuts](cuts.csv) · [Resources](timing.csv)

## Same fin surface, different subdivision

S24 has 1,616 panels per fin, 89,952 physical panels and 179,808 currents. The [checks](../R5/compare.py) match the wall mesh and root trace panels, the tips and both sides of the fins. Intermediate boundaries follow the same linear interpolation from root to tip. One cell still spans the thickness. The two meshes use the same 2/4/6 integration orders and fourth-order drive. The bare complex fields agree bit for bit. Thus every change in the complex total equals the change in the complex fin increment, including the response on the wall.

|Oblique field|Over 0.5 dB vs F871|Max level shift|Max phase shift|Three → four grids within 0.5 dB|
|---|---:|---:|---:|---:|
|Complete|16 / 288|0.709 dB|4.620°|260 → 228|
|Bare|0 / 288|0.000 dB|0.000°|216 → 216|
|Fin increment|44 / 288|2.752 dB|10.050°|260 → 208|

The three earlier levels may already be close to the range limit. A shift under 0.5 dB from F871 can then remove a sample. All 144 broadside levels pass for each field. The oblique root-current vector changes by 8.98% at the median, up to 13.01%. Its coefficients are solved again at fixed edges. Oblique RMS shifts in the radiation attributed to the arms and the remaining wall response are 1.076 and 1.106 mm. Their sum shifts by only 0.402 mm RMS. The division of those two terms depends on where the wall half of the root basis is counted.

|Azimuth / elevation, pol, field|F871 dBsm|Depth dB|S24 dBsm|Signed shift dB / degrees|Three → four grid range dB|
|---|---:|---:|---:|---:|---:|
|10° / +60° VV, total|−38.898|14.698|−39.607|−0.709 / −0.730|0.474 → 1.086|
|70° / −60° VV, increment|−45.481|23.656|−42.729|+2.752 / +0.477|1.286 → 4.038|

At the second look the total goes from −26.740 dBsm, 7.403 dB down, to −26.991 dBsm, a change of −0.251 dB and +1.880°. The complex shift is 0.560 mm for both fields. The sensitivity of a weak increment can be easy to miss in the level of the complete vehicle.

No differences exceed 3 dB for any of the three fields. Under 10 dB down and at 10 to under 20 dB, eight of 372 and eight of 60 totals move by over 0.5 dB. For increments the corresponding counts are 12/260, 28/140 and 4/32 at 20 to under 30 dB. There is no demonstrated gain in physical accuracy. S24 took 273.36 CPU seconds, 281.61 elapsed, 1,870 MiB peak process memory and 11.11 GB of temporary disk. Increases over F871 are 54.88 CPU seconds, 645 MiB and 2.82 GB. Cache is additional. This one span change bounds neither the remaining span error nor errors shared at the junction.
