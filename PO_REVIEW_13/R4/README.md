# R4 · Three cells through the fin thickness

**Refining the thickness through the actual junction moved 20 of 288 oblique totals over 0.5 dB and none over 3 dB, with all 20 at least 10 dB below their cut peak.**

[Whole vehicle](amp.png) · [Bare hull](bare.png) · [Fin increment](increment.png) · [All levels](levels.csv.gz) · [By cut](cuts.csv) · [Depth](depth.csv) · [Summary](summary.csv) · [Currents and ranges](roots.csv) · [Resources](timing.csv)

Run `bash PO_REVIEW_13/R4/run.sh` in the review checkout. Use `python -B PO_REVIEW_13/R4/check.py` to check the saved fields without solving again. Codex built the independent quadrilateral electric-field solver and direct control outside GRIM. These are numerical comparisons on a single drawing. The physical uncertainty is unknown.

## Matching the surface

The 10 GHz test uses 96 × 8 inch PEC drawing A. Four swept fins start at 12° and repeat by quarter turns. Azimuth runs from +x toward +y, 0° through 355° in 5° steps. Elevations are −60°, 0° and +60° measured up from the waterline, with the nose at +z. VV and HH give 432 samples per field, 108 distinct under symmetry. Signed differences subtract [F871](../../PO_REVIEW_12/R2), with phase from the complex ratio. Depth is below the F871 azimuth peak for the same field, elevation and polarization. A miss requires an absolute level change strictly over 3 dB before rounding.

Keep 871 meridian intervals, 96 angular cells, 32 chord and 16 span cells, matrix integration 2/4/6 and drive order 4. T3 replaces each tip, leading and trailing face by three bilinear subpanels across the thickness. The broad faces match exactly. Continue all three fluxes to the actual hull. To keep the interface conforming, replace each adjacent skin panel beyond the two ends of the root with four coplanar quadrilaterals. This is a joint change of the thickness resolution and the two local skin cells per fin. The [geometry](root.py) and [checks](check.py) test tiling area, corner Jacobians, continuity, incidence signs and physical root indices.

|Setting|Panels per fin|Total panels|Unknowns|Physical root edges|
|---|---:|---:|---:|---:|
|F871|1,088|87,840|175,584|264|
|T3|1,216|88,376|176,656|280|

The [elimination](driver.py) selects the currents on the physical junction, including the six at the two ends of each root. The outer boundary of the enlarged patch has the same number of edges but different locations. It constrains all original footprint and replacement-panel traces to zero. The cross matrix skips the fully constrained source panels to avoid integrating overlapping old and new cells. The insertion leaves the bare operator unchanged. The bare fields match bit for bit. The fin increment is the complex total minus the bare field and includes the wall response. The two separate radiation terms inside the solver change their partition when the skin patches move into the fin block. Only their sum is compared here.

## Direct check

[Compact level and difference](compact.png) · [Direct versus sector by look](compact.csv)

A closed 254 mm taper with a cap, two chord cells and two span cells gives 696 panels, 1,296 unknowns and 40 physical root edges. A dense direct solve numbers the physical edges independently of the cyclic solver. The relative complex discrepancy is 2.02 × 10⁻¹³ or less on total amplitude and 2.60 × 10⁻¹³ or less on root flux. The maximum absolute level discrepancy is 1.19 × 10⁻¹¹ dB. This controls for the enlarged opening and root indexing. It shares panel quadrature and is too coarse to test physical accuracy.

## Sensitivity of the full drawing

|Azimuth / elevation, field|F871 dBsm|Depth dB|T3 dBsm|Signed change dB / degrees|Six → eight control range dB|
|---|---:|---:|---:|---:|---:|
|15° / +60° HH, total|−41.235|18.251|−42.558|−1.323 / −0.802|1.273 → 2.092|
|15° / +60° HH, increment|−45.985|22.735|−48.370|−2.385 / +3.255|4.837 → 4.837|

Over all obliques the median absolute change is 0.137 dB in the total and 0.163 dB in the increment. The largest phase shifts are 3.703° and 17.680° respectively. Maximum broadside total change is 0.0049 dB. No change exceeds 3 dB on any field. Zero of 372 totals under 10 dB down and 20/60 at 10–20 dB down exceed 0.5 dB. For the increment the counts are 0/260, 12/140 and 8/32 at depths of 0–10, 10–20 and 20–30 dB.

The root comparison transforms the four sectors back to physical coefficients. Summing the three signed fluxes at each end before comparison gives median oblique relative change 2.17%. Resolving the finer normal trace and weighting the squared difference by physical length gives 12.59%. Integrated flux agreement can conceal a redistribution along a short edge.

Add [C879](../R3) and T3 to the [six earlier controls](../../PO_REVIEW_12/R8). Of 288 oblique samples, 148 pass the 0.5 dB total range, down from 152. At 50°/−60° VV and its three repetitions the range increases from 0.377 to 0.506 dB. The count passing all three level tests stays at 24. The count passing all three complex checks stays at 16, with 12 passing both. All 144 broadside samples qualify.

T3 took 232.97 CPU seconds, 393.17 elapsed under shared load, 1,410 MiB peak process memory and 9.02 GB of temporary disk. Increases over F871 were 14.49 CPU seconds, 185 MiB and 0.73 GB. Cache is additional. No physical gain in 3 dB passes has been established.
