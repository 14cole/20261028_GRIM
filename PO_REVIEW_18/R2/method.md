# Drawing C reference procedure

[Assembly](solve18.py) · [Grid and site audit](geometry18.py) · [Physical QR test](compact.py) · [Control checks](controls18.py) · [Per-look data](compare18.py) · [Design masks](pairing18.py) · [Figures](charts18.py)

## Geometry and sampling

Codex built the whole-conductor quadrilateral reference and the extra checks outside GRIM. The calculation uses the [connected electric field integral equation](../../PO_REVIEW_15/R2/method.md). It takes no fields, fitted currents or level estimates from the coupled triangle trial, PO or the tab's GHOST option.

The closed, perfectly conducting hull is 96 inches long and 8 inches in diameter. The axial coordinate z measures distance forward from the center of the aft closure. At z = 0 the radius is 67.7333 mm, two thirds of the full radius R = 101.6 mm. It increases linearly to R at z = 254 mm. The cylindrical section runs to z = 1,828.8 mm. A 609.6 mm tangent ogive closes the nose at z = 2,438.4 mm.

Retain the hull and all four root locations from [drawing A](../../PO_REVIEW_17/R3). The middle of each root is at 12° plus a multiple of 90°. Each occupies 3.75° around the skin and extends from z = 50.8 mm to 203.2 mm. The positive tangent direction follows increasing azimuth. Select angles from +x toward +y, every 5° from 0° through 355°. Elevation is −60°, 0° or +60° from the waterline. VV and HH give 432 entries, including 108 distinct incident columns and their quarter-turn copies.

|Dimension, mm|A|C|
|---|---:|---:|
|Nominal span|76.2000|84.6667|
|Aft tip z|16.9333|25.4000|
|Forward tip z|93.1333|127.0000|
|Tangential center offset at tip|0.0000|−4.2333|
|Tip thickness|5.0000|4.5000|

The tip lies in the plane at the mid-root radius times cos(1.875°), plus the nominal span measured along the local radial direction. The broad faces connect corresponding chord stations by straight span lines. Interpolate between the opposite tip corners through the stated thickness. The dimension check constructs the C coordinates directly in meters. It compares every vertex of every physical arm panel with the generated panels rotated into the same local frame.

## Grid and sites

|Grid|Circumferential × meridian|Chord × span × thickness|Physical panels|Physical edge fluxes|
|---|---|---|---:|---:|
|F871|96 × 871|32 × 16 × 1|87,840|175,584|
|S24|96 × 871|32 × 24 × 1|89,952|179,808|

Remove the 32 wall cells in each root footprint. Match the edge endpoints independently on the resulting physical surface. Check closed topology, edge directions and all 264 signed junction segments, including their individual correspondence between grids. In the solve, use the regular filled wall with auxiliary fluxes constrained to zero inside the footprints. The joint has a single unknown for each pair of connected edges. Retain every circumferential order. Only the wall–arm interaction is compressed, with fresh validation columns for every order.

Each quadrilateral is a bilinear patch. To check the 85 representative sites on the actual discretization, count crossings along a nearly horizontal ray through a planar subdivision of the closed surface. For corners a, b, c, d in cyclic order and diagonal a–c the largest distance between the planar and bilinear interpolants at the same parametric coordinates is at most ‖a − b + c − d‖/4. The scalar multiplying this vector is either u(1−v) or v(1−u) on the two triangles. Subtract this bound from each point-to-triangle distance before taking the minimum. A positive lower bound permits a continuous deformation between the two surfaces without passing through the site. The code also checks the ray-crossing parity. All 85 sites pass on both grids. The smallest lower bounds are 11.956 mm on the fit group, 24.841 mm on held body sites and 2.308 mm on held fin sites. Fourfold replication gives 340 physical locations. See [coordinates and clearance](sites.csv).

## Ordinary and fitted controls

Use orders 2, 4 and 6 for the far, near and singular matrix integrals, respectively (Q246). Drive and reciprocal return use order 4. Reassemble F871 at 9.9999, 10 and 10.0001 GHz. The upper frequency is a diagnostic just outside the requested band. Rebuild S24 at the center. A separate bare-body replay checks the frequencies against the previous A hull. The four-fin fields change with the drawing.

The ordinary full-vehicle solution uses only equations on the surface. For the fit, scale the residual of each surface equation by its edge length factor and add the electric field at the interior sites to the least squares objective. At unit weight W1, all 192 fitted body sites enter with three field components each. Compare with weights 0.1 and 10, and with W1 at half the sites. No fin site enters these four fits. Evaluate 124 additional body and 24 fin sites. The six held sites per fin lie halfway through the thickness at 25%, 50% and 75% of the local chord. The inner group (near) lies 37.5% of the way from root to tip. The tipward group (far) lies 75% of the way. Each group contains 12 sites over all four fins. The [previous derivation](../../PO_REVIEW_15/R2/method.md) defines the surface scales and the low-dimensional solve for the updated currents. The cost includes five prescriptions, held-site diagnostics and auxiliary fits made by the shared solver. Those auxiliary fin fits play no role in the five comparisons.

The compact version truncates the forward profile and reduces the fin resolution. It has 624 physical panels and 1,152 physical edge fluxes. Build its connected square system and its taller weighted systems by independently matching physical vertices and using dense QR. Compare to the sector reduction using the same integration kernel. This checks the equations and their numerical implementation, without extrapolating compact-body accuracy to full size.

## Archive and signs

* In the four full-vehicle archives, the first index of `amp` selects ordinary, 0.1, W1, 10 or half density in that order. The other indices select azimuth, elevation and VV or HH. The signed array `roots` uses the same five choices, four arms, 66 fluxes per connection and 108 incident columns. The array `left_E` stores the ordinary and W1 complex residuals in local Cartesian frames on each arm. The 85 representative sites give 255 component rows. The order of `loc` is fit, held body and held fin. The [compact archive](compact.npz) also stores direct physical results.
* Use 10 log₁₀(4π |E|²) dBsm for a complex return E in meters. Retain weak levels. In [levels](levels.csv.gz), subtract the first level from the second. Measure depth below the first level's peak at the same elevation and polarization. Depth bins include the lower endpoint. An absolute difference strictly above 3 dB is counted. These are numerical comparisons. A true field may change with frequency, and discretization and fit spreads give no absolute bounds.
* Compare the same prescription at two frequencies or across the span refinement. The suffix `_fixed` keeps the first ordinary field fixed and compares it with the second fitted field. In these tests a gain means the ordinary pair was outside the stated tolerance and the trial pair was inside. A loss is the reverse. The `fit_` tests compare against the ordinary result at the same frequency and grid. The ordinary increment equals the connected complex field minus the filled-body field.
* [Roots](roots.csv.gz) use the norm of the entire complex change divided by the first root norm. The four sector fractions come from a unitary four-point Fourier transform over the arms. [Interior RMS](probes.csv.gz) averages squared component magnitudes over all rotated copies before taking the square root. Incident amplitude is one. Mean per-look RMS and RMS over the whole group of incident columns are separate statistics.
* In [the sensitivity test](screen.csv.gz) flag a center F871 level when a numerical range exceeds 0.5 dB. Use the three-frequency range, the five-prescription range at 10 GHz or the ordinary-to-W1 change. Evaluate against the actual magnitude of the S24 minus F871 level step at the center, at both 0.5 and 3 dB. A hit detects that step. A false alarm flags a level that stays within tolerance. The second grid changes span only.

## Which design comparisons qualify?

The [paired table](paired.csv.gz) holds the four 10 GHz controls F871, S24, fit16 and fit24 for both A and C. Fit16 and fit24 mean W1 on each grid. A uses the [earlier F871](../../PO_REVIEW_15/R5/standard.npz) and [S24](../../PO_REVIEW_15/R5/fine.npz) data. Keep the [Round 17 qualification](../../PO_REVIEW_17/R1/method.md) independent of any coupled trial. The signed design change is C minus A. Positive means C returns more. Depth uses C at ordinary F871 and includes the corresponding A depth separately. The change discrepancy subtracts the ordinary F871 change. A change exceeding 3 dB between designs by itself is not a numerical error.

* **eligible** requires the two ordinary grids to differ by at most 0.5 dB on each drawing. Their design changes must both exceed 0.5 dB in magnitude and have the same sign. **fit_eligible** applies the same criterion to fitted grids.
* **four_eligible** requires both tests and the same direction for ordinary and fitted controls. **four_stable** also requires each drawing's combined four-level range to be at most 0.5 dB.
* **cross** starts with ordinary eligibility. Require the same sign with magnitude above 0.5 dB for all four pairings of ordinary A and C grids. On both drawings the total, bare and incremental fields must each differ across grids by at most 0.5 dB in level and 1 − 10^(−0.5/20) in relative complex amplitude.
* **four_cross** requires cross and four_eligible and the same sign beyond ±0.5 dB under all 16 combinations across the four A and four C controls. The interval [min(C) − max(A), max(C) − min(A)] is checked by explicit enumeration.

The frequency offsets have one grid each. [Neighbor comparisons](neighbor_pairs.csv.gz) carry each center selection to both offsets without reselection. For each method, compare the matched-frequency C minus A change at each endpoint to the same method's 10 GHz change. A flip reverses the sign at either offset. The space of directions selected at the center is fixed and gives no evidence of span convergence at the offsets. The angular repeats give no additional independent evidence.
