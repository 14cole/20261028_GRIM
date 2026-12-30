# R3 · Chord and root resolution on drawing A

**Increasing chord resolution from 32 to 40 cells moved 12 weak whole-vehicle levels by over 0.5 dB, but changed none of the previous six-control qualifications.**

Run `bash PO_REVIEW_13/R3/run.sh` from the review checkout. For the published results alone run `python -B PO_REVIEW_13/R3/check.py`.

[Whole vehicle](amp.png) · [Bare hull](bare.png) · [Fin increment](increment.png) · [Root flux](roots.png) · [All levels](levels.csv.gz) · [Changes](changes.csv.gz) · [Counts](summary.csv) · [By cut](cuts.csv) · [By depth](depth.csv)

## Isolating the chord change

Use Codex's [whole-surface quadrilateral solver](../../PO_REVIEW_12/R1), built outside GRIM, on 96 × 8 inch PEC drawing A at 10 GHz. The first of four swept fins starts at 12° and the others repeat by quarter turns. The nose points along +z. Azimuth runs from +x toward +y at 0° through 355° by 5°, elevations are −60°, 0° and +60° above the waterline, VV and HH. The 432 samples contain 108 distinct combinations by symmetry. The phase origin is the aft plane.

|Mesh|Chord cells|Meridian intervals|Panels per fin|Whole panels|Currents|Physical root edges|
|---|---:|---:|---:|---:|---:|---:|
|[F871](../../PO_REVIEW_12/R2)|32|871|1,088|87,840|175,584|264|
|[C879](chord40.npz)|40|879|1,352|89,632|179,168|328|

The [generator](chord.py) redistributes the stations between 50.8 and 203.2 mm at equal spacing, from 4.7625 to 3.8100 mm axially. Both meshes use 96 angular cells, 16 along each span and one across the thickness. All stations outside the root interval match exactly. Both fin sides, tip and the taper under the roots are subdivisions of the same bilinear surfaces. The end panels at each chord limit are unchanged. Matching the new root spacing also changes the wall panels around the full circumference in this axial band. This comparison includes the resulting change on the bare hull.

The [trace check](flux.py) pairs all physical edges by endpoints after removing four footprints. It verifies that signs oppose and each edge has a single shared flux. The nominal matrix orders stay at 2/4/6 with drive and observation order 4. [Geometry](geometry.csv) · [Resources and residuals](timing.csv)

## Field comparisons

Subtract the complex bare field from the whole response on each grid to form the fin increment, including the change induced on the body. Take 10 log₁₀(4π |F|²) in dBsm for each complex amplitude F in meters. Signed differences subtract F871. Phase differences use the argument of the complex ratio. Depth is below the F871 peak of the same field, elevation and polarization. Count unrounded absolute discrepancies strictly over 3 dB. These are numerical sensitivities. There are no measurements or absolute uncertainty bounds for this drawing.

The [six earlier calculations](../../PO_REVIEW_12/R8) cover F641, F756, F871, A905, H871 and S24. Count a level as stable if maximum minus minimum is at most 0.5 dB. Then include C879 as a seventh calculation. The separate complex test requires the magnitude of each complex change from F871 divided by the magnitude of F871 to be at most 1 − 10⁻⁰·⁰²⁵, about 5.59%, for each of the three fields. [Coverage by cut](coverage.csv) · [Every qualification](screen.csv) · [Complex changes](complex.csv) · [Paired angular orders](orders.csv) · [Bare reference](smooth.csv)

|Oblique field|Over 0.5 dB vs F871|Max level shift|Max phase shift|Within 0.5 dB across six → seven|
|---|---:|---:|---:|---:|
|Complete|12 / 288|0.667 dB|8.062°|152 → 152|
|Bare|0 / 288|0.125 dB|3.680°|72 → 72|
|Fin increment|4 / 288|1.693 dB|3.612°|68 → 68|

All three level ranges pass together on 24 oblique samples. Sixteen pass the complex test and 12 pass both tests. All are at −60° HH. Every count holds for six and seven calculations. On all 144 broadside samples each field passes both tests. C879 changes the total broadside level by at most 0.00045 dB.

|Azimuth / elevation, pol, field|F871 dBsm|Depth dB|C879 dBsm|Signed shift in dB / degrees|Seven-control range dB|
|---|---:|---:|---:|---:|---:|
|10° / +60° VV, total|−38.898|14.698|−38.230|+0.667 / −7.870|3.509|
|15° / +60° VV, total|−38.418|14.218|−38.994|−0.576 / −8.062|1.341|
|35° / +60° VV, total|−39.097|14.897|−39.620|−0.523 / −0.425|1.337|
|70° / −60° VV, increment|−45.481|23.656|−43.788|+1.693 / −3.612|4.038|
|70° / −60° VV, total|−26.740|7.403|−26.767|−0.028 / +0.394|0.595|

There are zero differences over 3 dB in all 432 samples of each field. At 0–10 and 10–20 dB down, 0/372 and 12/60 totals move by over 0.5 dB. All 12 are the first three VV directions in the table repeated four times. Among increments 0/260, 0/140 and 4/32 exceed 0.5 dB at 0–10, 10–20 and 20–30 dB down, respectively. At 70°/−60° VV the bare shift of 0.242 mm and the increment shift of 0.339 mm leave just 0.098 mm in the total. The two shifts oppose each other on 200/288 oblique samples.

The estimated one-norm condition of wall block 6 grows from 185,937 to 247,296. The ±6 pair leads the bare RMS complex change over azimuth on both oblique VV cuts and at +60° HH. The ±8 pair leads at −60° HH. Changes of the wall with the fins attached have a different pattern. The ±6 pair still leads both oblique VV cuts, but order 0 leads both oblique HH cuts. These terms depend on including the wall half of each root basis in the fin contribution as in [Round 12](../../PO_REVIEW_12/R2).

## Comparing different sets of root currents

The [flux basis](../../PO_REVIEW_9/R1/AUDIT.md) has unit outward integral on its edge. Invert the four-sector Fourier transform, take the signs on the wall halves and sum the complex coefficients before taking magnitudes. The two long sides of each footprint share eight intervals with the same endpoints. Each interval combines four old or five new fluxes. Keep the two short ends separate. This gives 72 comparable complex entries over the four fins. The integrated flux statistic is the Euclidean norm of their difference divided by the F871 norm.

For a second test divide each integrated flux by the square root of its own length before forming that norm ratio. This is the length-weighted L² comparison of the piecewise constant normal trace. Subdivide each side into 160 equal intervals to compare the traces without averaging. This preserves every endpoint of both meshes and each original flux. The [station table](stations.csv) apportions the squared norm of this change across root locations, pooling the four fins and 18 unique azimuths for each cut. The averaged share uses the eight longer intervals with the same denominator. Its sum can fall below one when averaging hides variation. These current changes are diagnostics and do not identify separate radiated powers.

Median oblique integrated flux change is 5.70%, maximum 19.81%. For the normal trace the median is 5.09% after averaging, versus 27.29% with all endpoints preserved. The first side interval, 50.80–69.85 mm, accounts for 50.54% of the squared change on −60° VV. The last interval, 184.15–203.20 mm, leads at +60° VV with 39.25%. Eight-interval averaging retains just 1.25% to 10.08% of the squared change across the four oblique cuts. This contrast also reflects the different piecewise constant representations. It cannot establish the true current error or its effect on any one far-field level.

## Independent bare comparison and costs

For the bare hull only, compare with [three smooth calculations](../../PO_REVIEW_12/R3) using GHOST's combined and electric equations and Codex's external magnetic solver. The smooth azimuth cuts are constant, so the [table](smooth.csv) measures depth below the maximum over the three elevations for that polarization. At 0°/+60° VV the nominal combined calculation is −32.673 dBsm, 50.314 dB down, with a 0.026 dB numerical spread. F871 and C879 give −32.879 (−0.206) and −32.925 (−0.252) dBsm. Phase errors decrease from +10.484° to +6.804°. Bare levels have zero gains or losses at 3 dB against each smooth control. The largest smooth spread is 0.146 dB. Absolute level error against nominal grows on 144 samples, complex discrepancy on 72.

C879 took 219.34 CPU seconds, 248.16 elapsed, 1,571 MiB of peak process memory and 9.83 GB of temporary disk. These add 0.86 CPU seconds, 11.81 elapsed, 346 MiB and 1.54 GB to F871 from the unrounded values. Timings are single-worker runs under different shared loads. The small CPU difference is unsuitable for predicting speed. File cache is additional.

This refinement is a sensitivity test at fixed integration settings on one drawing. It leaves the single cell through the thickness and the integration sensitivity in place. A physical pass gain cannot be inferred from the small total shifts. No GRIM change follows from this comparison.
