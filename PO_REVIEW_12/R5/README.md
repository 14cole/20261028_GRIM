# R5 · Refine the base and aft taper outside the junctions

**Changing only the aft mesh moved 24 oblique totals by over 0.5 dB and zero by over 3 dB, with phase changes as large as 13.0°.**

Run `bash PO_REVIEW_12/R5/run.sh` in the review checkout. The offline command is `python -B PO_REVIEW_12/R5/check.py`.

The common point is [R2's F871](../R2), a 10 GHz whole-vehicle solve of 96 × 8 inch PEC drawing A on 871 meridian intervals × 96 angular cells. F871 has 87,840 physical panels and 175,584 current unknowns, with four swept fins at 12° plus quarter turns, 32 cells along each root and 16 along each span. All 264 physical root edges retain the same coordinates and signed traces. Codex built this external quadrilateral electric-field solver outside GRIM. It has no measured error bound.

The nose points along +z. Azimuth increases from +x toward +y by 5° from 0° through 355°, with elevation −60°, 0° and +60° from the waterline, VV and HH. The 432 samples include 108 distinct combinations. Differences subtract F871, phase uses the angle of the complex ratio and depth is below the F871 peak of the same field on that cut. The increment is the complex whole field minus its own bare field. Count unrounded absolute differences strictly over 3 dB. The old range uses F641, F756 and F871. The four-grid range adds this run. Ranges indicate sensitivity and cannot rule out shared bias.

[Total](amp.png) · [Bare](bare.png) · [Fin increment](increment.png) · [Levels, ranges and phase](levels.csv.gz) · [Changes](changes.csv.gz) · [Summary](summary.csv) · [Counts](screen.csv) · [Depth](depth.csv) · [Cuts](cuts.csv) · [Resources](timing.csv)

## Keep the roots and all fin faces fixed

The [mesh generator](aft.py) bisects 34 intervals on the base disk and the parts of the aft taper outside the footprints. Keep one untouched interval beyond each end of every root as well as the complete cylinder and ogive. Check both the arm panels and their edge signs against the original mesh. The same 2/4/6 integration and fourth-order drive operate on 905 intervals, 91,104 physical panels and 182,112 unknowns. The [checks](compare.py) also compare the individual wall trace panels at all roots.

|Oblique field|Over 0.5 dB vs F871|Max level shift|Max phase shift|Three → four grids within 0.5 dB|
|---|---:|---:|---:|---:|
|Complete|24 / 288|1.092 dB|12.994°|260 → 240|
|Bare|0 / 288|0.342 dB|6.085°|216 → 216|
|Fin increment|20 / 288|1.252 dB|5.542°|260 → 216|

The fourth grid can remove a sample even when the new difference to F871 is small, since the range also includes the other two fields at the earlier resolutions. All 144 broadside levels stay within the screen. The oblique RMS complex changes are 0.430 mm bare and 0.318 mm for the fin increment. They oppose on 180/288 samples and sum to a 0.453 mm RMS change. Relative root-current change has median 3.05% and maximum 7.66% on obliques. The arm and wall terms vary separately even with every fin held fixed.

## Examples

|Azimuth / elevation, pol, field|F871 dBsm|Depth dB|A905 dBsm|Signed shift dB / degrees|Three → four grid range dB|
|---|---:|---:|---:|---:|---:|
|10° / +60° VV, total|−38.898|14.698|−37.805|+1.092 / −2.536|0.474 → 1.189|
|35° / +60° VV, total|−39.097|14.897|−39.239|−0.142 / −12.994|0.907 → 0.907|
|15° / +60° VV, bare|−32.879|0|−32.537|+0.342 / −6.085|0.126 → 0.468|
|15° / +60° HH, increment|−45.985|22.735|−44.733|+1.252 / −3.322|0.467 → 1.252|

Against the finer smooth GHOST control the bare +60° VV level moved from −0.206 to +0.136 dB error and its phase error from +10.484° to +4.399°. This independent check applies only to the bare field. The improvement in its complex error does not transfer automatically to the finned field.

No total moved over 3 dB in either group, 372 under 10 dB down and 60 from 10 to under 20. Of these, eight and 16 respectively moved over 0.5 dB. None of the 32 increments at 20–30 dB depth moved over 3 dB. A905 cost 237.90 CPU seconds, 1,256 MiB of process memory and 8.70 GB of temporary disk. These add 19.42 seconds, 31 MiB and 0.42 GB to F871 with no demonstrated physical pass gain. Include aft sensitivity in the comparison even when only the fins are of interest.
